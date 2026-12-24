@echo off
REM Terminal Ads Manager CSV analysis for the factory. Owner does not run Python.
cd /d "%~dp0"
setlocal
set "PY="
python3 -c "" >nul 2>nul && set "PY=python3"
if not defined PY python -c "" >nul 2>nul && set "PY=python"
if not defined PY goto missing
%PY% -m factory ads-csv %*
exit /b %ERRORLEVEL%

:missing
chcp 65001 >nul
echo Máy chưa có Python, phần mềm mà Trợ lý cần để chạy.
echo Hãy mở terminal và chạy lệnh này để cài: winget install --id Python.Python.3.12 -e
echo Cài xong, hãy chạy lại lệnh vừa rồi. Bạn không cần biết cách dùng Python.
exit /b 2
