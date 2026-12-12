# Compilar asistente de incorporación de terminal DEMO para Windows.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$project=Split-Path -Parent $PSScriptRoot
Push-Location $project
try {
    python -m pip install 'pywin32>=308,<400' 'pyinstaller>=6.12,<7' 'cryptography>=44,<48' 'reportlab==4.4.0' 'python-docx==1.2.0' 'pypdfium2==5.8.0'
    if ($LASTEXITCODE -ne 0) { throw 'Dependencias no instaladas' }
    # Ejecutar la autoprueba en consola antes de congelar el ejecutable.
    python terminal_wizard.py --self-test
    if ($LASTEXITCODE -ne 0) { throw 'Autoprueba Python fallida' }
    python -m PyInstaller --noconfirm --clean --onedir --windowed --name Orienta360Terminal --hidden-import win32timezone --collect-all pypdfium2 --collect-all pypdfium2_raw terminal_wizard.py
    if ($LASTEXITCODE -ne 0) { throw 'Compilacion fallida' }
    $exe=Join-Path $project 'dist\Orienta360Terminal\Orienta360Terminal.exe'
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Ejecutable no generado' }
    $proc=Start-Process -FilePath $exe -ArgumentList '--self-test' -PassThru
    if (-not $proc.WaitForExit(60000)) {
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
        throw 'Autoprueba bloqueada durante 60 segundos'
    }
    $proc.Refresh()
    if ($proc.ExitCode -ne 0) { throw 'Autoprueba del terminal fallida' }
    Get-FileHash -LiteralPath $exe -Algorithm SHA256
} finally {
    Pop-Location
}
