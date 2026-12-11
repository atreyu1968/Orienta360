# Compilar instalador EXE local a partir de un paquete PostgreSQL previamente aprobado.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$PostgresPackage,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$PostgresSha256,
    [string]$ISCC = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$project=Split-Path -Parent $PSScriptRoot
$package=(Resolve-Path -LiteralPath $PostgresPackage).Path
if ((Get-FileHash -LiteralPath $package -Algorithm SHA256).Hash -ne $PostgresSha256) { throw 'Paquete PostgreSQL no aprobado' }
if (-not (Test-Path -LiteralPath $ISCC -PathType Leaf)) { throw 'Falta compilador Inno Setup' }
foreach ($name in @('Orienta360Server','Orienta360Setup')) {
    if (-not (Test-Path -LiteralPath (Join-Path $project "dist\$name\$name.exe") -PathType Leaf)) { throw "Falta compilar $name" }
}
$inputDir=Join-Path $project 'installer-input'
if (Test-Path -LiteralPath $inputDir) { throw 'Directorio temporal previo: no sobrescribir' }
New-Item -ItemType Directory -Path $inputDir | Out-Null
try {
    $copy=Join-Path $inputDir 'postgresql.zip'
    Copy-Item -LiteralPath $package -Destination $copy
    if ((Get-FileHash -LiteralPath $copy -Algorithm SHA256).Hash -ne $PostgresSha256) { throw 'Copia no coincide con huella aprobada' }
    & $ISCC "/DPgSha256=$PostgresSha256" (Join-Path $PSScriptRoot 'Orienta360Server.iss')
    if ($LASTEXITCODE -ne 0) { throw 'Compilacion Inno Setup fallida' }
    $output=Join-Path $project 'release\Orienta360-0.40-Server-DEMO-x64-Setup.exe'
    if (-not (Test-Path -LiteralPath $output -PathType Leaf)) { throw 'Instalador no generado' }
    $hash=(Get-FileHash -LiteralPath $output -Algorithm SHA256).Hash
    [IO.File]::WriteAllText("$output.sha256","$hash  $([IO.Path]::GetFileName($output))`r`n")
    Write-Output $output
} finally {
    Remove-Item -LiteralPath $inputDir -Recurse -Force
}
