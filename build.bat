@echo off
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 exit /b 1
python -m PyInstaller --noconfirm --clean suco_ap.spec
if errorlevel 1 exit /b 1
echo.
echo Pronto: dist\SucoAP.exe
endlocal
