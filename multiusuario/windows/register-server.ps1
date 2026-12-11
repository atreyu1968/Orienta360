# Registrar el ejecutable previamente compilado y desplegado en directorio privado.
# DEMO: sin acceso LAN. No sustituir servicios ni binarios existentes.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
if (-not ([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Se requiere administrador' }
$root=Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'Orienta360-Server-DEMO'
$service='Orienta360-Server-DEMO'
$dependency='Orienta360-PostgreSQL-DEMO'
$program=Join-Path $root 'Server'
$runtime=Join-Path $root 'Runtime'
$exe=Join-Path $program 'Orienta360Server.exe'
if (Get-Service -Name $service -ErrorAction SilentlyContinue) { throw 'Servicio existente: no modificar' }
if ((Get-Service -Name $dependency).Status -ne 'Running') { throw 'PostgreSQL no iniciado' }
if (Get-NetTCPConnection -LocalPort 8443 -State Listen -ErrorAction SilentlyContinue) { throw 'Puerto HTTPS ocupado' }
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Falta ejecutable de servicio compilado' }
$allowed=@('S-1-5-18','S-1-5-32-544')
foreach ($dir in @($program,$runtime)) {
    if (-not (Test-Path -LiteralPath $dir -PathType Container)) { throw 'Directorio incompleto' }
    foreach ($item in @((Get-Item -LiteralPath $dir)) + @(Get-ChildItem -LiteralPath $dir -Force -Recurse)) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Ruta redirigida' }
        $acl=Get-Acl -LiteralPath $item.FullName
        foreach ($rule in $acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
            if ($rule.IdentityReference.Value -notin $allowed -or $rule.AccessControlType -ne 'Allow') { throw 'Permisos previos inesperados' }
        }
        if ($acl.Owner -eq '') { throw 'Propietario no disponible' }
    }
}
foreach ($file in @('service.dpapi','server.pem','server.key','ca.pem')) {
    if (-not (Test-Path -LiteralPath (Join-Path $runtime $file) -PathType Leaf)) { throw 'Runtime incompleto' }
}
# Windows PowerShell 5.1 necesita conservar las comillas del ImagePath para espacios.
$imagePath='\"'+$exe+'\"'
& sc.exe create $service binPath= $imagePath start= demand depend= $dependency obj= "NT SERVICE\$service" DisplayName= 'Orienta360 Server DEMO'
if ($LASTEXITCODE -ne 0) { throw 'Registro del servicio fallido' }
$sid=([Security.Principal.NTAccount]::new("NT SERVICE\$service")).Translate([Security.Principal.SecurityIdentifier])
function Grant-Read([string]$Path,[bool]$Inherit) {
    $acl=Get-Acl -LiteralPath $Path
    $flags=if ($Inherit) {'ContainerInherit,ObjectInherit'} else {'None'}
    $rule=[Security.AccessControl.FileSystemAccessRule]::new($sid,'ReadAndExecute',$flags,'None','Allow')
    $acl.AddAccessRule($rule)
    Set-Acl -LiteralPath $Path -AclObject $acl
}
Grant-Read $root $false
Grant-Read $program $true
Grant-Read $runtime $true
Start-Service -Name $service
(Get-Service -Name $service).WaitForStatus('Running',[TimeSpan]::FromSeconds(40))
$listeners=@(Get-NetTCPConnection -LocalPort 8443 -State Listen)
if ($listeners.Count -ne 1 -or $listeners[0].LocalAddress -ne '127.0.0.1') {
    Stop-Service -Name $service
    throw 'Escucha HTTPS inesperada'
}
$registered=Get-CimInstance Win32_Service -Filter "Name='$service'"
if ($listeners[0].OwningProcess -ne $registered.ProcessId) { Stop-Service -Name $service; throw 'Puerto no pertenece al servicio' }
Set-Service -Name $service -StartupType Automatic
Write-Output 'Servicio central DEMO iniciado exclusivamente en loopback.'
