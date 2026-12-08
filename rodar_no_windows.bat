@echo off
setlocal
pushd "%~dp0"
set "PLAYWRIGHT_BROWSERS_PATH=%CD%\.browsers"
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul
  if errorlevel 1 (
    python -m venv .venv
  ) else (
    py -3.12 -m venv .venv
    if errorlevel 1 py -3 -m venv .venv
  )
)
if not exist ".venv\Scripts\python.exe" goto :erro
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :erro
".venv\Scripts\python.exe" -m playwright install chromium
if errorlevel 1 goto :erro
set "FFMPEG=ffmpeg"
if exist "tools\ffmpeg\bin\ffmpeg.exe" set "FFMPEG=%CD%\tools\ffmpeg\bin\ffmpeg.exe"
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 goto :erro
REM Os resultados locais ficam separados: nao alteram as listas/estado da raiz.
".venv\Scripts\python.exe" gerar_m3u.py --browser-audit --ffmpeg "%FFMPEG%" --output testes_locais --workers 8 --seconds 4 --timeout 40
if errorlevel 1 goto :erro
echo.
echo Concluido. Abra testes_locais\lista_confirmada.m3u no VLC ou SS IPTV.
echo Nenhuma configuracao global do Windows foi alterada.
popd
pause
exit /b 0
:erro
echo.
echo Falha. Leia a mensagem acima. Instale Python 3.12 e FFmpeg conforme README.
popd
pause
exit /b 1
