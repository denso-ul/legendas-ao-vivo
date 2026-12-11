@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "VENV=%LOCALAPPDATA%\LegendasAoVivo\venv"
echo Instalando o Legendas ao Vivo. Na primeira vez baixa uns 5 GB e pode demorar.
where uv >nul 2>nul
if errorlevel 1 (
  echo Instalando o uv...
  winget install --id astral-sh.uv -e --accept-source-agreements --accept-package-agreements
  echo.
  echo Feche esta janela e abra o Instalar.bat de novo.
  pause
  exit /b
)
if not exist "%VENV%\Scripts\python.exe" (
  uv venv --python-preference only-managed --python 3.12 "%VENV%"
  if errorlevel 1 goto erro
)
uv pip install --python "%VENV%\Scripts\python.exe" -r requirements.txt
if errorlevel 1 goto erro
"%VENV%\Scripts\python.exe" baixar_modelos.py
if errorlevel 1 goto erro
echo.
echo Pronto! Agora abra o arquivo "Iniciar Legendas.bat".
pause
exit /b 0
:erro
echo.
echo Algo deu errado. Veja a mensagem acima e tente de novo.
pause
exit /b 1
