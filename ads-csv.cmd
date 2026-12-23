@echo off
REM Terminal Ads Manager CSV analysis for the factory. Owner does not run Python.
cd /d "%~dp0"
where python3 >nul 2>nul && (
  python3 -m factory ads-csv %*
  exit /b %ERRORLEVEL%
)
where python >nul 2>nul && (
  python -m factory ads-csv %*
  exit /b %ERRORLEVEL%
)
echo Máy chưa có bộ chạy nội bộ của nhà máy.
echo Mở terminal và chạy một lệnh này: winget install --id Python.Python.3.12 -e
echo Không cần tìm trang cài. Không cần học Python.
exit /b 2
