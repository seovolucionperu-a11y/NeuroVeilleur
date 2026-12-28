#define AppName "NeuroVeilleur"
#define AppVersion "1.7.0"
#define AppPublisher "Umanchay"
#define AppExeName "NeuroVeilleur.exe"

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Setup]
AppId={{8F2E0C11-6B8D-4F4E-9D71-0A0300000001}}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\NeuroVeilleur
DefaultGroupName={#AppName}
OutputDir=..\dist
OutputBaseFilename=NeuroVeilleur_Setup_{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\{#AppExeName}

[Files]
Source: "..\dist\NeuroVeilleur\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Registry]
Root: HKCU; Subkey: "Software\Umanchay\NeuroVeilleur"; ValueType: string; ValueName: "Language"; ValueData: "{code:GetAppLanguage}"; Flags: uninsdeletevalue

[Icons]
Name: "{group}\NeuroVeilleur"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\NeuroVeilleur"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Créer un raccourci sur le bureau"; GroupDescription: "Raccourcis :"

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Lancer NeuroVeilleur"; Flags: nowait postinstall skipifsilent

[Code]
function GetAppLanguage(Param: String): String;
begin
  if ActiveLanguage = 'spanish' then
    Result := 'es'
  else if ActiveLanguage = 'english' then
    Result := 'en'
  else
    Result := 'fr';
end;
