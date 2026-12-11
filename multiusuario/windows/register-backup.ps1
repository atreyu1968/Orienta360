# Programar copia lógica DEMO verificada. Ejecutar como administrador.
[CmdletBinding()]
param([ValidateRange(0,23)][int]$Hour=21)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
if (-not ([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Se requiere administrador' }
$root=Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'Orienta360-Server-DEMO'
$project=Split-Path -Parent $PSScriptRoot
$source=Join-Path $project 'dist\Orienta360Setup'
$dest=Join-Path $root 'BackupTools'
$task='Orienta360-Backup-DEMO'
if (Get-ScheduledTask -TaskName $task -TaskPath '\' -ErrorAction SilentlyContinue) { throw 'Tarea previa: no modificar' }
if (Test-Path -LiteralPath $dest) { throw 'Herramientas previas: no modificar' }
if (-not (Test-Path -LiteralPath (Join-Path $source 'Orienta360Setup.exe') -PathType Leaf)) { throw 'Herramienta no encontrada' }
$acl=[Security.AccessControl.DirectorySecurity]::new()
$acl.SetAccessRuleProtection($true,$false)
$acl.SetOwner([Security.Principal.SecurityIdentifier]::new('S-1-5-32-544'))
foreach ($s in @('S-1-5-18','S-1-5-32-544')) {
    $sid=[Security.Principal.SecurityIdentifier]::new($s)
    $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
}
[IO.Directory]::CreateDirectory($dest,$acl)|Out-Null
Get-ChildItem -LiteralPath $source -Force | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination $dest -Recurse
}
$exe=Join-Path $dest 'Orienta360Setup.exe'
$action=New-ScheduledTaskAction -Execute $exe -Argument 'backup' -WorkingDirectory $dest
$trigger=New-ScheduledTaskTrigger -Daily -At ([datetime]::Today.AddHours($Hour))
$principal=New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
$settings=New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 20)
Register-ScheduledTask -TaskName $task -TaskPath '\' -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Copia local cifrada de Orienta360 DEMO con restauración de prueba' | Out-Null
Write-Output 'Copia diaria programada; no se eliminan copias existentes.'
