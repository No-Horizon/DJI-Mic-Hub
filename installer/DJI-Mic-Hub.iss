#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#ifndef AppSourceDir
  #define AppSourceDir "..\Release\windows\DJI Mic Hub"
#endif
#ifndef OutputDir
  #define OutputDir "..\Release\windows"
#endif

#define AppName "DJI Mic Hub"
#define AppPublisher "No horizon"

[Setup]
AppId={{A5EAB7B7-6CB6-4D8A-8A8D-4F40F5A2E3A1}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://github.com/No-Horizon/DJI-Mic-Hub
AppSupportURL=https://github.com/No-Horizon/DJI-Mic-Hub/issues
AppUpdatesURL=https://github.com/No-Horizon/DJI-Mic-Hub/releases
AppCopyright=Copyright (C) 2026 Vladimir Sergeyevich Litovchenko
DefaultDirName={localappdata}\Programs\DJI Mic Hub
DefaultGroupName=DJI Mic Hub
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
MinVersion=10.0.19045
OutputDir={#OutputDir}
OutputBaseFilename=DJI-Mic-Hub-v1.0.0-Setup
SetupIconFile=..\assets\dji_mic_hub.ico
UninstallDisplayIcon={app}\DJI Mic Hub.exe
WizardStyle=modern
Compression=lzma2/ultra64
SolidCompression=yes
WizardResizable=yes
ShowLanguageDialog=yes
CloseApplications=yes
RestartApplications=no
Uninstallable=yes
VersionInfoVersion=1.0.0.0
VersionInfoCompany={#AppPublisher}
VersionInfoDescription=DJI Mic Hub Windows Installer
VersionInfoProductName=DJI Mic Hub
VersionInfoProductVersion={#AppVersion}
VersionInfoCopyright=Copyright (C) 2026 Vladimir Sergeyevich Litovchenko

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "..\LICENSE"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"; LicenseFile: "..\LICENSE_RU.txt"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#AppSourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\DJI Mic Hub"; Filename: "{app}\DJI Mic Hub.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\DJI Mic Hub"; Filename: "{app}\DJI Mic Hub.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\DJI Mic Hub.exe"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,DJI Mic Hub}"; Flags: nowait postinstall skipifsilent
