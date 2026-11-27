; Inno Setup script: per-user installer (no admin rights needed).
; tools/build.ps1 passes /DAppVersion=x.y.z
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{3C78C422-59C1-4CB7-98C1-D45C8A66BDCF}
AppName=Sayılarla Boyama
AppVersion={#AppVersion}
AppVerName=Sayılarla Boyama {#AppVersion}
DefaultDirName={localappdata}\Programs\Sayilarla Boyama
DefaultGroupName=Sayılarla Boyama
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=SayilarlaBoyama-Setup-{#AppVersion}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\SayilarlaBoyama.exe
UninstallDisplayName=Sayılarla Boyama
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\LICENSE

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\SayilarlaBoyama\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Sayılarla Boyama"; Filename: "{app}\SayilarlaBoyama.exe"
Name: "{group}\{cm:UninstallProgram,Sayılarla Boyama}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Sayılarla Boyama"; Filename: "{app}\SayilarlaBoyama.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\SayilarlaBoyama.exe"; Description: "{cm:LaunchProgram,Sayılarla Boyama}"; Flags: nowait postinstall skipifsilent
