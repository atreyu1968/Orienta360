# Preparación de directorios privados del servidor Orienta360 DEMO.
# No instala PostgreSQL ni habilita acceso de red.
# Ejecutar únicamente como administrador en Windows.
# No utilizar con expedientes reales.
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Se requieren privilegios administrativos de Windows.'
}
$root = Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'Orienta360-Server-DEMO'
$system = [Security.Principal.SecurityIdentifier]::new('S-1-5-18')
$admins = [Security.Principal.SecurityIdentifier]::new('S-1-5-32-544')
function Set-PrivateDirectory([string]$Path) {
    $acl = [Security.AccessControl.DirectorySecurity]::new()
    $acl.SetAccessRuleProtection($true,$false)
    $acl.SetOwner($admins)
    foreach ($sid in @($system,$admins)) {
        $rule = [Security.AccessControl.FileSystemAccessRule]::new(
            $sid, 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')
        $acl.AddAccessRule($rule)
    }
    # Crear con ACL desde el principio, sin ventana de exposición por herencia.
    if ([IO.Directory]::Exists($Path)) {
        throw 'El directorio ya existe; no se modifican permisos de instalaciones previas.'
    }
    [IO.Directory]::CreateDirectory($Path,$acl) | Out-Null
    $check = Get-Acl -LiteralPath $Path
    if (-not $check.AreAccessRulesProtected) { throw 'ACL no protegida' }
    $rules = @($check.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
    if ($rules.Count -ne 2) { throw 'ACL inesperada' }
    foreach ($r in $rules) {
        if ($r.IdentityReference.Value -notin @($system.Value,$admins.Value) -or
            $r.AccessControlType -ne 'Allow') { throw 'Permiso no previsto' }
    }
}
if (Test-Path -LiteralPath $root) { throw 'Existe una instalación o preparación anterior; conservar sin cambios.' }
# Windows PowerShell 5.1 utiliza .NET Framework con CreateDirectory(path, ACL).
if ($PSVersionTable.PSEdition -ne 'Desktop') {
    throw 'Ejecutar con Windows PowerShell 5.1 (powershell.exe).'
}
Set-PrivateDirectory $root
foreach ($name in @('Database','Certificates','Configuration','Backups','Logs','Updates','Enrollment')) {
    Set-PrivateDirectory (Join-Path $root $name)
}
Write-Output 'Directorios privados DEMO preparados. No se han creado credenciales ni iniciado servicios.'
