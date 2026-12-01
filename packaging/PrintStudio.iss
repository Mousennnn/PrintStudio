; Build the Windows onedir package first using scripts\build_release.py.
#define AppVersion "1.0.0-rc.1"
[Setup]
AppId={{8BF88DC4-7983-4A11-AFB4-4D1CF69E50A3}
AppName=Print Studio
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\PrintStudio
DefaultGroupName=Print Studio
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=PrintStudio-{#AppVersion}-Setup
Compression=lzma2
SolidCompression=yes
SetupIconFile=printstudio.ico
ChangesAssociations=yes

[Files]
Source: "..\dist\PrintStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\docs\第三方依赖.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Print Studio"; Filename: "{app}\PrintStudio.exe"

[Registry]
Root: HKCU; Subkey: "Software\Classes\.printstudio\OpenWithProgids"; ValueType: string; ValueName: "PrintStudio.Project"; ValueData: ""; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\PrintStudio.Project"; ValueType: string; ValueData: "Print Studio Project"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\PrintStudio.Project\DefaultIcon"; ValueType: string; ValueData: "{app}\PrintStudio.exe,0"
Root: HKCU; Subkey: "Software\Classes\PrintStudio.Project\shell\open\command"; ValueType: string; ValueData: """{app}\PrintStudio.exe"" gui ""%1"""
