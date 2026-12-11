@echo off
cd /d "%~dp0"
python -m suco_ap
if errorlevel 1 (
  echo.
  echo Nao foi possivel abrir. Instale as dependencias:
  echo   python -m pip install -r requirements.txt
  pause
)
