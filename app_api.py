import os
import sys
import subprocess
import traceback
from typing import Dict, List, Any, Optional
from excel_manager import ExcelManager
from knowledge_manager import KnowledgeManager

class AppAPI:
    """
    데스크톱 UI(JavaScript)와 Python 백엔드 간의 통신 브릿지 API
    """
    def __init__(self, excel_path: str):
        self.excel_path = os.path.abspath(excel_path)
        self.workspace_dir = os.path.dirname(self.excel_path)
        self.excel_mgr = ExcelManager(self.excel_path)
        self.knowledge_mgr = KnowledgeManager(self.workspace_dir)

    # === 엑셀 원장 & 대시보드 API ===
    def get_init_data(self) -> Dict[str, Any]:
        """초기 데이터 로드"""
        try:
            data = self.excel_mgr.get_all_data()
            return {"success": True, "data": data}
        except Exception as e:
            return {"success": False, "error": str(e), "trace": traceback.format_exc()}

    def get_next_id(self) -> Dict[str, Any]:
        """신규 결의번호 조회"""
        try:
            next_id = self.excel_mgr.generate_next_id()
            return {"success": True, "next_id": next_id}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def save_record(self, record_data: Dict[str, Any]) -> Dict[str, Any]:
        """단일 레코드 등록 또는 수정 후 엑셀 동기화"""
        try:
            records = self.excel_mgr.load_records()
            record_id = record_data.get("id", "").strip()

            if not record_id:
                record_id = self.excel_mgr.generate_next_id(records)
                record_data["id"] = record_id

            supply = self.excel_mgr._parse_int(record_data.get("supply_amount", 0))
            vat = self.excel_mgr._parse_int(record_data.get("vat_amount", 0))
            
            if vat == 0 and supply > 0 and record_data.get("auto_vat", True):
                vat = int(round(supply * 0.1))
                
            total = supply + vat
            record_data["supply_amount"] = supply
            record_data["vat_amount"] = vat
            record_data["total_amount"] = total

            found = False
            for idx, r in enumerate(records):
                if r["id"] == record_id:
                    records[idx] = {**r, **record_data}
                    found = True
                    break

            if not found:
                records.append(record_data)

            self.excel_mgr.save_all_records(records)
            updated_data = self.excel_mgr.get_all_data()
            return {
                "success": True,
                "message": f"결의번호 [{record_id}] {'수정' if found else '등록'}이 완료되었습니다.",
                "data": updated_data
            }
        except PermissionError as pe:
            return {"success": False, "error": str(pe), "is_permission": True}
        except Exception as e:
            return {"success": False, "error": str(e), "trace": traceback.format_exc()}

    def delete_records(self, record_ids: List[str]) -> Dict[str, Any]:
        """선택한 레코드 삭제 후 엑셀 동기화"""
        try:
            if not record_ids:
                return {"success": False, "error": "삭제할 항목이 선택되지 않았습니다."}

            records = self.excel_mgr.load_records()
            target_ids = set(record_ids)
            filtered_records = [r for r in records if r["id"] not in target_ids]

            deleted_count = len(records) - len(filtered_records)
            if deleted_count == 0:
                return {"success": False, "error": "삭제 대상 레코드를 찾을 수 없습니다."}

            self.excel_mgr.save_all_records(filtered_records)
            updated_data = self.excel_mgr.get_all_data()
            return {
                "success": True,
                "message": f"총 {deleted_count}건의 결의 데이터가 삭제되었습니다.",
                "data": updated_data
            }
        except PermissionError as pe:
            return {"success": False, "error": str(pe), "is_permission": True}
        except Exception as e:
            return {"success": False, "error": str(e), "trace": traceback.format_exc()}

    def batch_update_status(self, record_ids: List[str], new_status: str) -> Dict[str, Any]:
        """선택한 항목들의 결재상태 일괄 변경"""
        try:
            if not record_ids:
                return {"success": False, "error": "변경할 항목이 선택되지 않았습니다."}

            records = self.excel_mgr.load_records()
            target_ids = set(record_ids)
            updated_count = 0

            for r in records:
                if r["id"] in target_ids:
                    r["status"] = new_status
                    updated_count += 1

            self.excel_mgr.save_all_records(records)
            updated_data = self.excel_mgr.get_all_data()
            return {
                "success": True,
                "message": f"총 {updated_count}건의 결재상태가 '{new_status}'(으)로 일괄 변경되었습니다.",
                "data": updated_data
            }
        except PermissionError as pe:
            return {"success": False, "error": str(pe), "is_permission": True}
        except Exception as e:
            return {"success": False, "error": str(e), "trace": traceback.format_exc()}

    def reload_from_excel(self) -> Dict[str, Any]:
        """엑셀 파일에서 최신 데이터 다시 로드"""
        try:
            data = self.excel_mgr.get_all_data()
            return {
                "success": True,
                "message": "엑셀 파일의 최신 데이터를 성공적으로 동기화했습니다.",
                "data": data
            }
        except Exception as e:
            return {"success": False, "error": str(e), "trace": traceback.format_exc()}

    def restore_backup(self, backup_filename: str) -> Dict[str, Any]:
        """선택한 백업 파일로 엑셀 복원"""
        try:
            self.excel_mgr.restore_backup(backup_filename)
            updated_data = self.excel_mgr.get_all_data()
            return {
                "success": True,
                "message": f"백업본 [{backup_filename}]으로 성공적으로 복원되었습니다.",
                "data": updated_data
            }
        except PermissionError as pe:
            return {"success": False, "error": str(pe), "is_permission": True}
        except Exception as e:
            return {"success": False, "error": str(e), "trace": traceback.format_exc()}

    def open_excel_file(self) -> Dict[str, Any]:
        """엑셀 파일 실행"""
        try:
            if not os.path.exists(self.excel_path):
                return {"success": False, "error": "엑셀 파일을 찾을 수 없습니다."}
            os.startfile(self.excel_path)
            return {"success": True, "message": "Microsoft Excel에서 파일을 열었습니다."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_excel_folder(self) -> Dict[str, Any]:
        """작업 폴더 열기"""
        try:
            if not os.path.exists(self.workspace_dir):
                return {"success": False, "error": "폴더를 찾을 수 없습니다."}
            os.startfile(self.workspace_dir)
            return {"success": True, "message": "탐색기에서 작업 폴더를 열었습니다."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def create_desktop_shortcut(self) -> Dict[str, Any]:
        """바탕화면에 바로가기 생성"""
        try:
            desktop_dir = os.path.join(os.environ.get("USERPROFILE", "C:\\Users\\USER"), "Desktop")
            shortcut_path = os.path.join(desktop_dir, "회계 대시보드.lnk")
            
            dist_exe = os.path.join(self.workspace_dir, "dist", "회계대시보드.exe")
            target_file = dist_exe if os.path.exists(dist_exe) else os.path.join(self.workspace_dir, "회계대시보드_실행.bat")

            if not os.path.exists(dist_exe) and not os.path.exists(target_file):
                python_exe = sys.executable
                main_py = os.path.join(self.workspace_dir, "main.py")
                with open(target_file, "w", encoding="utf-8") as f:
                    f.write(f'@echo off\ncd /d "{self.workspace_dir}"\nstart "" "{python_exe}" "{main_py}"\n')

            vbs_script = f'''
            Set WshShell = CreateObject("WScript.Shell")
            Set Shortcut = WshShell.CreateShortcut("{shortcut_path}")
            Shortcut.TargetPath = "{target_file}"
            Shortcut.WorkingDirectory = "{self.workspace_dir}"
            Shortcut.Description = "2025 회계연도 지출현황 및 원장 대시보드"
            Shortcut.Save
            '''
            vbs_temp = os.path.join(self.workspace_dir, ".temp_shortcut.vbs")
            with open(vbs_temp, "w", encoding="cp949") as f:
                f.write(vbs_script)

            subprocess.run(["cscript", "//Nologo", vbs_temp], check=True)
            if os.path.exists(vbs_temp):
                os.remove(vbs_temp)

            return {
                "success": True,
                "message": f"바탕화면에 바로가기가 성공적으로 생성되었습니다.\n위치: {shortcut_path}",
                "shortcut_path": shortcut_path
            }
        except Exception as e:
            return {"success": False, "error": str(e), "trace": traceback.format_exc()}

    # === 지출안내 도우미 & FAQ API ===
    def get_faq_data(self) -> Dict[str, Any]:
        """FAQ 전체 지식 데이터베이스 로드"""
        try:
            data = self.knowledge_mgr.get_all()
            logs = self.knowledge_mgr.get_question_logs()
            return {"success": True, "data": data, "logs": logs}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def search_faq(self, query: str) -> Dict[str, Any]:
        """일상어 확장 검색"""
        try:
            results = self.knowledge_mgr.search(query)
            return {"success": True, "results": results}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def submit_unresolved_question(self, question_data: Dict[str, Any]) -> Dict[str, Any]:
        """미해결 질문 제출"""
        try:
            res = self.knowledge_mgr.submit_question(question_data)
            return {"success": True, "message": "질문이 등록되었습니다. 관리자가 검토 후 답변을 업데이트합니다.", "log": res["log"]}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def save_faq_item(self, faq_data: Dict[str, Any]) -> Dict[str, Any]:
        """FAQ 항목 등록/수정 (관리자용)"""
        try:
            res = self.knowledge_mgr.save_faq(faq_data)
            all_data = self.knowledge_mgr.get_all()
            return {"success": True, "message": "가이드가 성공적으로 저장되었습니다.", "data": all_data}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def delete_faq_item(self, faq_id: str) -> Dict[str, Any]:
        """FAQ 항목 삭제 (관리자용)"""
        try:
            self.knowledge_mgr.delete_faq(faq_id)
            all_data = self.knowledge_mgr.get_all()
            return {"success": True, "message": "가이드가 삭제되었습니다.", "data": all_data}
        except Exception as e:
            return {"success": False, "error": str(e)}
