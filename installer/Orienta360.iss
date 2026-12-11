; Instalador de demostración. Nunca incluir bases de datos.
#define MyAppVersion "0.37.2"
[Setup]
AppId={{B06C1E55-B72B-4A9A-82D1-393D4C0B9DF1}
AppName=Orienta360 DEMO
AppVersion={#MyAppVersion}
AppPublisher=Orienta360
DefaultDirName={localappdata}\Programs\Orienta360
DefaultGroupName=Orienta360
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableWelcomePage=yes
DisableReadyPage=yes
DisableFinishedPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\release
OutputBaseFilename=Orienta360-0.37.2-DEMO-x64-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\Orienta360.exe
CloseApplications=yes
RestartApplications=no
LicenseFile=Aviso-DEMO.txt

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"; Flags: checkedonce

[Files]
Source: "..\dist\Orienta360\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\Orienta360"; Filename: "{app}\Orienta360.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\Orienta360"; Filename: "{app}\Orienta360.exe"; WorkingDir: "{app}"; Tasks: desktopicon

; No hay secciones InstallDelete/UninstallDelete para datos.
; Los almacenes por defecto residen fuera de {app}, en LOCALAPPDATA\Orienta360.

[Dirs]
Name: "{localappdata}\Orienta360\demo"; Flags: uninsneveruninstall
Name: "{localappdata}\Orienta360\originales"; Flags: uninsneveruninstall
Name: "{localappdata}\Orienta360\exportaciones-demo"; Flags: uninsneveruninstall
Name: "{localappdata}\Orienta360\copias"; Flags: uninsneveruninstall
Name: "{localappdata}\Orienta360\configuracion"; Flags: uninsneveruninstall

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var ResultCode: Integer;
begin
  if CurStep = ssPostInstall then begin
    if not Exec(ExpandConstant('{app}\Orienta360.exe'), '--provision', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
      RaiseException('No se pudo iniciar la preparación local de Orienta360.');
    if ResultCode <> 0 then
      RaiseException('No se pudo preparar el almacén DEMO. No se han restablecido credenciales existentes.');
  end;
end;
