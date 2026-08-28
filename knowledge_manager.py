import os
import sys
import json
import re
from datetime import datetime
from typing import Dict, List, Any, Optional

class KnowledgeManager:
    """
    지출업무 Q&A 및 일상어 검색엔진, 미해결 질문 수집 매니저
    """
    def __init__(self, workspace_dir: str):
        self.workspace_dir = os.path.abspath(workspace_dir)
        self.knowledge_file = os.path.join(self.workspace_dir, "knowledge_data.json")
        self.logs_file = os.path.join(self.workspace_dir, "question_logs.json")
        self.data = self._load_knowledge()

    def _load_knowledge(self) -> Dict[str, Any]:
        """지식 데이터베이스 로드"""
        candidates = [
            self.knowledge_file,
            os.path.join(getattr(sys, '_MEIPASS', ''), "knowledge_data.json"),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "knowledge_data.json")
        ]
        for p in candidates:
            if p and os.path.exists(p):
                try:
                    with open(p, "r", encoding="utf-8") as f:
                        return json.load(f)
                except Exception as e:
                    print("Error loading knowledge data from", p, e)

        return {"synonyms": {}, "stages": [], "faqs": [], "wizards": []}

    def _save_knowledge(self):
        """지식 데이터베이스 저장"""
        try:
            with open(self.knowledge_file, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print("Error saving knowledge file:", e)

    def get_all(self) -> Dict[str, Any]:
        """전체 지식 데이터 반환"""
        return self.data

    def search(self, query: str) -> List[Dict[str, Any]]:
        """
        초경량 일상어 동의어 확장 및 가중치 검색 엔진
        """
        query = (query or "").strip().lower()
        if not query:
            return self.data.get("faqs", [])

        # 1. 쿼리 키워드 토큰화
        raw_tokens = re.findall(r"[\w]+", query)
        if not raw_tokens:
            return self.data.get("faqs", [])

        # 2. 동의어 사전 확장
        expanded_keywords = set(raw_tokens)
        synonyms = self.data.get("synonyms", {})
        for token in raw_tokens:
            for syn_key, syn_list in synonyms.items():
                if syn_key in token or token in syn_key:
                    expanded_keywords.add(syn_key)
                    expanded_keywords.update(syn_list)
                for item in syn_list:
                    if item in token or token in item:
                        expanded_keywords.add(syn_key)
                        expanded_keywords.update(syn_list)

        # 3. 점수 계산 (Relevance Scoring)
        scored_results = []
        for faq in self.data.get("faqs", []):
            score = 0
            title = faq.get("title", "").lower()
            summary = faq.get("summary", "").lower()
            tags = [t.lower() for t in faq.get("tags", [])]
            steps = " ".join(faq.get("steps", [])).lower()
            caution = faq.get("caution", "").lower()

            if query in title:
                score += 50
            if query in summary:
                score += 30

            for kw in expanded_keywords:
                kw = kw.lower()
                if kw in title:
                    score += 20
                if any(kw == t or kw in t for t in tags):
                    score += 15
                if kw in summary:
                    score += 10
                if kw in steps:
                    score += 5
                if kw in caution:
                    score += 3

            if score > 0:
                scored_results.append({"faq": faq, "score": score})

        scored_results.sort(key=lambda x: x["score"], reverse=True)
        return [item["faq"] for item in scored_results]

    def submit_question(self, question_data: Dict[str, Any]) -> Dict[str, Any]:
        """직원의 미해결 질문 등록 및 로그 저장"""
        logs = []
        if os.path.exists(self.logs_file):
            try:
                with open(self.logs_file, "r", encoding="utf-8") as f:
                    logs = json.load(f)
            except Exception:
                logs = []

        new_log = {
            "id": f"Q-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "category": question_data.get("category", "기타"),
            "is_money_out": question_data.get("is_money_out", "모르겠음"),
            "question": question_data.get("question", "").strip(),
            "requester": question_data.get("requester", "익명"),
            "status": "대기중"
        }
        logs.insert(0, new_log)

        try:
            with open(self.logs_file, "w", encoding="utf-8") as f:
                json.dump(logs, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print("Error writing question log:", e)

        return {"success": True, "log": new_log}

    def get_question_logs(self) -> List[Dict[str, Any]]:
        """질문 로그 목록 반환"""
        if os.path.exists(self.logs_file):
            try:
                with open(self.logs_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def save_faq(self, faq_data: Dict[str, Any]) -> Dict[str, Any]:
        """FAQ 항목 등록 또는 수정"""
        faq_id = faq_data.get("id", "").strip()
        faqs = self.data.get("faqs", [])

        if not faq_id:
            faq_id = f"faq-{len(faqs) + 1:02d}"
            faq_data["id"] = faq_id

        found = False
        for idx, f in enumerate(faqs):
            if f.get("id") == faq_id:
                faqs[idx] = {**f, **faq_data}
                found = True
                break

        if not found:
            faqs.insert(0, faq_data)

        self.data["faqs"] = faqs
        self._save_knowledge()
        return {"success": True, "faq": faq_data, "is_new": not found}

    def delete_faq(self, faq_id: str) -> Dict[str, Any]:
        """FAQ 항목 삭제"""
        faqs = self.data.get("faqs", [])
        filtered = [f for f in faqs if f.get("id") != faq_id]
        self.data["faqs"] = filtered
        self._save_knowledge()
        return {"success": True}
