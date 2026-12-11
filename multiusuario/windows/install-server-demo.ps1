# Orquestador de instalación experimental, exclusivamente DEMO.
# Requiere paquete PostgreSQL 17 aprobado y binarios precompilados.
# No es todavía el instalador EXE distribuible.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$PostgresPackage,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$PostgresSha256
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if ($PSVersionTable.PSEdition -ne 'Desktop') { throw 'Usar Windows PowerShell 5.1' }
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
if (-not ([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Se requiere administrador' }
$root=Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'Orienta360-Server-DEMO'
if (Test-Path -LiteralPath $root) { throw 'Existe una preparación anterior; no sobrescribir' }
foreach ($name in @('Orienta360-PostgreSQL-DEMO','Orienta360-Server-DEMO')) {
    if (Get-Service -Name $name -ErrorAction SilentlyContinue) { throw 'Servicio existente; no modificar' }
}
foreach ($port in @(55432,8443)) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) { throw "Puerto ocupado: $port" }
}
$package=(Resolve-Path -LiteralPath $PostgresPackage).Path
if ((Get-FileHash -LiteralPath $package -Algorithm SHA256).Hash -ne $PostgresSha256) { throw 'Huella del paquete incorrecta' }
$project=Split-Path -Parent $PSScriptRoot
$built=Join-Path $project 'dist\Orienta360Server'
if (-not (Test-Path -LiteralPath (Join-Path $built 'Orienta360Server.exe') -PathType Leaf)) { throw 'Compilar servicio previamente' }
$helper=Join-Path $project 'dist\Orienta360Setup\Orienta360Setup.exe'
if (-not (Test-Path -LiteralPath $helper -PathType Leaf)) { throw 'Falta herramienta de instalacion compilada' }
& $helper self-test
if ($LASTEXITCODE -ne 0) { throw 'Autoprueba de instalacion fallida' }
$phase='directorios'
try {
    & (Join-Path $PSScriptRoot 'prepare-directories.ps1')
    $phase='binarios PostgreSQL'
    & (Join-Path $PSScriptRoot 'deploy-postgresql.ps1') -Package $package -ExpectedSha256 $PostgresSha256
    $phase='instancia PostgreSQL'
    & (Join-Path $PSScriptRoot 'init-postgresql.ps1')
    $phase='base Orienta360'
    & $helper initialize
    if ($LASTEXITCODE -ne 0) { throw 'Inicialización Orienta360 fallida' }
    $phase='archivos de servicio'
    & (Join-Path $PSScriptRoot 'prepare-runtime.ps1')
    $program=Join-Path $root 'Server'
    if (Test-Path -LiteralPath $program) { throw 'Directorio de programa existente' }
    New-Item -ItemType Directory -Path $program | Out-Null
    # El directorio raíz solo permite escritura al sistema y administradores.
    Get-ChildItem -LiteralPath $built -Force | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination $program -Recurse
    }
    $phase='registro servicio central'
    & (Join-Path $PSScriptRoot 'register-server.ps1')
    $phase='prueba autenticada'
    & $helper smoke
    if ($LASTEXITCODE -ne 0) { throw 'Prueba autenticada fallida' }
    Write-Output 'Instalación experimental local completada.'
} catch {
    # No borrar datos ni regenerar credenciales ante un fallo.
    # Deshabilitar el arranque automático del servicio central fallido.
    $s=Get-Service -Name 'Orienta360-Server-DEMO' -ErrorAction SilentlyContinue
    if ($s) {
        Stop-Service -Name $s.Name -ErrorAction SilentlyContinue
        Set-Service -Name $s.Name -StartupType Manual -ErrorAction SilentlyContinue
    }
    throw "Instalación no completada en fase: $phase. Conservar directorios para diagnóstico."
}
