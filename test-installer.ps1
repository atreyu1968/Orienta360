# Exclusivamente para ejecutores CI desechables. No ejecutar en equipos de producción.
param([Parameter(Mandatory=$true)][string]$Setup)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') { throw 'Solo runner GitHub alojado y desechable' }
$root = Join-Path $env:LOCALAPPDATA 'Orienta360'
$app = Join-Path $env:LOCALAPPDATA 'Programs\Orienta360'
$db = Join-Path $root 'demo\orienta-demo.db'
$cred = Join-Path $root 'demo\inicio-demo.dpapi'
$report = Join-Path $PSScriptRoot 'auditoria-instalador.json'
if ((Test-Path $root) -or (Test-Path $app)) { throw 'El perfil no está limpio; no se tocarán datos existentes' }
$results = [ordered]@{ok=$false; primera=$false; reinstalacion=$false; desinstalacion=$false; recuperacion=$false}
function Run-Checked([string]$Exe,[string[]]$ArgsList) {
    $p = Start-Process -FilePath $Exe -ArgumentList $ArgsList -PassThru
    if (-not $p.WaitForExit(180000)) { $p.Kill(); throw 'Tiempo de espera agotado' }
    $p.Refresh()
    if ($p.ExitCode -ne 0) { throw "Código de salida: $($p.ExitCode)" }
}
function Hash([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash }
function Check-Preserved {
    if ((Hash $db) -ne $dbHash -or (Hash $cred) -ne $credHash) { throw 'Almacén o credenciales modificados' }
}
try {
    $flags = @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-','/TASKS=desktopicon')
    Run-Checked $Setup $flags
    foreach ($path in @($db,$cred,(Join-Path $app 'Orienta360.exe'))) {
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw 'Falta un componente instalado' }
    }
    foreach ($dir in @('originales','exportaciones-demo','copias','configuracion')) {
        if (-not (Test-Path (Join-Path $root $dir) -PathType Container)) { throw 'Falta directorio' }
    }
    $desktop = [Environment]::GetFolderPath('DesktopDirectory')
    if (-not (Test-Path (Join-Path $desktop 'Orienta360.lnk'))) { throw 'Falta acceso directo' }
    $dbHash = Hash $db
    $credHash = Hash $cred
    $results.primera = $true
    Run-Checked $Setup $flags
    Check-Preserved
    $results.reinstalacion = $true
    $uninstaller = @(Get-ChildItem -LiteralPath $app -Filter 'unins*.exe')
    if ($uninstaller.Count -ne 1) { throw 'Desinstalador no inequívoco' }
    Run-Checked $uninstaller[0].FullName @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART')
    Check-Preserved
    $results.desinstalacion = $true
    Run-Checked $Setup $flags
    Check-Preserved
    $results.recuperacion = $true
    $results.ok = $true
} finally {
    $results | ConvertTo-Json | Set-Content -Encoding utf8 $report
}
