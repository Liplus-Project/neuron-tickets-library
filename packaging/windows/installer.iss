; Saved as UTF-8 with BOM: Inno Setup reads the Japanese wizard strings as UTF-8 only with the BOM.
#ifndef AppVersion
  #error AppVersion must be supplied by the build
#endif
#ifndef Flavor
  #error Flavor must be supplied by the build
#endif
#ifndef BundleDir
  #error BundleDir must be supplied by the build
#endif
#ifndef OutputRoot
  #error OutputRoot must be supplied by the build
#endif

; Install directory of Neuron Graph RAG, the name before the rename (#361).
#define LegacyAppDir "{localappdata}\Programs\Neuron Graph RAG"

[Setup]
; Same AppId as Neuron Graph RAG, so this install upgrades it in place of a second entry.
AppId={{CC547682-8A6D-4762-A489-EF63CBCA6F40}
AppName=Neuron Tickets Library
AppVersion={#AppVersion}
AppVerName=Neuron Tickets Library {#AppVersion} ({#Flavor})
AppPublisher=Liplus Project
; The previous directory is reused only when NTL is installed there (#408). UsePreviousAppDir
; would also reuse the legacy directory registered under the same AppId.
DefaultDirName={code:InitialAppDir}
UsePreviousAppDir=no
DefaultGroupName=Neuron Tickets Library
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutputRoot}
OutputBaseFilename=NTL-{#AppVersion}-windows-x64-{#Flavor}-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\NTL.exe
CloseApplications=yes
RestartApplications=no
DisableProgramGroupPage=yes
LicenseFile={#BundleDir}\licenses\Setup-LICENSE.txt

[Languages]
; The official Japanese translation shipped with Inno Setup puts the standard wizard pages in Japanese (#373).
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal\neuron_tickets_library-*.dist-info"
; The legacy install (NGR.exe) is superseded by this one; CloseApplications offers
; to close an NGR.exe still running from it.
Type: filesandordirs; Name: "{#LegacyAppDir}"
Type: filesandordirs; Name: "{userprograms}\Neuron Graph RAG"
; v0.5.0 had a separate Start menu entry; registration now opens from the tray and the finish page (#373).
Type: files; Name: "{group}\Configure MCP clients.lnk"

[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\Licenses and notices"; Filename: "{app}\licenses\README.txt"
Name: "{group}\Uninstall Neuron Tickets Library"; Filename: "{uninstallexe}"

[Run]
; The same Japanese registration window the tray menu opens (#373); there is no separate Start menu entry.
Filename: "{app}\NTL.exe"; Parameters: "--configure-clients"; Description: "MCP の登録ウィンドウを開く（Codex / Claude）"; Flags: postinstall skipifsilent unchecked nowait; Check: not UpgradedFromLegacy
; Clients registered as ngr-shared still point at the removed NGR.exe: re-register by default.
Filename: "{app}\NTL.exe"; Parameters: "--configure-clients"; Description: "MCP の登録ウィンドウを開く（ngr-shared を ntl-shared に置き換え）"; Flags: postinstall skipifsilent nowait; Check: UpgradedFromLegacy

[Code]
var
  LegacyInstallFound: Boolean;
  StoppedSharedConnections: Boolean;
  StoppedRunningProcesses: Boolean;

function InitialAppDir(Param: String): String;
var
  Previous: String;
begin
  Result := ExpandConstant('{localappdata}\Programs\Neuron Tickets Library');
  if not RegQueryStringValue(HKCU,
    ExpandConstant('Software\Microsoft\Windows\CurrentVersion\Uninstall\{#SetupSetting("AppId")}_is1'),
    'InstallLocation', Previous) then
    Exit;
  Previous := RemoveBackslashUnlessRoot(Previous);
  // The legacy install has NGR.exe instead, and [InstallDelete] removes its default directory.
  if FileExists(AddBackslash(Previous) + 'NTL.exe') and
    (CompareText(Previous, ExpandConstant('{#LegacyAppDir}')) <> 0) then
    Result := Previous;
end;

function IsInstalledProcess(const Path: String): Boolean;
var
  Dir: String;
begin
  Dir := ExtractFileDir(Path);
  Result := (CompareText(Dir, RemoveBackslashUnlessRoot(ExpandConstant('{app}'))) = 0) or
    (CompareText(Dir, RemoveBackslashUnlessRoot(ExpandConstant('{#LegacyAppDir}'))) = 0);
end;

// Counts NTL.exe / NGR.exe processes started from the directories this setup replaces,
// and stops them when Stop is set. The MCP stdio children (--shared) that Claude Code and
// Codex start have no window, so the Restart Manager cannot close them (#373).
function ScanInstalledProcesses(Stop: Boolean; var Shared, Other: Integer): Boolean;
var
  Locator, Service, Items, Item: Variant;
  I, Pid, Code: Integer;
  Path, CommandLine: String;
begin
  Result := True;
  Shared := 0;
  Other := 0;
  try
    Locator := CreateOleObject('WbemScripting.SWbemLocator');
    Service := Locator.ConnectServer('.', 'root\CIMV2');
    Items := Service.ExecQuery('SELECT ProcessId, ExecutablePath, CommandLine FROM Win32_Process WHERE Name = ''NTL.exe'' OR Name = ''NGR.exe''');
    for I := 0 to Items.Count - 1 do
    begin
      Item := Items.ItemIndex(I);
      if VarIsNull(Item.ExecutablePath) then
        Continue;
      Path := Item.ExecutablePath;
      if not IsInstalledProcess(Path) then
        Continue;
      CommandLine := '';
      if not VarIsNull(Item.CommandLine) then
        CommandLine := Item.CommandLine;
      if Pos('--shared', Lowercase(CommandLine)) > 0 then
        Shared := Shared + 1
      else
        Other := Other + 1;
      if Stop then
      begin
        Pid := Item.ProcessId;
        Log(Format('Stopping PID %d: %s', [Pid, CommandLine]));
        Exec(ExpandConstant('{sys}\taskkill.exe'), Format('/F /PID %d', [Pid]), '', SW_HIDE,
          ewWaitUntilTerminated, Code);
      end;
    end;
  except
    Log('NTL process scan failed: ' + GetExceptionMessage);
    Result := False;
  end;
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo,
  MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
var
  Shared, Other: Integer;
begin
  Result := '';
  if MemoDirInfo <> '' then
    Result := Result + MemoDirInfo + NewLine + NewLine;
  if MemoGroupInfo <> '' then
    Result := Result + MemoGroupInfo + NewLine + NewLine;
  if MemoTasksInfo <> '' then
    Result := Result + MemoTasksInfo + NewLine + NewLine;
  if ScanInstalledProcesses(False, Shared, Other) then
  begin
    if Shared > 0 then
      Result := Result + '実行中の NTL:' + NewLine + Space +
        Format('AI クライアント（Claude Code / Codex など）が共有 NTL に %d 件つながっています。', [Shared]) + NewLine + Space +
        'ファイルを入れ替えるため、インストール時にこの接続と NTL を終了します。' + NewLine + Space +
        'インストールが終わったら、AI クライアントを再起動してください。' + NewLine
    else if Other > 0 then
      Result := Result + '実行中の NTL:' + NewLine + Space +
        'ファイルを入れ替えるため、インストール時に NTL（トレイと共有サーバー）を終了します。' + NewLine + Space +
        'AI クライアントが次に接続したときに、自動で起動し直します。' + NewLine;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Round, Shared, Other: Integer;
begin
  Result := '';
  // A stopped process can still be listed while it exits; scan again until none remains.
  for Round := 1 to 20 do
  begin
    if not ScanInstalledProcesses(True, Shared, Other) then
      Break;
    if Shared + Other = 0 then
      Break;
    if Shared > 0 then
      StoppedSharedConnections := True;
    StoppedRunningProcesses := True;
    Sleep(500);
  end;
  if StoppedSharedConnections then
    Log('Stopped NTL MCP connections of AI clients; they need a restart.');
end;

procedure CurPageChanged(CurPageID: Integer);
var
  Delta: Integer;
begin
  if (CurPageID = wpFinished) and StoppedSharedConnections then
  begin
    WizardForm.FinishedLabel.Caption := WizardForm.FinishedLabel.Caption + #13#10#13#10 +
      '入れ替えのため、AI クライアント（Claude Code / Codex など）と共有 NTL の接続を終了しました。' +
      'AI クライアントを再起動してください。';
    Delta := WizardForm.AdjustLabelHeight(WizardForm.FinishedLabel);
    WizardForm.RunList.Top := WizardForm.RunList.Top + Delta;
  end;
end;

function UpgradedFromLegacy(): Boolean;
begin
  Result := LegacyInstallFound;
end;

function InitializeSetup(): Boolean;
begin
  Result := True;
  LegacyInstallFound := FileExists(ExpandConstant('{#LegacyAppDir}\NGR.exe'));
  if WizardSilent and (CompareText(ExpandConstant('{param:ACCEPTVCRUNTIME|}'), 'yes') <> 0) then
  begin
    Log('Silent installation refused: /ACCEPTVCRUNTIME=yes is required.');
    SuppressibleMsgBox('無人インストールでは、Microsoft Visual C++ ランタイムの条項に同意するため /ACCEPTVCRUNTIME=yes が必要です。何も変更せずにセットアップを止めました。',
      mbCriticalError, MB_OK, IDOK);
    Result := False;
  end;
end;
