@echo off
cd /d "%~dp0"
where pythonw >nul 2>&1
if not errorlevel 1 (
    start "" pythonw "%~dp0audit_overlay.py"
    exit /b
)
where pyw >nul 2>&1
if not errorlevel 1 (
    start "" pyw "%~dp0audit_overlay.py"
    exit /b
)
start "" python "%~dp0audit_overlay.py"
