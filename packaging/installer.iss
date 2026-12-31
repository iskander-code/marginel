; Запускается из build.ps1
#if !Defined(AppVersion) || !Defined(AppDir)
  #error Run packaging\build.ps1
#endif

[Setup]
AppId={{6F0E3E0B-6C55-4E0C-9B0B-0C5C1C7F2A41}
AppName=Marginel
AppVersion={#AppVersion}
AppPublisher=Marginel
AppPublisherURL=https://github.com/iskander-code/marginel
; Ставится только для текущего пользователя, права администратора не нужны.
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\Marginel
DisableProgramGroupPage=yes
DisableDirPage=yes
AppMutex=MarginelRunning
SetupMutex=MarginelSetup
MinVersion=10.0.17763
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\LICENSE
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\Marginel.exe
OutputDir=..\dist
OutputBaseFilename=Marginel-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
ru.Autostart=Запускать вместе с Windows
en.Autostart=Start with Windows
ru.DeleteData=Удалить также настройки, ключи и историю сессий?
en.DeleteData=Also delete the settings, API keys and session history?

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"
Name: "autostart"; Description: "{cm:Autostart}"; Flags: unchecked

[InstallDelete]
; Файлы прошлой версии не должны смешиваться с новыми.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#AppDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{userprograms}\Marginel"; Filename: "{app}\Marginel.exe"
Name: "{userdesktop}\Marginel"; Filename: "{app}\Marginel.exe"; Tasks: desktopicon
Name: "{userstartup}\Marginel"; Filename: "{app}\Marginel.exe"; Tasks: autostart

[Run]
Filename: "{app}\Marginel.exe"; Parameters: "--installed"; Description: "{cm:LaunchProgram,Marginel}"; Flags: nowait postinstall skipifsilent
; Обновление из самой программы: открыть её снова.
Filename: "{app}\Marginel.exe"; Parameters: "--installed"; Flags: nowait; Check: Relaunch

[Code]
function Relaunch: Boolean;
begin
  Result := ExpandConstant('{param:RELAUNCH|0}') = '1';
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
begin
  if (Step = usPostUninstall) and DirExists(ExpandConstant('{localappdata}\Marginel')) then
    if SuppressibleMsgBox(CustomMessage('DeleteData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES then
      DelTree(ExpandConstant('{localappdata}\Marginel'), True, True, True);
end;
