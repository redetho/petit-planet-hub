@echo off
setlocal

set "PROJECT_DIR=%~dp0"
if "%PROJECT_DIR:~-1%"=="\" set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"
set "APP_SCRIPT=%PROJECT_DIR%\app.py"
set "PY_BIN="

if exist "%PROJECT_DIR%\.venv\Scripts\pythonw.exe" set "PY_BIN=%PROJECT_DIR%\.venv\Scripts\pythonw.exe"
if not defined PY_BIN if exist "%LOCALAPPDATA%\Programs\Python\Python313\pythonw.exe" set "PY_BIN=%LOCALAPPDATA%\Programs\Python\Python313\pythonw.exe"
if not defined PY_BIN if exist "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" set "PY_BIN=%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe"
if not defined PY_BIN if exist "%LOCALAPPDATA%\Programs\Python\Python311\pythonw.exe" set "PY_BIN=%LOCALAPPDATA%\Programs\Python\Python311\pythonw.exe"
if not defined PY_BIN if exist "%LOCALAPPDATA%\Programs\Python\Python314\pythonw.exe" set "PY_BIN=%LOCALAPPDATA%\Programs\Python\Python314\pythonw.exe"

if not defined PY_BIN (
    for /f "delims=" %%P in ('where pythonw.exe 2^>nul') do (
        echo %%P | find /i "WindowsApps" >nul
        if errorlevel 1 if not defined PY_BIN set "PY_BIN=%%P"
    )
)

if not defined PY_BIN if exist "%PROJECT_DIR%\.venv\Scripts\python.exe" set "PY_BIN=%PROJECT_DIR%\.venv\Scripts\python.exe"
if not defined PY_BIN if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "PY_BIN=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not defined PY_BIN if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY_BIN=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY_BIN if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" set "PY_BIN=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if not defined PY_BIN if exist "%LOCALAPPDATA%\Programs\Python\Python314\python.exe" set "PY_BIN=%LOCALAPPDATA%\Programs\Python\Python314\python.exe"

if not defined PY_BIN (
    for /f "delims=" %%P in ('where python.exe 2^>nul') do (
        echo %%P | find /i "WindowsApps" >nul
        if errorlevel 1 if not defined PY_BIN set "PY_BIN=%%P"
    )
)

if not defined PY_BIN (
    echo [ERRO] Python 3.10+ nao encontrado. Execute o PetitPlanetHub-Instalador.exe.
    pause
    exit /b 1
)

if not exist "%APP_SCRIPT%" (
    echo [ERRO] app.py nao encontrado em "%APP_SCRIPT%".
    pause
    exit /b 1
)

cd /d "%PROJECT_DIR%"
start "" /D "%PROJECT_DIR%" "%PY_BIN%" "%APP_SCRIPT%"
endlocal
exit /b 0
