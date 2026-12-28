; Compilado por packaging/build.py. Instala só para o usuário atual, sem exigir administrador.
[Setup]
AppId={{6F0B7C52-5D0E-4B7B-9C39-2B7E0F5A41D6}
AppName=app-map
AppVersion={#Version}
AppPublisher=app-map contributors
DefaultDirName={autopf}\app-map
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\LICENSE
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\app-map.exe

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\app-map\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{autoprograms}\app-map"; Filename: "{app}\app-map.exe"
Name: "{autodesktop}\app-map"; Filename: "{app}\app-map.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\app-map.exe"; Description: "{cm:LaunchProgram,app-map}"; Flags: nowait postinstall skipifsilent
