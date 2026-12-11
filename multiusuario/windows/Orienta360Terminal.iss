; Instalador por usuario del asistente de incorporación DEMO.
[Setup]
AppId={{A3EB30D5-791A-4E36-B421-0DD29DFBC8A4}
AppName=Orienta360 Terminal DEMO
AppVersion=0.40.0
AppPublisher=Orienta360
DefaultDirName={localappdata}\Programs\Orienta360-Terminal-DEMO
DefaultGroupName=Orienta360 Terminal DEMO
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
OutputBaseFilename=Orienta360-0.40-Terminal-DEMO-x64-Setup
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\Orienta360Terminal.exe
[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
[Files]
Source: "..\dist\Orienta360Terminal\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{userprograms}\Orienta360 Terminal DEMO"; Filename: "{app}\Orienta360Terminal.exe"
Name: "{userdesktop}\Orienta360 Terminal DEMO"; Filename: "{app}\Orienta360Terminal.exe"
; No borrar la identidad del perfil al desinstalar.
[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var ResultCode: Integer;
begin
  if CurStep = ssPostInstall then begin
    if not Exec(ExpandConstant('{app}\Orienta360Terminal.exe'), '--prepare',
        ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, ResultCode) then
      RaiseException('No se pudo preparar la identidad del terminal.');
    if ResultCode <> 0 then
      RaiseException('Identidad incompleta. Conservar configuración para diagnóstico.');
  end;
end;
