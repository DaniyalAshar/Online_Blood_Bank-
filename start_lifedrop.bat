@echo off
setlocal
cd /d "%~dp0"

if "%DB_USER%"=="" set "DB_USER=root"
if "%DB_NAME%"=="" set "DB_NAME=blood_bank"
if "%DB_HOST%"=="" set "DB_HOST=localhost"
if "%DB_PASSWORD%"=="" (
    set /p "DB_PASSWORD=Enter MySQL password: "
)

echo Starting LifeDrop...
python server.py
echo.
echo LifeDrop stopped.
pause
