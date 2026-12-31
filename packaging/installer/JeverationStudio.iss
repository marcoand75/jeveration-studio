; Inno Setup 6 installer script for Jeveration Studio
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

#define AppName "Jeveration Studio"
#define AppPublisher "Marco Andreacchio (marcoand75)"
#define AppURL "https://marcoand75.github.io/jeveration-studio/"
#define AppExeName "JeverationStudio.exe"

[Setup]
AppId={{8D6E4A7F-1D85-4C93-9B3C-6F3A5E91D204}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL=https://github.com/marcoand75/jeveration-studio/issues
AppUpdatesURL=https://github.com/marcoand75/jeveration-studio/releases
DefaultDirName={localappdata}\Programs\Jeveration Studio
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\..\dist
OutputBaseFilename=Jeveration-Studio-{#AppVersion}-win64-setup
SetupIconFile=..\..\ui\web\icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#AppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; Desktop executable bundle (excluding user models/weights/venv)
Source: "..\..\dist\JeverationStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Source scripts & launchers so external .venv delegation & setup wizard work seamlessly
Source: "..\..\api.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\app_ui.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\setup_ui.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\setup.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\start.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\JeverationStudio.vbs"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\generate.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\dense_predict.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\image_to_image.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\VERSION"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\LICENSE.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\THIRD_PARTY_LICENSES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\NOTICE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\README.it.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\studio.toml"; DestDir: "{app}"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "..\..\ui\*"; DestDir: "{app}\ui"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "__pycache__,*.pyc"
Source: "..\..\jeveration\*"; DestDir: "{app}\jeveration"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "__pycache__,*.pyc"
Source: "..\..\gguf_src\*"; DestDir: "{app}\gguf_src"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "__pycache__,*.pyc,*.exe,*.dll,ggml"
Source: "..\..\tools\tray.ps1"; DestDir: "{app}\tools"; Flags: ignoreversion
Source: "..\..\docs\*"; DestDir: "{app}\docs"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "site"

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\{#AppName} (Setup Wizard)"; Filename: "{app}\{#AppExeName}"; Parameters: "--setup"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
