# Preparación de binarios PostgreSQL DEMO desde paquete local aprobado.
# No inicia servicios ni inicializa bases de datos.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Package,
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-fA-F0-9]{64}$')][string]$ExpectedSha256
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
$principal=[Security.Principal.WindowsPrincipal]::new($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Se requiere administrador' }
$root=Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'Orienta360-Server-DEMO'
if (-not (Test-Path -LiteralPath $root -PathType Container)) { throw 'Preparar directorios privados primero' }
$acl=Get-Acl -LiteralPath $root
if (-not $acl.AreAccessRulesProtected) { throw 'Directorio sin ACL protegida' }
$rules=@($acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
if ($rules.Count -ne 2) { throw 'ACL inesperada' }
foreach ($rule in $rules) {
    if ($rule.IdentityReference.Value -notin @('S-1-5-18','S-1-5-32-544') -or $rule.AccessControlType -ne 'Allow') { throw 'ACL inesperada' }
}
if ((Get-Item -LiteralPath $root).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Ruta redirigida' }
$dest=Join-Path $root 'PostgreSQL'
if (Test-Path -LiteralPath $dest) { throw 'Binarios existentes: conservar sin cambios' }
$stage=Join-Path $root ('pg-stage-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $stage | Out-Null
try {
    $archive=Join-Path $stage 'package.zip'
    Copy-Item -LiteralPath $Package -Destination $archive
    if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $ExpectedSha256) { throw 'Huella incorrecta' }
    $expanded=Join-Path $stage 'expanded'
    Expand-Archive -LiteralPath $archive -DestinationPath $expanded
    $candidate=Join-Path $expanded 'pgsql'
    foreach ($file in @('bin\postgres.exe','bin\initdb.exe','bin\pg_ctl.exe','bin\psql.exe','bin\pg_dump.exe','bin\pg_restore.exe')) {
        if (-not (Test-Path -LiteralPath (Join-Path $candidate $file) -PathType Leaf)) { throw 'Paquete incompleto' }
    }
    $version=& (Join-Path $candidate 'bin\postgres.exe') --version
    if ($LASTEXITCODE -ne 0 -or $version -notmatch '^postgres \(PostgreSQL\) 17\.') { throw 'Versión PostgreSQL incompatible' }
    Move-Item -LiteralPath $candidate -Destination $dest
    Write-Output 'Binarios PostgreSQL 17 DEMO preparados; no se ha iniciado ninguna instancia.'
} finally {
    if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
}
