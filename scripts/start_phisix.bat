@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..\..") do set "WORKSPACE_DIR=%%~fI"
set "PHISIX_DIR=%WORKSPACE_DIR%\phisix"

if not exist "%PHISIX_DIR%\pom.xml" (
    echo ERROR: Could not find phisix folder at "%PHISIX_DIR%".
    echo Clone https://github.com/phisix-org/phisix next to code_and_excel first.
    pause
    exit /b 1
)

rem Prefer Eclipse Temurin JDK 21 if installed so App Engine devserver matches Java 21 target
for /d %%J in ("C:\Program Files\Eclipse Adoptium\jdk-21*") do (
    if exist "%%~J\bin\java.exe" set "JAVA_HOME=%%~J"
)

echo Starting local Java Phisix microservice at http://localhost:8080/stocks.json ...
cd /d "%PHISIX_DIR%"
mvn appengine:run
pause
