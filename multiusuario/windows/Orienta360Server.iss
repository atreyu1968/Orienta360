; Servidor local experimental. No incluye aplicación de escritorio ni acceso LAN.
; Compilar mediante build-installer.ps1 con paquete PostgreSQL aprobado.
#ifndef PgSha256
  #error PgSha256 requerido
#endif
[Setup]
AppId={{1D047B98-384C-4AD4-8F51-6D201B6B4E11}
AppName=Orienta360 Server DEMO
AppVersion=0.40.0
AppPublisher=Orienta360
DefaultDirName={autopf}\Orienta360-Server-DEMO
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableWelcomePage=yes
DisableReadyPage=yes
DisableFinishedPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\release
OutputBaseFilename=Orienta360-0.40-Server-DEMO-x64-Setup
Compression=lzma2
SolidCompression=yes
Uninstallable=no
CreateUninstallRegKey=no
CloseApplications=no
RestartApplications=no
[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
[Files]
Source: "..\dist\Orienta360Server\*"; DestDir: "{app}\dist\Orienta360Server"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\dist\Orienta360Setup\*"; DestDir: "{app}\dist\Orienta360Setup"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "prepare-directories.ps1"; DestDir: "{app}\windows"
Source: "deploy-postgresql.ps1"; DestDir: "{app}\windows"
Source: "init-postgresql.ps1"; DestDir: "{app}\windows"
Source: "prepare-runtime.ps1"; DestDir: "{app}\windows"
Source: "register-server.ps1"; DestDir: "{app}\windows"
Source: "register-backup.ps1"; DestDir: "{app}\windows"
Source: "enable-lan.ps1"; DestDir: "{app}\windows"
Source: "install-server-demo.ps1"; DestDir: "{app}\windows"
Source: "..\installer-input\postgresql.zip"; DestDir: "{app}\packages"
[Icons]
Name: "{commonprograms}\Orienta360 Server DEMO\Administración de terminales"; Filename: "{app}\dist\Orienta360Setup\Orienta360Setup.exe"; Parameters: "admin"; WorkingDir: "{app}\dist\Orienta360Setup"
[Code]
var ProvisionSucceeded: Boolean;

function GetCustomSetupExitCode: Integer;
begin
  if ProvisionSucceeded then Result := 0 else Result := 12;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if DirExists(ExpandConstant('{commonappdata}\Orienta360-Server-DEMO')) then
    Result := 'Existe una instancia o preparación previa. Se conserva sin modificar.';
  if DirExists(ExpandConstant('{app}')) then
    Result := 'Existe un directorio de instalación previo. Se conserva sin modificar.';
end;
procedure CurStepChanged(CurStep: TSetupStep);
var ResultCode: Integer;
    Args: String;
begin
  if CurStep = ssPostInstall then begin
    Args := '-NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "' +
      ExpandConstant('{app}\windows\install-server-demo.ps1') +
      '" -PostgresPackage "' + ExpandConstant('{app}\packages\postgresql.zip') +
      '" -PostgresSha256 {#PgSha256}';
    if not Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
        Args, ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, ResultCode) then
      RaiseException('No se pudo iniciar la preparación del servidor DEMO.');
    if ResultCode <> 0 then
      RaiseException('Preparación no completada. Conservar directorios y servicios para diagnóstico.');
    if not FileExists(ExpandConstant('{commonappdata}\Orienta360-Server-DEMO\install-complete.txt')) then
      RaiseException('Falta confirmación de instalación completa.');
    ProvisionSucceeded := True;
  end;
end;
