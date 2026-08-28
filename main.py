import os
import sys
import webview
from app_api import AppAPI

def get_base_dir():
    """실행 환경(스크립트 vs PyInstaller 패키징)에 따른 기본 디렉터리 경로 반환"""
    if getattr(sys, 'frozen', False):
        return getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))

def get_excel_path():
    """엑셀 파일 경로 탐색"""
    candidates = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "2025_연간_지출현황_및_처리원장_수정본.xlsx"),
        os.path.join(os.path.dirname(sys.executable), "2025_연간_지출현황_및_처리원장_수정본.xlsx"),
        r"c:\Users\USER\Desktop\4기 최열준\3일차\회계대시보드\2025_연간_지출현황_및_처리원장_수정본.xlsx"
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    # 기본 경로 반환
    return candidates[0]

def main():
    base_dir = get_base_dir()
    excel_path = get_excel_path()
    
    # UI HTML 경로 탐색
    ui_html_path = os.path.join(base_dir, "ui", "index.html")
    if not os.path.exists(ui_html_path):
        # 만약 freeze 환경에서 직접 경로
        ui_html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui", "index.html")

    print(f"[Launcher] Base dir: {base_dir}")
    print(f"[Launcher] Excel path: {excel_path}")
    print(f"[Launcher] UI path: {ui_html_path}")

    # 백엔드 API 브릿지 생성
    api = AppAPI(excel_path)

    # 창 생성
    window = webview.create_window(
        title="2025 회계연도 지출현황 및 원장 대시보드 (양방향 동기화)",
        url=ui_html_path,
        js_api=api,
        width=1380,
        height=880,
        min_size=(1050, 680),
        background_color="#f8fafc"
    )

    # 애플리케이션 시작
    webview.start(debug=False)

if __name__ == "__main__":
    main()
