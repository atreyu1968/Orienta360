# Compilar paquete local del servicio nativo. No instala ni inicia el servicio.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$project=Split-Path -Parent $PSScriptRoot
Push-Location $project
try {
    python -m pip install 'pywin32>=308,<400' 'pyinstaller>=6.12,<7' 'psycopg[binary]>=3.2,<4' 'cryptography>=44,<48'
    if ($LASTEXITCODE -ne 0) { throw 'Dependencias no instaladas' }
    python -m PyInstaller --noconfirm --clean --onedir --name Orienta360Server --collect-all psycopg_binary --hidden-import win32timezone --hidden-import servicemanager --add-data 'schema.sql;.' windows_service.py
    if ($LASTEXITCODE -ne 0) { throw 'Compilación fallida' }
    $exe=Join-Path $project 'dist\Orienta360Server\Orienta360Server.exe'
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Ejecutable no generado' }
    Get-FileHash -LiteralPath $exe -Algorithm SHA256
} finally {
    Pop-Location
}
