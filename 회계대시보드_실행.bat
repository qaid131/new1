@echo off
chcp 65001 > nul
setlocal
cd /d "%~dp0"

if exist "dist\회계대시보드.exe" (
    start "" "dist\회계대시보드.exe"
) else (
    start "" "C:\Users\USER\AppData\Local\Python311\pythonw.exe" "main.py"
)
