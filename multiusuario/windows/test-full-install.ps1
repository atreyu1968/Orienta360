# Prueba destructiva SOLO en runner efímero GitHub-hosted sin datos previos.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'Solo ejecutar en CI efímera'
}
$root=Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'Orienta360-Server-DEMO'
$program=Join-Path $env:ProgramFiles 'Orienta360-Server-DEMO'
$pg='Orienta360-PostgreSQL-DEMO'
$api='Orienta360-Server-DEMO'
foreach ($name in @($pg,$api)) {
    if (Get-Service -Name $name -ErrorAction SilentlyContinue) { throw 'Servicio previo: no tocar' }
}
if ((Test-Path -LiteralPath $root) -or (Test-Path -LiteralPath $program)) { throw 'Instalación previa: no tocar' }
$project=Split-Path -Parent $PSScriptRoot
$exe=Join-Path $project 'release\Orienta360-0.40-Server-DEMO-x64-Setup.exe'
$report=[ordered]@{ installation=$false; auto_start=$false; loopback_only=$false; authenticated=$false; service_restart=$false; retained_credentials=$false; duplicate_refused=$false; initial_backup=$false; scheduled_backup=$false; lan_invalid_refused=$false }
$phase='install'
function Check-Services {
    foreach ($name in @($pg,$api)) {
        $svc=Get-CimInstance Win32_Service -Filter "Name='$name'"
        if ($null -eq $svc) { throw "Servicio no registrado: $name" }
        if ($svc.State -ne 'Running' -or $svc.StartMode -ne 'Auto' -or $svc.StartName -ne "NT SERVICE\$name") { throw 'Configuración de servicio inesperada' }
    }
    foreach ($port in @(55432,8443)) {
        $listeners=@(Get-NetTCPConnection -LocalPort $port -State Listen)
        if ($listeners.Count -ne 1 -or $listeners[0].LocalAddress -ne '127.0.0.1') { throw 'Escucha de red inesperada' }
    }
}
function Smoke {
    & (Join-Path $program 'dist\Orienta360Setup\Orienta360Setup.exe') smoke
    if ($LASTEXITCODE -ne 0) { throw 'Comprobación autenticada fallida' }
}
try {
    $proc=Start-Process -FilePath $exe -ArgumentList '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-' -Wait -PassThru
    if ($proc.ExitCode -ne 0) { throw "Instalador: código $($proc.ExitCode)" }
    $marker=Join-Path $root 'install-complete.txt'
    if (-not (Test-Path -LiteralPath $marker -PathType Leaf)) { throw 'Falta marcador de instalación autenticada' }
    if ((Get-Content -LiteralPath $marker -Raw) -ne 'ORIENTA360-DEMO-OK') { throw 'Marcador incorrecto' }
    $report.installation=$true
    $phase='services'
    Check-Services
    $report.auto_start=$true
    $report.loopback_only=$true
    $phase='authentication'
    Smoke
    $report.authenticated=$true
    $secret=Join-Path $root 'Configuration\instance\service.dpapi'
    $before=(Get-FileHash -LiteralPath $secret).Hash
    $phase='restart'
    Stop-Service -Name $api
    Stop-Service -Name $pg
    Start-Service -Name $api
    (Get-Service -Name $api).WaitForStatus('Running',[TimeSpan]::FromSeconds(60))
    Check-Services
    Smoke
    $report.service_restart=$true
    $phase='backup'
    $backupPath=Join-Path $root 'Backups'
    $initial=@(Get-ChildItem -LiteralPath $backupPath -Filter 'orienta-*.json' -File)
    if ($initial.Count -lt 1) { throw 'Falta copia inicial' }
    foreach ($item in $initial) {
        $manifest=Get-Content -LiteralPath $item.FullName -Raw | ConvertFrom-Json
        $dump=Join-Path $backupPath ($item.BaseName+'.dump.dpapi')
        if ($manifest.verification -ne 'dpapi-roundtrip-and-temporary-db-restore' -or
            (Get-FileHash -LiteralPath $dump -Algorithm SHA256).Hash -ne $manifest.sha256) { throw 'Copia no verificada' }
    }
    $report.initial_backup=$true
    $task=Get-ScheduledTask -TaskName 'Orienta360-Backup-DEMO' -TaskPath '\'
    if ($task.Principal.UserId -notin @('SYSTEM','NT AUTHORITY\SYSTEM','S-1-5-18')) { throw 'Identidad de tarea inesperada' }
    $beforeCount=$initial.Count
    Start-ScheduledTask -InputObject $task
    $deadline=(Get-Date).AddMinutes(5)
    do {
        Start-Sleep -Seconds 2
        $state=(Get-ScheduledTask -TaskName 'Orienta360-Backup-DEMO' -TaskPath '\').State
        $count=@(Get-ChildItem -LiteralPath $backupPath -Filter 'orienta-*.json' -File).Count
    } until (($state -ne 'Running' -and $count -gt $beforeCount) -or (Get-Date) -ge $deadline)
    $info=Get-ScheduledTaskInfo -TaskName 'Orienta360-Backup-DEMO' -TaskPath '\'
    if ($count -le $beforeCount -or $state -eq 'Running' -or $info.LastTaskResult -ne 0) { throw 'Tarea de copia no verificada' }
    $report.scheduled_backup=$true
    $phase='lan-preflight-negative'
    $lanScript=Join-Path $program 'windows\enable-lan.ps1'
    # Never change the network profile of a hosted runner.
    # An unassigned documentation address must be rejected before mutation.
    $rejected=$false
    try { & $lanScript -Address '192.0.2.10' -Subnet '192.0.2.0/24' }
    catch { $rejected=$true }
    if (-not $rejected) { throw 'LAN no autorizada aceptada' }
    if ((Test-Path -LiteralPath (Join-Path $root 'Runtime\network.json')) -or
        (Test-Path -LiteralPath (Join-Path $root 'Configuration\lan-stage')) -or
        (Get-NetFirewallRule -Name 'Orienta360-HTTPS-LAN-DEMO' -ErrorAction SilentlyContinue)) { throw 'La prueba negativa modificó la instalación' }
    Check-Services
    Smoke
    $report.lan_invalid_refused=$true
    $phase='duplicate'
    $proc=Start-Process -FilePath $exe -ArgumentList '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-' -Wait -PassThru
    if ($proc.ExitCode -eq 0) { throw 'Instalación duplicada no rechazada' }
    $report.duplicate_refused=$true
    if ((Get-FileHash -LiteralPath $secret).Hash -ne $before) { throw 'Credencial alterada' }
    $report.retained_credentials=$true
    Check-Services
    Smoke
    $phase='completed'
} finally {
    $report.phase=$phase
    $report.root_exists=Test-Path -LiteralPath $root
    $report.program_exists=Test-Path -LiteralPath $program
    $report.services=@(foreach ($n in @($pg,$api)) {
        $svc=Get-CimInstance Win32_Service -Filter "Name='$n'"
        if ($null -eq $svc) { @{name=$n;exists=$false} }
        else { @{name=$n;exists=$true;state=$svc.State;start=$svc.StartMode} }
    })
    $trace=Join-Path $program 'install-status.txt'
    if (Test-Path -LiteralPath $trace -PathType Leaf) {
        $report.trace=@(Get-Content -LiteralPath $trace | Where-Object { $_ -match '^(PHASE|FAILED)=' })
    }
    $report | ConvertTo-Json -Depth 5 | Write-Output
    $report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $env:RUNNER_TEMP 'orienta-install-result.json') -Encoding UTF8
}
