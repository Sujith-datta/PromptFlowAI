[Setup]
AppId=PromptFlowAI.Desktop
AppName=PromptFlow AI
AppVersion=0.1.5
DefaultDirName={localappdata}\Programs\PromptFlow AI
DefaultGroupName=PromptFlow AI
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=PromptFlowAI-0.1.5-win-x64-Setup
SetupIconFile=..\.build\mark.ico
UninstallDisplayIcon={app}\PromptFlowAI.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
[Files]
Source: "..\dist\PromptFlowAI\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
[Tasks]
Name: "desktop"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts"
[Icons]
Name: "{group}\PromptFlow AI"; Filename: "{app}\PromptFlowAI.exe"
Name: "{autodesktop}\PromptFlow AI"; Filename: "{app}\PromptFlowAI.exe"; Tasks: desktop
[Run]
Filename: "{app}\PromptFlowAI.exe"; Description: "Open PromptFlow AI"; Flags: postinstall nowait skipifsilent
[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "PromptFlowAI"; Flags: dontcreatekey uninsdeletevalue
