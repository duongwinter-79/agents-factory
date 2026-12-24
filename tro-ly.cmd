@echo off
REM Opens the dashboard. Options: --chat --new --status --stop --icon on/off --startup on/off
cd /d "%~dp0"
setlocal
set "PY="
python3 -c "" >nul 2>nul && set "PY=python3"
if not defined PY python -c "" >nul 2>nul && set "PY=python"
if not defined PY goto missing
%PY% -m factory assistant %*
exit /b %ERRORLEVEL%

:missing
chcp 65001 >nul
echo Máy chưa có Python, phần mềm mà Trợ lý cần để chạy.
echo Hãy mở terminal và chạy lệnh này để cài: winget install --id Python.Python.3.12 -e
echo Cài xong, hãy chạy lại lệnh vừa rồi. Bạn không cần biết cách dùng Python.
exit /b 2
