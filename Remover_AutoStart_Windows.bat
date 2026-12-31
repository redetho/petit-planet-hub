@echo off
setlocal

set "PROJECT_DIR=%~dp0"
if "%PROJECT_DIR:~-1%"=="\" set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"
set "LOCK_FILE=%PROJECT_DIR%\data\.watcher.lock"
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "VBS_PATH=%STARTUP_DIR%\PetitPlanetHub_Watcher.vbs"

if exist "%VBS_PATH%" (
    del /f /q "%VBS_PATH%"
    echo [OK] Removido do Startup: "%VBS_PATH%"
) else (
    echo [INFO] Atalho de Startup nao encontrado: "%VBS_PATH%"
)

if exist "%LOCK_FILE%" (
    powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$lockPath = '%LOCK_FILE%'; try { $data = Get-Content -Raw -LiteralPath $lockPath | ConvertFrom-Json } catch { $data = $null }; if ($data -and $data.pid) { $pidVal = [int]$data.pid; $proc = Get-CimInstance Win32_Process -Filter ('ProcessId = ' + $pidVal) -ErrorAction SilentlyContinue; if ($proc -and ($proc.Name -match '^pythonw?\.exe$') -and ($proc.CommandLine -like '*game_watcher.pyw*')) { Stop-Process -Id $pidVal -Force -ErrorAction SilentlyContinue; Write-Host ('[OK] Watcher PID ' + $pidVal + ' encerrado com seguranca.') } else { Write-Host ('[INFO] PID ' + $pidVal + ' nao corresponde ao watcher ativo.') } }; Remove-Item -LiteralPath $lockPath -Force -ErrorAction SilentlyContinue"
) else (
    echo [INFO] Lockfile do watcher nao encontrado.
)

endlocal
exit /b 0
