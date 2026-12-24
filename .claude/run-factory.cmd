@echo off
REM Internal runner for Claude Code skills. The owner does not type this.
cd /d "%~dp0\.."
setlocal
set "PY="
python3 -c "" >nul 2>nul && set "PY=python3"
if not defined PY python -c "" >nul 2>nul && set "PY=python"
if not defined PY goto missing
%PY% -m factory %*
exit /b %ERRORLEVEL%

:missing
chcp 65001 >nul
echo Máy chưa có Python, phần mềm mà Trợ lý cần để chạy.
exit /b 2
