@echo off
REM Owner checks or changes the kill switch. Turning it off needs an interactive terminal.
cd /d "%~dp0"
setlocal
set "PY="
python3 -c "" >nul 2>nul && set "PY=python3"
if not defined PY python -c "" >nul 2>nul && set "PY=python"
if not defined PY goto missing
%PY% -m factory kill-switch %*
exit /b %ERRORLEVEL%

:missing
echo Máy chưa có bộ chạy nội bộ của trợ lý.
echo Mở terminal và chạy một lệnh này: winget install --id Python.Python.3.12 -e
echo Không cần tìm trang cài. Không cần học Python.
exit /b 2
