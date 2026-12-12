# Activación LAN inicial, solo instalación DEMO previamente validada.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9.]+$')][string]$Address,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9.]+/[0-9]{1,2}$')][string]$Subnet
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
if (-not ([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Se requiere administrador' }
$root=Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'Orienta360-Server-DEMO'
$project=Split-Path -Parent $PSScriptRoot
$helper=Join-Path $project 'dist\Orienta360Setup\Orienta360Setup.exe'
$runtime=Join-Path $root 'Runtime'
$stage=Join-Path $root 'Configuration\lan-stage'
$instance=Join-Path $root 'Configuration\instance'
$service='Orienta360-Server-DEMO'
$rule='Orienta360-HTTPS-LAN-DEMO'
$exe=Join-Path $root 'Server\Orienta360Server.exe'
$marker=Join-Path $root 'install-complete.txt'
if ((Get-Content -LiteralPath $marker -Raw) -ne 'ORIENTA360-DEMO-OK') { throw 'Instalación no validada' }
if ((Test-Path -LiteralPath $stage) -or (Test-Path -LiteralPath (Join-Path $runtime 'network.json'))) { throw 'Configuración previa: no modificar' }
if (Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue) { throw 'Regla previa: no modificar' }
if ((Get-Service -Name $service).Status -ne 'Running') { throw 'Servicio no iniciado' }
$adapter=@(Get-NetIPAddress -IPAddress $Address -AddressFamily IPv4 -ErrorAction Stop | Where-Object AddressState -eq Preferred)
if ($adapter.Count -ne 1) { throw 'Dirección IP no asignada de forma inequívoca' }
$profiles=@(Get-NetConnectionProfile -InterfaceIndex $adapter[0].InterfaceIndex)
if ($profiles.Count -ne 1 -or $profiles[0].NetworkCategory -notin @('DomainAuthenticated','Private')) { throw 'La red debe ser privada o de dominio' }
$profileName=if ($profiles[0].NetworkCategory -eq 'DomainAuthenticated') {'Domain'} else {'Private'}
$effective=Get-NetFirewallProfile -PolicyStore ActiveStore -Name $profileName
if (-not $effective.Enabled -or $effective.DefaultInboundAction -ne 'Block') { throw 'Cortafuegos institucional no restrictivo' }
# Conservar el certificado original en Configuration; verificar que coincide.
foreach ($file in @('server.pem','server.key')) {
    if ((Get-FileHash -LiteralPath (Join-Path $instance $file)).Hash -ne (Get-FileHash -LiteralPath (Join-Path $runtime $file)).Hash) { throw 'Certificado previo distinto: no modificar' }
}
& $helper prepare-lan $Address $Subnet
if ($LASTEXITCODE -ne 0) { throw 'No se pudo preparar la política y el certificado' }
# La etapa queda como evidencia y bloqueo de reintentos si hay un corte abrupto.
try {
    Stop-Service -Name $service
    (Get-Service -Name $service).WaitForStatus('Stopped',[TimeSpan]::FromSeconds(40))
    foreach ($file in @('server.pem','server.key','network.json')) {
        [IO.File]::Copy((Join-Path $stage $file),(Join-Path $runtime $file),$true)
    }
    New-NetFirewallRule -Name $rule -DisplayName 'Orienta360 HTTPS LAN DEMO' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8443 -LocalAddress $Address -RemoteAddress $Subnet -InterfaceAlias $adapter[0].InterfaceAlias -Profile Domain,Private -Program $exe -Enabled True -EdgeTraversalPolicy Block | Out-Null
    Start-Service -Name $service
    (Get-Service -Name $service).WaitForStatus('Running',[TimeSpan]::FromSeconds(40))
    $listeners=@(Get-NetTCPConnection -LocalPort 8443 -State Listen)
    $svc=Get-CimInstance Win32_Service -Filter "Name='$service'"
    if ($listeners.Count -ne 1 -or $listeners[0].LocalAddress -ne $Address -or $listeners[0].OwningProcess -ne $svc.ProcessId) { throw 'Escucha HTTPS inesperada' }
    $pg=@(Get-NetTCPConnection -LocalPort 55432 -State Listen)
    if ($pg.Count -ne 1 -or $pg[0].LocalAddress -ne '127.0.0.1') { throw 'PostgreSQL no aislado' }
    & $helper smoke
    if ($LASTEXITCODE -ne 0) { throw 'Prueba autenticada LAN fallida' }
    Remove-Item -LiteralPath $stage -Recurse -Force
    Write-Output 'LAN DEMO configurada. Verificar conexión desde otro terminal autorizado.'
} catch {
    # Ante fallo normal, cerrar el acceso LAN y recuperar configuración original.
    $failure=$_
    Stop-Service -Name $service -ErrorAction SilentlyContinue
    (Get-Service -Name $service).WaitForStatus('Stopped',[TimeSpan]::FromSeconds(40))
    Remove-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $runtime 'network.json') -Force -ErrorAction SilentlyContinue
    foreach ($file in @('server.pem','server.key')) {
        [IO.File]::Copy((Join-Path $instance $file),(Join-Path $runtime $file),$true)
    }
    Start-Service -Name $service
    (Get-Service -Name $service).WaitForStatus('Running',[TimeSpan]::FromSeconds(40))
    & $helper smoke
    if ($LASTEXITCODE -ne 0) { throw 'Reversión no verificada; conservar estado' }
    throw 'Activación LAN no completada. Modo local recuperado; conservar etapa para diagnóstico.'
}
