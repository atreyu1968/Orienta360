# Preparar exclusivamente archivos necesarios para el proceso servidor.
# No iniciar el servicio ni abrir puertos. DEMO.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
if (-not ([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Se requiere administrador' }
$root=Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'Orienta360-Server-DEMO'
$source=Join-Path $root 'Configuration\instance'
$dest=Join-Path $root 'Runtime'
if (Test-Path -LiteralPath $dest) { throw 'Runtime existente: no sobrescribir' }
$allowed=@('S-1-5-18','S-1-5-32-544')
foreach ($dir in @($root,(Join-Path $root 'Configuration'),$source)) {
    if (-not (Test-Path -LiteralPath $dir -PathType Container)) { throw 'Configuración incompleta' }
    if ((Get-Item -LiteralPath $dir).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Ruta redirigida' }
    # Configuration e instance no deben permitir lectura a cuentas ordinarias.
    if ($dir -ne $root) {
        # Rechazar cualquier ACL no prevista; no corregir permisos de datos existentes.
        foreach ($rule in (Get-Acl -LiteralPath $dir).GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
            if ($rule.IdentityReference.Value -notin $allowed -or $rule.AccessControlType -ne 'Allow') { throw 'ACL inesperada en configuración privada' }
        }
    }
}
$files=@('service.dpapi','server.pem','server.key','ca.pem')
foreach ($file in $files) {
    $path=Join-Path $source $file
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw 'Faltan archivos de servidor' }
    if ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Archivo redirigido' }
}
if ($PSVersionTable.PSEdition -ne 'Desktop') { throw 'Requiere Windows PowerShell 5.1' }
$acl=[Security.AccessControl.DirectorySecurity]::new()
$acl.SetAccessRuleProtection($true,$false)
$acl.SetOwner([Security.Principal.SecurityIdentifier]::new($allowed[1]))
foreach ($s in $allowed) {
    $sid=[Security.Principal.SecurityIdentifier]::new($s)
    $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
}
$stage=Join-Path $root ('runtime-stage-'+[guid]::NewGuid().ToString('N'))
[IO.Directory]::CreateDirectory($stage,$acl)|Out-Null
try {
    foreach ($file in $files) { [IO.File]::Copy((Join-Path $source $file),(Join-Path $stage $file),$false) }
    [IO.Directory]::Move($stage,$dest)
} finally {
    if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
}
Write-Output 'Runtime DEMO preparado, pendiente de asignar cuenta de servicio.'
