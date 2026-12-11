@echo off
if not exist "%LOCALAPPDATA%\LegendasAoVivo\venv\Scripts\pythonw.exe" (
  echo Abra primeiro o arquivo Instalar.bat.
  pause
  exit /b 1
)
start "" "%LOCALAPPDATA%\LegendasAoVivo\venv\Scripts\pythonw.exe" "%~dp0app.py"
