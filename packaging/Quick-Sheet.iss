[Setup]
AppId=com.greenfinch628.QuickSheet
AppName=Quick-Sheet
AppVersion={#AppVersion}
AppPublisher=Quick-Sheet
VersionInfoVersion={#AppVersion}.{#BuildRevision}
DefaultDirName={localappdata}\Programs\Quick-Sheet
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0.22000
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\Quick-Sheet.exe
SetupIconFile=..\assets\Quick-Sheet.ico
OutputDir=..\windows-build\release
OutputBaseFilename=Quick-Sheet-Setup-{#AppVersion}-r{#BuildRevision}
WizardStyle=modern
ChangesAssociations=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\windows-build\dist\Quick-Sheet\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

Source: "..\windows_shell.ps1"; DestDir: "{app}"; Flags: ignoreversion

[Registry]
Root: HKCU; Subkey: "Software\Classes\.qsheet\OpenWithProgids"; ValueType: string; ValueName: "QuickSheet.Workbook"; ValueData: ""; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\QuickSheet.Workbook"; ValueType: string; ValueData: "Quick-Sheet Spreadsheet"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\QuickSheet.Workbook"; ValueType: string; ValueName: "AppUserModelID"; ValueData: "QuickSheet.Desktop"
Root: HKCU; Subkey: "Software\Classes\QuickSheet.Workbook\DefaultIcon"; ValueType: string; ValueData: """{app}\Quick-Sheet.exe"",0"
Root: HKCU; Subkey: "Software\Classes\QuickSheet.Workbook\shell\open\command"; ValueType: string; ValueData: """{app}\Quick-Sheet.exe"" ""%1"""
Root: HKCU; Subkey: "Software\Classes\Applications\Quick-Sheet.exe"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\Quick-Sheet.exe\SupportedTypes"; ValueType: string; ValueName: ".qsheet"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\Applications\Quick-Sheet.exe\shell\open\command"; ValueType: string; ValueData: """{app}\Quick-Sheet.exe"" ""%1"""
Root: HKCU; Subkey: "Software\Quick-Sheet\Capabilities"; ValueType: string; ValueName: "ApplicationName"; ValueData: "Quick-Sheet"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Quick-Sheet\Capabilities"; ValueType: string; ValueName: "ApplicationDescription"; ValueData: "Quick-Sheet Spreadsheet"
Root: HKCU; Subkey: "Software\Quick-Sheet\Capabilities"; ValueType: string; ValueName: "ApplicationIcon"; ValueData: """{app}\Quick-Sheet.exe"",0"
Root: HKCU; Subkey: "Software\Quick-Sheet\Capabilities\FileAssociations"; ValueType: string; ValueName: ".qsheet"; ValueData: "QuickSheet.Workbook"
Root: HKCU; Subkey: "Software\RegisteredApplications"; ValueType: string; ValueName: "Quick-Sheet"; ValueData: "Software\Quick-Sheet\Capabilities"; Flags: uninsdeletevalue

[Icons]
Name: "{userprograms}\Quick-Sheet"; Filename: "{app}\Quick-Sheet.exe"; WorkingDir: "{app}"; AppUserModelID: "QuickSheet.Desktop"
Name: "{userdesktop}\Quick-Sheet"; Filename: "{app}\Quick-Sheet.exe"; WorkingDir: "{app}"; AppUserModelID: "QuickSheet.Desktop"; Tasks: desktopicon

[Run]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -STA -ExecutionPolicy Bypass -File ""{app}\windows_shell.ps1"""; Flags: runhidden waituntilterminated
Filename: "{app}\Quick-Sheet.exe"; Description: "Launch Quick-Sheet"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -STA -ExecutionPolicy Bypass -File ""{app}\windows_shell.ps1"" -Remove"; Flags: runhidden waituntilterminated

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Shell, Link: Variant;
  Shortcut, Launcher, Folder, Source, Destination: String;
begin
  Result := '';
  Destination := ExpandConstant('{userappdata}\Quick-Sheet\session.json');
  Shortcut := ExpandConstant('{userprograms}\Quick-Sheet.lnk');
  if FileExists(Destination) or not FileExists(Shortcut) then
    Exit;
  try
    Shell := CreateOleObject('WScript.Shell');
    Link := Shell.CreateShortcut(Shortcut);
    if CompareText(ExtractFileName(Link.TargetPath), 'wscript.exe') <> 0 then
      Exit;
    Launcher := RemoveQuotes(Link.Arguments);
    if CompareText(ExtractFileName(Launcher), 'Launch.vbs') <> 0 then
      Exit;
    Folder := ExtractFileDir(Launcher);
    Source := AddBackslash(Folder) + '.mini-session.json';
    if FileExists(Launcher) and FileExists(AddBackslash(Folder) + 'app_info.py') and
      FileExists(Source) then
    begin
      if not ForceDirectories(ExtractFileDir(Destination)) then
        RaiseException('Could not create the Quick-Sheet user data directory.');
      if not CopyFile(Source, Destination, True) and not FileExists(Destination) then
        RaiseException('Could not copy the existing Quick-Sheet session.');
    end;
  except
    Result := GetExceptionMessage;
  end;
end;
