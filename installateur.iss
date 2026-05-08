[Setup]
AppName=Boutique Management
AppVersion=1.0
DefaultDirName={localappdata}\Boutique Management
DefaultGroupName=Boutique Management
OutputDir=.
OutputBaseFilename=Installateur_BoutiqueManagement
Compression=lzma
SolidCompression=yes
DisableProgramGroupPage=yes
SetupIconFile=icon.ico

[Files]
Source: "dist\BoutiqueManagement\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs
Source: "icon.ico"; DestDir: "{app}"

[Icons]
Name: "{commondesktop}\Boutique Management"; Filename: "{app}\BoutiqueManagement.exe"; IconFilename: "{app}\icon.ico"
Name: "{group}\Boutique Management"; Filename: "{app}\BoutiqueManagement.exe"; IconFilename: "{app}\icon.ico"

[Run]
Filename: "{app}\BoutiqueManagement.exe"; Description: "Lancer Boutique Management"; Flags: nowait postinstall skipifsilent