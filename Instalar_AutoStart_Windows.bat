@echo off
setlocal

set "PROJECT_DIR=%~dp0"
if "%PROJECT_DIR:~-1%"=="\" set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"
set "WATCHER_SCRIPT=%PROJECT_DIR%\game_watcher.pyw"
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "VBS_PATH=%STARTUP_DIR%\PetitPlanetHub_Watcher.vbs"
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
    echo [ERRO] Python 3.10+ nao encontrado.
    exit /b 1
)

if not exist "%WATCHER_SCRIPT%" (
    echo [ERRO] game_watcher.pyw nao encontrado em "%WATCHER_SCRIPT%".
    exit /b 1
)

if not exist "%STARTUP_DIR%" mkdir "%STARTUP_DIR%"

> "%VBS_PATH%" echo Set shell = CreateObject("WScript.Shell")
>> "%VBS_PATH%" echo shell.CurrentDirectory = "%PROJECT_DIR%"
>> "%VBS_PATH%" echo shell.Run """%PY_BIN%"" ""%WATCHER_SCRIPT%""", 0, False

if errorlevel 1 (
    echo [ERRO] Falha ao criar "%VBS_PATH%".
    exit /b 1
)

start "" /D "%PROJECT_DIR%" "%SystemRoot%\System32\wscript.exe" "%VBS_PATH%"

echo [OK] AutoStart instalado em:
echo      "%VBS_PATH%"
echo [OK] Watcher iniciado em segundo plano (PetitPlanet.exe).
endlocal
exit /b 0
