; Inno Setup 6 script for a per-user Windows installer.
; Build after PyInstaller has created dist\M-Alloy-CAL.exe.
#define MyAppName "M-Alloy-CAL"
#define MyAppVersion "0.3.0"
#define MyAppPublisher "Sara Awan"
#define MyAppExeName "M-Alloy-CAL.exe"

[Setup]
AppId={{E7D8C6B4-6E5C-4D4C-9C5D-2A4E8D11B6F3}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\M-Alloy-CAL
DefaultGroupName={#MyAppName}
PrivilegesRequired=lowest
OutputDir=..\installer-output
OutputBaseFilename=M-Alloy-CAL-Setup-{#MyAppVersion}-x64
ArchitecturesInstallIn64BitMode=x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=..\build-assets\m-alloy-cal.ico
UninstallDisplayIcon={app}\{#MyAppExeName}

[Files]
Source: "..\dist\M-Alloy-CAL.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\M-Alloy-CAL"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall M-Alloy-CAL"; Filename: "{uninstallexe}"
Name: "{autodesktop}\M-Alloy-CAL"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch M-Alloy-CAL"; Flags: postinstall nowait skipifsilent
