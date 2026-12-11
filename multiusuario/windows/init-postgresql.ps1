# Inicializar instancia PostgreSQL exclusiva de Orienta360 DEMO.
# Windows PowerShell 5.1, administrador. No ejecutar con datos reales.
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
if (-not ([Security.Principal.WindowsPrincipal]::new($identity)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Se requiere administrador' }
$root=Join-Path ([Environment]::GetFolderPath('CommonApplicationData')) 'Orienta360-Server-DEMO'
$bin=Join-Path $root 'PostgreSQL\bin'
$data=Join-Path $root 'Database'
$config=Join-Path $root 'Configuration'
$service='Orienta360-PostgreSQL-DEMO'
foreach ($dir in @($root,$data,$config,(Join-Path $root 'PostgreSQL'))) {
    if (-not (Test-Path -LiteralPath $dir -PathType Container)) { throw 'Faltan directorios preparados' }
    if ((Get-Item -LiteralPath $dir).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Ruta redirigida' }
    $acl=Get-Acl -LiteralPath $dir
    foreach ($r in $acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
        if ($r.IdentityReference.Value -notin @('S-1-5-18','S-1-5-32-544')) { throw 'ACL previa inesperada' }
    }
}
if (Get-Service -Name $service -ErrorAction SilentlyContinue) { throw 'Servicio existente: no modificar' }
if (@(Get-ChildItem -LiteralPath $data -Force).Count) { throw 'Directorio de datos no vacío: no modificar' }
if (Get-NetTCPConnection -LocalPort 55432 -State Listen -ErrorAction SilentlyContinue) { throw 'Puerto interno ocupado' }
$secretPath=Join-Path $config 'postgres-owner.dpapi'
if (Test-Path -LiteralPath $secretPath) { throw 'Credencial previa: conservar' }
# Contraseña aleatoria. DPAPI ámbito máquina; el acceso al blob depende de ACL.
Add-Type -AssemblyName System.Security
$random=[byte[]]::new(48)
$rng=[Security.Cryptography.RandomNumberGenerator]::Create()
try { $rng.GetBytes($random) } finally { $rng.Dispose() }
$password=[Convert]::ToBase64String($random)
[Array]::Clear($random,0,$random.Length)
$bytes=[Text.Encoding]::UTF8.GetBytes($password)
$protected=[Security.Cryptography.ProtectedData]::Protect($bytes,$null,[Security.Cryptography.DataProtectionScope]::LocalMachine)
[Array]::Clear($bytes,0,$bytes.Length)
$stream=[IO.File]::Open($secretPath,[IO.FileMode]::CreateNew)
try { $stream.Write($protected,0,$protected.Length); $stream.Flush($true) } finally { $stream.Dispose() }
# initdb relanza el proceso con token restringido. Autorizar solo el SID
# individual del instalador durante la preparación, nunca Users/Everyone.
$installerSid=$identity.User
$originalAcl=@{}
function Grant-Init([string]$Path,[string]$Rights,[bool]$Inherit) {
    $old=Get-Acl -LiteralPath $Path
    $originalAcl[$Path]=$old
    $acl=Get-Acl -LiteralPath $Path
    $flags=if ($Inherit) {'ContainerInherit,ObjectInherit'} else {'None'}
    $rule=[Security.AccessControl.FileSystemAccessRule]::new($installerSid,$Rights,$flags,'None','Allow')
    $acl.AddAccessRule($rule)
    Set-Acl -LiteralPath $Path -AclObject $acl
}
# initdb exige fichero de contraseña; temporal dentro de directorio privado.
$pwfile=Join-Path $config ('init-'+[guid]::NewGuid().ToString('N')+'.tmp')
try {
    [IO.File]::WriteAllText($pwfile,$password,[Text.UTF8Encoding]::new($false))
    Grant-Init $root 'ReadAndExecute' $false
    Grant-Init (Join-Path $root 'PostgreSQL') 'ReadAndExecute' $true
    Grant-Init $data 'FullControl' $true
    Grant-Init $config 'ReadAndExecute' $false
    $oldPwAcl=Get-Acl -LiteralPath $pwfile
    $pwAcl=Get-Acl -LiteralPath $pwfile
    $pwAcl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($installerSid,'Read','Allow'))
    Set-Acl -LiteralPath $pwfile -AclObject $pwAcl
    # Capturar solo categorias conocidas, sin publicar rutas ni contenido bruto.
    $initOutput=Join-Path $config 'initdb-output.private'
    $proc=Start-Process -FilePath (Join-Path $bin 'initdb.exe') -ArgumentList "-D `"$data`" -U orienta_owner --encoding=UTF8 --auth=scram-sha-256 --pwfile=`"$pwfile`" --no-instructions" -RedirectStandardOutput (Join-Path $config 'initdb-stdout.private') -RedirectStandardError $initOutput -Wait -PassThru
    if ($proc.ExitCode -ne 0) {
        $raw=Get-Content -LiteralPath $initOutput -Raw -ErrorAction SilentlyContinue
        $category='other'
        if ($raw -match 'permission denied|access is denied|access denied|error code 5') { $category='access' }
        elseif ($raw -match 'restricted token|restricted process') { $category='restricted-token' }
        elseif ($raw -match 'unrecognized option|invalid option') { $category='option' }
        elseif ($raw -match 'locale|encoding') { $category='locale' }
        [IO.File]::AppendAllText((Join-Path (Split-Path -Parent $PSScriptRoot) 'install-status.txt'),"FAILED=initdb;EXIT=$($proc.ExitCode);CATEGORY=$category`r`n")
        throw 'initdb failed; conservar estado para diagnóstico'
    }
} finally {
    $password=$null
    if (Test-Path -LiteralPath $pwfile) { Remove-Item -LiteralPath $pwfile -Force }
    foreach ($p in @($config,$data,(Join-Path $root 'PostgreSQL'),$root)) {
        if ($originalAcl.ContainsKey($p)) { Set-Acl -LiteralPath $p -AclObject $originalAcl[$p] }
    }
}
Add-Content -LiteralPath (Join-Path $data 'postgresql.conf') -Encoding ascii -Value @(
    "listen_addresses = '127.0.0.1'",
    'port = 55432',
    "password_encryption = 'scram-sha-256'",
    'max_connections = 40'
)
[IO.File]::WriteAllText((Join-Path $data 'pg_hba.conf'),"host all all 127.0.0.1/32 scram-sha-256`r`n",[Text.ASCIIEncoding]::new())
# Registrar con cuenta virtual propia; sin privilegios administrativos.
& (Join-Path $bin 'pg_ctl.exe') register -N $service -D $data -S demand -U "NT SERVICE\$service"
if ($LASTEXITCODE -ne 0) { throw 'No se pudo registrar el servicio; conservar datos' }
# La cuenta virtual requiere acceso de lectura/tránsito al árbol y escritura solo en Database.
$sid=([Security.Principal.NTAccount]::new("NT SERVICE\$service")).Translate([Security.Principal.SecurityIdentifier])
function Grant-Directory([string]$Path,[string]$Rights,[bool]$Inherit) {
    $acl=Get-Acl -LiteralPath $Path
    $flags=if ($Inherit) {'ContainerInherit,ObjectInherit'} else {'None'}
    $rule=[Security.AccessControl.FileSystemAccessRule]::new($sid,$Rights,$flags,'None','Allow')
    $acl.AddAccessRule($rule)
    Set-Acl -LiteralPath $Path -AclObject $acl
}
Grant-Directory $root 'ReadAndExecute' $false
Grant-Directory (Join-Path $root 'PostgreSQL') 'ReadAndExecute' $true
Grant-Directory $data 'Modify' $true
# Los archivos de initdb pueden tener ACL propias; se comprobará al arrancar.
Start-Service -Name $service
(Get-Service -Name $service).WaitForStatus('Running',[TimeSpan]::FromSeconds(30))
& (Join-Path $bin 'pg_isready.exe') -h 127.0.0.1 -p 55432 -U orienta_owner
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL no responde; conservar estado' }
Set-Service -Name $service -StartupType Automatic
Write-Output 'Instancia PostgreSQL DEMO iniciada. Pendiente crear la base de aplicación.'
