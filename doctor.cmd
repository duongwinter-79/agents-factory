@echo off
REM Terminal doctor for the factory.
cd /d "%~dp0"
where python3 >nul 2>nul && (
  python3 -m factory doctor %*
  exit /b %ERRORLEVEL%
)
where python >nul 2>nul && (
  python -m factory doctor %*
  exit /b %ERRORLEVEL%
)
echo Máy chưa có bộ chạy nội bộ của nhà máy.
echo Mở terminal và chạy một lệnh này: winget install --id Python.Python.3.12 -e
echo Không cần tìm trang cài. Không cần học Python.
exit /b 2
