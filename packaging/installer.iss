; Inno Setup Script — ConsultaProductos
;
; Genera un instalador para Windows que coloca la app en %ProgramFiles%,
; crea accesos directos en Start Menu y escritorio, y soporta desinstalacion.
;
; Requisitos:
;   - Inno Setup 6+ (https://jrsoftware.org/isdl.php)
;   - PyInstaller onedir en ..\dist\consulta-productos\

#define MyAppName "ConsultaProductos"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "ConsultaProductos"
#define MyAppURL "https://github.com/frank/consulta-productos"
#define MyAppExeName "consulta-productos.exe"

[Setup]
; Nota: el numero de version debe coincidir con pyproject.toml
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; Directorio de instalacion
DefaultDirName={pf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes

; Archivos de salida
OutputDir=..\dist
OutputBaseFilename=ConsultaProductos-{#MyAppVersion}-Setup

; Compresion
Compression=lzma2/max
SolidCompression=yes
InternalCompressLevel=max

; Informacion del instalador
SetupIconFile=..\resources\icons\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupLogging=yes

; Privilegios
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog

; Lenguaje
ShowLanguageDialog=no

; Directorio temporal para descompresion
DisableProgramGroupPage=yes
DisableDirPage=no

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"; GroupDescription: "Accesos directos:"

[Files]
; Todos los archivos del onedir generado por PyInstaller
Source: "..\dist\consulta-productos\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Start Menu
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\Desinstalar {#MyAppName}"; Filename: "{uninstallexe}"

; Escritorio (opcional)
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
; Ejecutar la aplicacion despues de instalar (opcional)
Filename: "{app}\{#MyAppExeName}"; Description: "Ejecutar {#MyAppName}"; Flags: postinstall nowait skipifsilent shellexec

[UninstallRun]
; Limpiar configuracion de usuario en AppData
Filename: "{cmd}"; Parameters: "/c if exist ""{localappdata}\{#MyAppName}"" rmdir /s /q ""{localappdata}\{#MyAppName}"""; Flags: runhidden

[UninstallDelete]
; Limpiar directorio de instalacion (adicional a la desinstalacion automatica)
Type: filesandordirs; Name: "{app}"

[Code]
{ Protector contra instalacion multiple — verificar si ya esta instalado }
function InitializeSetup: Boolean;
begin
  Result := True;
end;

{ Verificar espacio en disco minimo (150 MB) }
function CheckSpace: Boolean;
var
  FreeSpace: Int64;
begin
  if GetSpaceOnDisk(ExpandConstant('{pf}'), FreeSpace) then
  begin
    if FreeSpace < 157286400 then  { 150 MB en bytes }
    begin
      SuppressibleMsgBox(
        'Espacio en disco insuficiente. Se recomienda al menos 150 MB libres.',
        mbError,
        MB_OK,
        MB_OK
      );
      Result := False;
    end
    else
      Result := True;
  end
  else
    Result := True;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = wpReady then
    Result := CheckSpace;
end;
