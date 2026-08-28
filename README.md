# 🏛️ e호조 지출관리 & 2025 회계연도 대시보드 (AI 챗봇 탑재)

> **공무원 지방재정관리시스템(e호조) 실무자를 위한 엑셀 기반 양방향 연동 회계 대시보드 & 오프라인 지출안내 AI 챗봇 메신저**

![License](https://img.shields.io/badge/License-MIT-blue.svg)
![Python](https://img.shields.io/badge/Python-3.11+-brightgreen.svg)
![PyWebView](https://img.shields.io/badge/GUI-PyWebView%20%7C%20HTML5-orange.svg)
![OpenPyXL](https://img.shields.io/badge/Excel-OpenPyXL-blue.svg)

---

## 🌟 주요 기능

### 1. 🤖 e호조 지출안내 AI 챗봇 메신저
* **오프라인 100% 폐쇄망 구동**: 인터넷 및 외부 API 연결 없이 0.001초 만에 응답
* **원클릭 단골 질문 칩**:
  * 📑 홈택스 세금계산서 e호조 미조회 해결
  * 💳 법인카드 전표 매입 시차 및 승인내역 미조회 해결
  * 🔄 원인행위 결재 완료 후 취소/변경 (변경원인행위/취소결의)
  * 🏦 채권자(거래처) 계좌 실명조회 실패 해결
  * ↩️ 결재 완료된 지출결의서 회계과 반려 요청
  * 💰 예산잔액 초과 오류 및 예산 전용 안내
  * 🔑 e호조 사용자 권한 신청 경로
* **💡 3초 역추적 진단 마법사**:
  * 행정 용어를 몰라도 모니터 화면 상태만 클릭하면 5초 만에 정확한 조치법 안내
* **초경량 일상어 동의어 검색 엔진**:
  * 직원들의 일상어 표현(`도장 찍음`, `영수증 잃어버림`, `버튼 회색`, `돈 잘못 보냄`) 자동 매핑
* **미해결 질문 자동 로깅 및 관리자 가이드 등록 기능**

### 2. 📊 경영 요약 대시보드 & 통계 분석
* **핵심 KPI 요약**: 총 지출건수, 연간 총 집행금액, 승인완료액, 결재대기액 실시간 집계
* **인터랙티브 차트**:
  * 📈 1월~12월 월별 지출 및 승인 추이 (이중 Y축 차트)
  * 🏢 부서별 지출 비중 (도넛 차트)
  * 🏷️ 계정과목별 집행 순위 (수평 바 차트)
  * 💳 결제수단 및 결재상태 분포 (파이 차트)

### 3. 📑 엑셀 양방향 실시간 CRUD 원장 관리
* **완벽한 수식 보존**: 공급가액+부가세 자동 계산, 하단 합계행(`=SUM`), 요약 대시보드 시트의 `SUMIFS`/`COUNTIFS` 수식 동적 갱신
* **병합 셀 충돌 방지 및 안전 처리**: OpenPyXL 최적화
* **검색, 필터링, 정렬, 일괄 승인, 일괄 삭제, CSV 내보내기**
* **🛡️ 20단계 자동 안전 백업 & 1클릭 복원**

---

## 🛠️ 기술 스택

* **Backend / Engine**: Python 3.11, OpenPyXL (Excel 엔진), Bottle / PyWebView JS-Python 브릿지
* **Frontend**: HTML5, CSS3 (Modern Flex/Grid, Custom Messenger UI), JavaScript (ES6+), Chart.js (오프라인 번들링)
* **Packaging**: PyInstaller (단일 실행 파일 `.exe` 빌드)

---

## 🚀 실행 및 빌드 방법

### 1. 개발 환경 실행
```bash
# 종속성 설치
pip install openpyxl pywebview PyQt5 pandas pyinstaller

# 프로그램 실행
python main.py
```

### 2. 독립 실행형 `.exe` 빌드
```bash
python build_exe.py
```
* `dist/회계대시보드.exe` 파일이 생성되며, 바탕화면에 바로가기 아이콘이 자동 생성됩니다.

---

## 📁 프로젝트 구조

```
회계대시보드/
├── main.py                     # 데스크톱 윈도우 실행 엔트리포인트
├── app_api.py                  # PyWebView 통신 브릿지 및 API 컨트롤러
├── excel_manager.py            # 엑셀 로드/저장/수식갱신/백업 엔진
├── knowledge_manager.py        # e호조 Q&A 지식베이스 & 동의어 검색엔진
├── knowledge_data.json         # e호조 10대 실무 매뉴얼 및 동의어 데이터
├── build_exe.py                # PyInstaller 원클릭 .exe 빌드 스크립트
├── 2025_연간_지출현황_및_처리원장_수정본.xlsx # 메인 엑셀 원장 파일
└── ui/                         # 모던 프론트엔드 UI 리소스
    ├── index.html              # 메인 인터페이스 (챗봇, 대시보드, 원장)
    ├── style.css               # 메신저 말풍선 및 반응형 대시보드 스타일
    ├── app.js                  # 챗봇 엔진, CRUD 이벤트 및 차트 렌더러
    └── chart.umd.min.js        # 오프라인 폐쇄망 지원 Chart.js
```
