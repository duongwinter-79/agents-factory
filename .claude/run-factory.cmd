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
echo Máy chưa có bộ chạy nội bộ của trợ lý.
exit /b 2
