param([string]$Python = "python", [string]$ISCC = "")
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
Set-Location $PSScriptRoot
function Invoke-Checked {
    param([string]$Exe,[string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Proceso fallido: $Exe (codigo $LASTEXITCODE)" }
}
Invoke-Checked $Python @("-c","import sys,struct,platform; assert sys.platform=='win32' and struct.calcsize('P')==8 and sys.version_info[:2]==(3,13) and platform.machine().upper()=='AMD64', 'Se requiere Python 3.13 x64 en Windows'")
Invoke-Checked $Python @("-m","pip","install","--only-binary=:all:","-r","requirements-build.txt")
Invoke-Checked $Python @("-m","pip","check")
Invoke-Checked $Python @("-m","compileall","-q",".")
Invoke-Checked $Python @("-m","unittest","-v")
Invoke-Checked $Python @("auditoria_ui.py")
Invoke-Checked $Python @("-m","PyInstaller","--noconfirm","--clean","--onedir","--windowed","--noupx","--name","Orienta360","--add-data","schema.sql;.","--collect-all","sqlcipher3","--collect-all","pypdfium2","--collect-all","pypdfium2_raw","--collect-all","docx","--collect-all","reportlab","--copy-metadata","sqlcipher3","--copy-metadata","pypdfium2","--copy-metadata","python-docx","--copy-metadata","reportlab","lanzador.py")
$report = Join-Path $PWD "build-smoke.json"
if (Test-Path $report) { Remove-Item -LiteralPath $report }
$exe = Join-Path $PWD "dist\Orienta360\Orienta360.exe"
$p = Start-Process -FilePath $exe -ArgumentList @("--self-test", ('"{0}"' -f $report)) -PassThru
if (-not $p.WaitForExit(120000)) { $p.Kill(); throw "Autoprueba excede el limite" }
$p.Refresh()
if (-not (Test-Path $report)) { throw "El ejecutable no produjo el informe" }
Get-Content $report
if ($p.ExitCode -ne 0 -or -not (Get-Content $report -Raw | ConvertFrom-Json).ok) { throw "Autoprueba fallida" }
if (-not $ISCC) {
    $cmd=Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if ($cmd) { $ISCC=$cmd.Source }
    else { $ISCC=Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe" }
    if (-not (Test-Path $ISCC)) { $ISCC=Join-Path ([Environment]::GetEnvironmentVariable("ProgramFiles(x86)")) "Inno Setup 6\ISCC.exe" }
}
if (-not (Test-Path $ISCC)) { throw "Instale Inno Setup 6 desde su sitio oficial o indique -ISCC" }
Invoke-Checked $ISCC @("installer\Orienta360.iss")
$setup=Join-Path $PWD "release\Orienta360-0.37.2-DEMO-x64-Setup.exe"
if (-not (Test-Path $setup)) { throw "No se ha producido el instalador" }
$hash=(Get-FileHash -LiteralPath $setup -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  Orienta360-0.37.2-DEMO-x64-Setup.exe" | Set-Content -Encoding ascii (Join-Path $PWD "release\SHA256SUMS.txt")
Write-Host "Instalador DEMO sin firma. Pendiente prueba de instalacion en Windows 10 y 11."
