@echo off
setlocal
if "%DB_USER%"=="" set "DB_USER=root"
if "%DB_NAME%"=="" set "DB_NAME=blood_bank"
if "%DB_HOST%"=="" set "DB_HOST=localhost"
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set "STAMP=%%i"
set "OUT=%~dp0blood_bank_backup_%STAMP%.sql"
echo Backing up database %DB_NAME% to:
echo %OUT%
mysqldump -h "%DB_HOST%" -u "%DB_USER%" -p "%DB_NAME%" > "%OUT%"
if errorlevel 1 (
  echo Backup failed. Check MySQL credentials and mysqldump availability.
  del "%OUT%" 2>nul
) else (
  echo Backup completed successfully.
)
pause
