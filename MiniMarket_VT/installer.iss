; Script de Inno Setup para MiniMarket V&T.
; Genera MiniMarketVT_Setup.exe: un instalador normal de Windows
; (siguiente, siguiente, instalar) que no requiere tener Python.
;
; Requiere Inno Setup (gratis): https://jrsoftware.org/isdl.php
; Se compila normalmente con build_installer.bat, que ya llama a
; "iscc installer.iss" después de generar el .exe con PyInstaller.

[Setup]
AppName=MiniMarket V&T
AppVersion=1.2.0
AppPublisher=MiniMarket V&T
DefaultDirName={autopf}\MiniMarket VT
DefaultGroupName=MiniMarket V&T
UninstallDisplayIcon={app}\MiniMarketVT.exe
OutputDir=salida
OutputBaseFilename=MiniMarketVT_Setup
Compression=lzma2
SolidCompression=yes
SetupIconFile=minimarket.ico
ArchitecturesInstallIn64BitMode=x64
DisableProgramGroupPage=yes

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Files]
Source: "dist\MiniMarketVT.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\MiniMarket V&T"; Filename: "{app}\MiniMarketVT.exe"
Name: "{autodesktop}\MiniMarket V&T"; Filename: "{app}\MiniMarketVT.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el Escritorio"; GroupDescription: "Accesos directos:"

[Run]
Filename: "{app}\MiniMarketVT.exe"; Description: "Abrir MiniMarket V&T ahora"; Flags: nowait postinstall skipifsilent

; Nota sobre los datos: la app guarda la base de datos, las boletas y
; los respaldos en la carpeta de datos del usuario de Windows
; (%APPDATA%\MiniMarketVT), no dentro de "Archivos de programa". Así
; funciona sin permisos de administrador y los datos sobreviven a
; reinstalaciones o actualizaciones de esta app.
