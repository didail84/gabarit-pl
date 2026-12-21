; Installateur Windows de Gabarit (Inno Setup 6) — Python embarqué : rien d'autre à installer.
; Fabriqué par GitHub Actions : iscc /DV=x.y.z /DSrc=<dossier préparé> /DOut=<sortie> gabarit.iss
[Setup]
AppId={{6F1C2E7A-4B3D-4D8E-9A52-0C7B8E5D1A84}
AppName=Gabarit
AppVersion={#V}
AppVerName=Gabarit {#V}
AppPublisher=Didier Beltran
AppPublisherURL=https://github.com/didail84/gabarit-pl
AppCopyright=© DIDIER BELTRAN — Toute reproduction et modification du logiciel est interdite.
DefaultDirName={localappdata}\Programs\Gabarit
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir={#Out}
OutputBaseFilename=Gabarit-Windows-Installation
SetupIconFile={#Src}\gabarit.ico
UninstallDisplayIcon={app}\gabarit.ico
UninstallDisplayName=Gabarit
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Languages]
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "bureau"; Description: "Créer un raccourci sur le Bureau"; GroupDescription: "Raccourcis :"

[Files]
Source: "{#Src}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[InstallDelete]
Type: filesandordirs; Name: "{app}\python"

[Icons]
Name: "{userprograms}\Gabarit"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\gabarit.py"""; WorkingDir: "{app}"; IconFilename: "{app}\gabarit.ico"; Comment: "Itinéraires poids lourds"
Name: "{userdesktop}\Gabarit"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\gabarit.py"""; WorkingDir: "{app}"; IconFilename: "{app}\gabarit.ico"; Comment: "Itinéraires poids lourds"; Tasks: bureau

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\gabarit.py"""; WorkingDir: "{app}"; Description: "Ouvrir Gabarit maintenant"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Messages]
fr.WelcomeLabel2=Gabarit {#V} va être installé sur cet ordinateur.%n%nVos trajets, véhicules et lieux déjà enregistrés sont conservés.
