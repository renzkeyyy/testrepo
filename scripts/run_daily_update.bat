@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..") do set "APP_DIR=%%~fI"
set "LOG_FILE=%SCRIPT_DIR%scheduler.log"

call :find_python
if not defined PY_EXE (
    echo [%date% %time%] ERROR: Python with openpyxl/requests not found. >> "%LOG_FILE%"
    exit /b 1
)

echo ================================================== >> "%LOG_FILE%"
echo [%date% %time%] Starting scheduled PSE market update >> "%LOG_FILE%"
"%PY_EXE%" "%APP_DIR%\updater.py" >> "%LOG_FILE%" 2>&1
set "EXIT_CODE=%errorlevel%"
echo [%date% %time%] Finished with exit code %EXIT_CODE% >> "%LOG_FILE%"
exit /b %EXIT_CODE%

:find_python
for %%P in (
    "%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
) do (
    if exist %%~P (
        set "PY_EXE=%%~P"
        goto :eof
    )
)
where python >nul 2>&1 && set "PY_EXE=python"
goto :eof
