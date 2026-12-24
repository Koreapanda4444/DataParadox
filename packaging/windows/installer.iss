#ifndef AppVersion
  #define AppVersion "0.9.0"
#endif
[Setup]
AppId={{E9926431-9063-43D5-9654-A58ECC579C46}
AppName=DataParadox Desktop
AppVersion={#AppVersion}
AppPublisher=DataParadox
AppPublisherURL=https://github.com/Koreapanda4444/DataParadox
DefaultDirName={localappdata}\Programs\DataParadox
DefaultGroupName=DataParadox
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\..\dist\installer
OutputBaseFilename=DataParadox-Desktop-{#AppVersion}-windows-x64-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\DataParadox.exe
CloseApplications=yes
RestartApplications=no
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "..\..\dist\DataParadox\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\DataParadox Desktop"; Filename: "{app}\DataParadox.exe"
Name: "{autodesktop}\DataParadox Desktop"; Filename: "{app}\DataParadox.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\DataParadox.exe"; Description: "Launch DataParadox Desktop"; Flags: nowait postinstall skipifsilent
