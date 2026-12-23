@echo off
REM Internal runner for Claude Code skills. The owner does not type this.
cd /d "%~dp0\.."
where python3 >nul 2>nul && (
  python3 -m factory %*
  exit /b %ERRORLEVEL%
)
where python >nul 2>nul && (
  python -m factory %*
  exit /b %ERRORLEVEL%
)
echo Máy chưa có bộ chạy nội bộ của nhà máy.
exit /b 2
