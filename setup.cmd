@echo off
REM Prepares the machine, asks a few questions in Vietnamese, then opens the assistant.
cd /d "%~dp0"
setlocal
set "PY="
python3 -c "" >nul 2>nul && set "PY=python3"
if not defined PY python -c "" >nul 2>nul && set "PY=python"
if not defined PY goto missing
:run
"%PY%" -m factory setup --guide %*
exit /b %ERRORLEVEL%

:missing
chcp 65001 >nul
echo Máy chưa có Python, phần mềm mà Trợ lý cần để chạy.
echo Lệnh cài đặt: winget install --id Python.Python.3.12 -e
set "OK="
set /p "OK=Cài ngay bây giờ? Gõ y rồi Enter để đồng ý: "
if /i not "%OK%"=="y" exit /b 2
winget install --id Python.Python.3.12 -e
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if exist "%PY%" goto run
echo Cài xong, hãy mở một cửa sổ terminal mới rồi chạy lại .\setup.cmd.
exit /b 2
