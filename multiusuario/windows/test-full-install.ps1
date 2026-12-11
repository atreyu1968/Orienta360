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
$report=[ordered]@{ installation=$false; auto_start=$false; loopback_only=$false; authenticated=$false; service_restart=$false; retained_credentials=$false; duplicate_refused=$false }
$phase='install'
function Check-Services {
    foreach ($name in @($pg,$api)) {
        $svc=Get-CimInstance Win32_Service -Filter "Name='$name'"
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
    $report | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $env:RUNNER_TEMP 'orienta-install-result.json') -Encoding UTF8
}
