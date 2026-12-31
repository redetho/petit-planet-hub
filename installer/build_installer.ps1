$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
$Dist = Join-Path $Root 'dist'
$Csc = 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'

if (-not (Test-Path $Csc)) {
    throw "csc.exe nao encontrado em $Csc"
}

New-Item -ItemType Directory -Force -Path $Dist | Out-Null

$ExeOut = Join-Path $Dist 'PetitPlanetHub-Instalador.exe'
$Icon = Join-Path $Root 'web\app.ico'
$Source = Join-Path $PSScriptRoot 'PetitPlanetHubInstaller.cs'

Write-Host "[1/2] Compilando PetitPlanetHub-Instalador.exe..."
& $Csc `
    '/target:winexe' `
    '/optimize+' `
    "/win32icon:$Icon" `
    "/out:$ExeOut" `
    '/r:System.Windows.Forms.dll' `
    '/r:System.Drawing.dll' `
    '/r:System.IO.Compression.dll' `
    '/r:System.IO.Compression.FileSystem.dll' `
    "$Source"

if ($LASTEXITCODE -ne 0 -or -not (Test-Path $ExeOut)) {
    throw "Falha ao compilar o instalador (exit $LASTEXITCODE)."
}

$ExeSize = (Get-Item $ExeOut).Length
Write-Host "[OK] $ExeOut ($ExeSize bytes)"

Write-Host "[2/2] Gerando PetitPlanetHub-v0.6.5-Portatil.zip..."
$ZipOut = Join-Path $Dist 'PetitPlanetHub-v0.6.5-Portatil.zip'
if (Test-Path $ZipOut) { Remove-Item -Force $ZipOut }

$StageRoot = Join-Path $env:TEMP ('pph_zip_stage_' + [Guid]::NewGuid().ToString('N'))
$Stage = Join-Path $StageRoot 'PetitPlanetHub'
New-Item -ItemType Directory -Force -Path $Stage | Out-Null

try {
    $SkipTopDirs = @('.git', 'dist', 'build', '.venv', 'venv', '__pycache__', '.update_backup')
    Get-ChildItem -LiteralPath $Root -Force | ForEach-Object {
        $name = $_.Name
        if ($SkipTopDirs -contains $name) { return }
        if ($name -like '*.lnk' -or $name -like '*.log' -or $name -like '*.tmp') { return }

        $dest = Join-Path $Stage $name
        if ($_.PSIsContainer) {
            if ($name -eq 'data') {
                New-Item -ItemType Directory -Force -Path $dest | Out-Null
                Get-ChildItem -LiteralPath $_.FullName -File | Where-Object {
                    $_.Name -notin @('user_state.json', 'wiki_image_index.json', 'meowdb_image_index.json', '.watcher.lock')
                } | ForEach-Object {
                    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $dest $_.Name) -Force
                }
            } elseif ($name -eq 'tests') {
                # skip internal test suite in friend portable zip
                return
            } else {
                Copy-Item -LiteralPath $_.FullName -Destination $dest -Recurse -Force
                Get-ChildItem -LiteralPath $dest -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
            }
        } else {
            Copy-Item -LiteralPath $_.FullName -Destination $dest -Force
        }
    }

    Compress-Archive -Path $Stage -DestinationPath $ZipOut -CompressionLevel Optimal -Force
} finally {
    if (Test-Path $StageRoot) { Remove-Item -Recurse -Force $StageRoot -ErrorAction SilentlyContinue }
}

$ZipSize = (Get-Item $ZipOut).Length
Write-Host "[OK] $ZipOut ($ZipSize bytes)"
