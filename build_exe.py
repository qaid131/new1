import os
import sys
import subprocess

def build():
    workspace = os.path.dirname(os.path.abspath(__file__))
    os.chdir(workspace)
    sys.path.insert(0, workspace)
    print(f"=== Starting PyInstaller Build in {workspace} ===")
    
    python_exe = sys.executable
    main_script = os.path.join(workspace, "main.py")
    ui_dir = os.path.join(workspace, "ui")
    knowledge_file = os.path.join(workspace, "knowledge_data.json")
    
    add_ui_arg = f"{ui_dir};ui"
    add_knowledge_arg = f"{knowledge_file};."
    
    cmd = [
        python_exe, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name", "회계대시보드",
        "--add-data", add_ui_arg,
        "--add-data", add_knowledge_arg,
        "--hidden-import", "openpyxl",
        "--hidden-import", "openpyxl.cell._writer",
        "--hidden-import", "webview",
        "--hidden-import", "clr",
        main_script
    ]
    
    print("Running command:", " ".join(cmd))
    result = subprocess.run(cmd)
    
    if result.returncode == 0:
        exe_path = os.path.join(workspace, "dist", "회계대시보드.exe")
        print("\n" + "="*50)
        print("[빌드 완료] 독립 실행형 윈도우 실행 파일이 생성되었습니다!")
        print(f"EXE 위치: {exe_path}")
        print(f"파일 크기: {os.path.getsize(exe_path) / (1024*1024):.2f} MB")
        print("="*50)
        
        from app_api import AppAPI
        api = AppAPI(os.path.join(workspace, "2025_연간_지출현황_및_처리원장_수정본.xlsx"))
        sc_res = api.create_desktop_shortcut()
        print("[바탕화면 바로가기]:", sc_res.get("message"))
    else:
        print("\n[빌드 실패] 에러 코드:", result.returncode)

if __name__ == "__main__":
    build()
