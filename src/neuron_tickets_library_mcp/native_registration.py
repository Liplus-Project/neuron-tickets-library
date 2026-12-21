"""Shared MCP client registration: a Japanese window for people, a command line for AI agents.

Native files receive only the stdio launch entry. Every write keeps the other
servers and settings, stores the previous file under ~/.ntl/backups/clients and
replaces the pre-rename ngr-shared entry (#361) with ntl-shared.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import uuid
from dataclasses import dataclass
from pathlib import Path

from neuron_tickets_library.user_config import (FIELDS, LEGACY_ENVIRONMENT_PREFIX, atomic_json, ensure_config,
                                                 ntl_home, read_config, require_home_available)
from neuron_tickets_library.home_migration import migrate_legacy_home
from .http_server import LEGACY_TOKEN_ENV
from .windows_registration import (EXE_ENV, LEGACY_SERVER_NAME, SERVER_NAME, TOKEN_ENV, _config_path,
                                   _ensure_executable_env, _ensure_token)

CLIENT_LABELS = {
    "codex": "Codex",
    "claude-user": "Claude Code（ユーザー全体）",
    "claude-desktop": "Claude Desktop",
    "claude-project": "Claude Code（プロジェクト）",
}
PROJECT_PROMPT = ("Claude Code で共有 NTL を使うには、MCP を登録するプロジェクトのフォルダを選んでください。"
                  "登録は後からでもできます。")


@dataclass
class Outcome:
    client: str
    target: Path | None
    ok: bool
    detail: str = ""


def desktop_candidates(*, home: Path | None = None, environ: dict | None = None) -> list[Path]:
    root = Path.home() if home is None else home
    environment = os.environ if environ is None else environ
    roaming = Path(environment.get("APPDATA", root / "AppData/Roaming"))
    local = Path(environment.get("LOCALAPPDATA", root / "AppData/Local"))
    normal = roaming / "Claude/claude_desktop_config.json"
    paths = [normal] if normal.is_file() else []
    packages = local / "Packages"
    paths.extend(sorted(path for path in packages.glob("Claude_*/LocalCache/Roaming/Claude/claude_desktop_config.json") if path.is_file()))
    return list(dict.fromkeys(paths))


def _read(path: Path, *, toml: bool = False) -> tuple[dict, bytes | None]:
    if not path.exists():
        return {}, None
    if not path.is_file():
        raise ValueError(f"{path} is not a file")
    original = path.read_bytes()
    try:
        document = (tomllib.loads(original.decode("utf-8-sig")) if toml
                    else json.loads(original.decode("utf-8-sig")))
    except (UnicodeError, ValueError) as error:
        kind = "TOML" if toml else "JSON"
        raise ValueError(f"{path} is not valid UTF-8 {kind}; fix or move it, then retry") from error
    key = "mcp_servers" if toml else "mcpServers"
    if not isinstance(document, dict) or not isinstance(document.get(key, {}), dict):
        raise ValueError(f"{path} has an MCP server list this setup cannot read")
    return document, original


def _snapshot(path: Path, original: bytes | None) -> Path | None:
    if (path.read_bytes() if path.exists() else None) != original:
        raise RuntimeError("Client configuration changed during setup; retry after closing the client")
    if original is None:
        return None
    directory = ntl_home() / "backups/clients"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    backup = directory / f"{path.name}.{uuid.uuid4().hex}.bak"
    with backup.open("xb") as stream:
        stream.write(original)
    return backup


def _state(path: Path, *, toml: bool = False) -> str:
    """registered / legacy / none / unreadable, without exposing any entry content."""
    try:
        document, _ = _read(path, toml=toml)
    except (OSError, ValueError):
        return "unreadable"
    servers = document.get("mcp_servers" if toml else "mcpServers", {})
    if LEGACY_SERVER_NAME in servers:
        return "legacy"
    return "registered" if SERVER_NAME in servers else "none"


def register_json(client: str, path: Path) -> str:
    """Replace ntl-shared (and a legacy ngr-shared) in a Claude JSON configuration."""
    document, original = _read(path)
    servers = document.setdefault("mcpServers", {})
    legacy = servers.pop(LEGACY_SERVER_NAME, None) is not None
    servers[SERVER_NAME] = {"command": sys.executable, "args": ["--shared"]}
    _snapshot(path, original)
    atomic_json(path, document)
    return f"旧 {LEGACY_SERVER_NAME} を置き換え" if legacy else ""


def register_claude_project(project: Path) -> str:
    """Write the portable ${NTL_MCP_EXE} entry into a Claude Code project's .mcp.json."""
    if not project.is_dir():
        raise ValueError(f"Project folder {project} does not exist")
    path = project / ".mcp.json"
    document, original = _read(path)
    servers = document.setdefault("mcpServers", {})
    legacy = servers.pop(LEGACY_SERVER_NAME, None) is not None
    # The same shape `claude mcp add --scope project` writes; the variable keeps
    # a shared .mcp.json usable on every machine with its own NTL install.
    servers[SERVER_NAME] = {"type": "stdio", "command": f"${{{EXE_ENV}}}", "args": ["--shared"], "env": {}}
    _ensure_executable_env()
    _snapshot(path, original)
    atomic_json(path, document)
    return f"旧 {LEGACY_SERVER_NAME} を置き換え" if legacy else ""


def _codex_env_names() -> list[str]:
    # Codex filters the stdio child's environment. Forward names only; no token
    # or other environment value is serialized into TOML.
    names = [TOKEN_ENV, "USERPROFILE", "HOME", "APPDATA", "LOCALAPPDATA"]
    names.extend("NTL_" + field.upper() for field in FIELDS)
    # Legacy names are still read as a fallback during the transition (#361).
    names.append(LEGACY_TOKEN_ENV)
    names.extend(LEGACY_ENVIRONMENT_PREFIX + field.upper() for field in FIELDS)
    return names


_HEADER = re.compile(r"^\s*\[\[?(?P<key>[^\[\]]*)\]\]?\s*(?:#.*)?$")


def _header_path(line: str) -> list[str] | None:
    match = _HEADER.match(line.rstrip("\r\n"))
    if match is None:
        return None
    parts: list[str] = []
    current, quote = "", None
    text = match.group("key")
    index = 0
    while index < len(text):
        char = text[index]
        if quote:
            if char == "\\" and quote == '"' and index + 1 < len(text):
                current += text[index:index + 2]
                index += 2
                continue
            if char == quote:
                quote = None
            current += char
        elif char in "\"'":
            quote = char
            current += char
        elif char == ".":
            parts.append(current)
            current = ""
        else:
            current += char
        index += 1
    parts.append(current)
    keys = []
    for part in (part.strip() for part in parts):
        if len(part) >= 2 and part[0] == part[-1] and part[0] in "\"'":
            try:
                part = json.loads(part) if part[0] == '"' else part[1:-1]
            except ValueError:
                part = part[1:-1]
        keys.append(part)
    return keys


def _codex_text(text: str, executable: str, names: list[str]) -> str:
    """Drop ntl-shared / ngr-shared tables and append the shared launch table."""
    newline = "\r\n" if "\r\n" in text else "\n"
    kept, skipping = [], False
    for line in text.splitlines(keepends=True):
        path = _header_path(line)
        if path is not None:
            skipping = len(path) >= 2 and path[0] == "mcp_servers" and path[1] in (SERVER_NAME, LEGACY_SERVER_NAME)
        if not skipping:
            kept.append(line)
    body = "".join(kept).rstrip()
    entry = newline.join([f"[mcp_servers.{SERVER_NAME}]",
                          f"command = {json.dumps(executable)}",
                          'args = ["--shared"]',
                          f"env_vars = {json.dumps(names)}", ""])
    return (body + newline + newline if body else "") + entry


def register_codex() -> str:
    """Write ntl-shared into Codex config.toml directly; the Codex CLI is not needed."""
    path = _config_path("codex")
    document, original = _read(path, toml=True)
    servers = document.get("mcp_servers", {})
    legacy = LEGACY_SERVER_NAME in servers
    names = _codex_env_names()
    text = original.decode("utf-8-sig") if original is not None else ""
    updated_text = _codex_text(text, sys.executable, names)
    try:
        updated = tomllib.loads(updated_text)
    except ValueError as error:
        raise ValueError(f"{path} defines {SERVER_NAME} or {LEGACY_SERVER_NAME} in a form this setup cannot edit; "
                         "edit that entry by hand") from error
    entry = updated.get("mcp_servers", {}).get(SERVER_NAME, {})
    before = {name: value for name, value in servers.items() if name not in (SERVER_NAME, LEGACY_SERVER_NAME)}
    after = {name: value for name, value in updated.get("mcp_servers", {}).items() if name != SERVER_NAME}
    if (entry != {"command": sys.executable, "args": ["--shared"], "env_vars": names}
            or before != after
            or {key: value for key, value in document.items() if key != "mcp_servers"}
            != {key: value for key, value in updated.items() if key != "mcp_servers"}):
        raise ValueError(f"{path} could not be updated without changing other settings; edit {SERVER_NAME} by hand")
    path.parent.mkdir(parents=True, exist_ok=True)
    _snapshot(path, original)
    fd, temporary = tempfile.mkstemp(prefix=".ntl-codex-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(updated_text)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return f"旧 {LEGACY_SERVER_NAME} を置き換え" if legacy else ""


def _prepare() -> None:
    """Move a pre-rename ~/.ngr home and check ~/.ntl before any setting is written."""
    migrate_legacy_home()
    require_home_available()
    read_config()


def register_selected(*, codex: bool = False, claude_user: bool = False, claude_desktop: bool = False,
                      projects: list[Path] | tuple[Path, ...] = ()) -> list[Outcome]:
    """Register each selected client independently; one failure does not stop the others."""
    ensure_config()
    _ensure_token()
    jobs = []
    if codex:
        jobs.append(("codex", _config_path("codex"), register_codex))
    if claude_user:
        path = _config_path("claude")
        jobs.append(("claude-user", path, lambda path=path: register_json("claude-user", path)))
    if claude_desktop:
        candidates = desktop_candidates()
        if not candidates:
            jobs.append(("claude-desktop", None, None))
        for path in candidates:
            jobs.append(("claude-desktop", path, lambda path=path: register_json("claude-desktop", path)))
    for project in projects:
        project = Path(project).expanduser().resolve()
        jobs.append(("claude-project", project / ".mcp.json",
                     lambda project=project: register_claude_project(project)))
    outcomes = []
    for client, target, job in jobs:
        if job is None:
            outcomes.append(Outcome(client, target, False, "Claude Desktop configuration was not found"))
            continue
        try:
            outcomes.append(Outcome(client, target, True, job()))
        except (OSError, ValueError, RuntimeError) as error:
            outcomes.append(Outcome(client, target, False, str(error)))
    return outcomes


def _notify_environment() -> bool:
    """Tell running programs about new user variables; False when Windows did not confirm."""
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    notify = user32.SendMessageTimeoutW
    notify.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                       wintypes.LPCWSTR, wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t))
    notify.restype = wintypes.LPARAM
    result = ctypes.c_size_t()
    return bool(notify(0xFFFF, 0x001A, 0, "Environment", 0x0002, 5000, ctypes.byref(result)))


def _require_installed() -> None:
    if os.name != "nt" or not getattr(sys, "frozen", False):
        raise SystemExit("Client registration is available in the installed Windows package (NTL.exe)")


# ---------------------------------------------------------------------------
# Command line (AI agents and scripts)


def cli_main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="NTL.exe --configure-clients",
        description="Register the shared NTL MCP entry without prompts. Run without options to open the "
                    "registration window instead. Existing ntl-shared and pre-rename ngr-shared entries are "
                    "backed up to ~/.ntl/backups/clients and replaced; other servers are kept.")
    parser.add_argument("--codex", action="store_true", help="Codex config.toml (CLI and Desktop on this host)")
    parser.add_argument("--claude-user", action="store_true", help="Claude Code user scope (~/.claude.json)")
    parser.add_argument("--claude-desktop", action="store_true", help="every Claude Desktop configuration found")
    parser.add_argument("--claude-project", action="append", default=[], metavar="DIR",
                        help="Claude Code project folder (.mcp.json); repeat for several projects")
    parser.add_argument("--status", action="store_true", help="show current registrations and exit")
    args = parser.parse_args(argv)
    _require_installed()
    if args.status:
        print(f"codex: {_state(_config_path('codex'), toml=True)} ({_config_path('codex')})")
        print(f"claude-user: {_state(_config_path('claude'))} ({_config_path('claude')})")
        for path in desktop_candidates():
            print(f"claude-desktop: {_state(path)} ({path})")
        for project in args.claude_project:
            path = Path(project).expanduser().resolve() / ".mcp.json"
            print(f"claude-project: {_state(path)} ({path})")
        return 0
    if not (args.codex or args.claude_user or args.claude_desktop or args.claude_project):
        parser.error("choose at least one of --codex, --claude-user, --claude-desktop, --claude-project")
    try:
        _prepare()
        outcomes = register_selected(codex=args.codex, claude_user=args.claude_user,
                                     claude_desktop=args.claude_desktop,
                                     projects=[Path(project) for project in args.claude_project])
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Client registration stopped before any client was changed: {error}", file=sys.stderr)
        return 1
    for outcome in outcomes:
        where = f" ({outcome.target})" if outcome.target else ""
        if outcome.ok:
            note = " - replaced the pre-rename ngr-shared entry" if outcome.detail else ""
            print(f"{outcome.client}: registered {SERVER_NAME}{where}{note}")
        else:
            print(f"{outcome.client}: failed{where}: {outcome.detail}", file=sys.stderr)
    if not _notify_environment():
        print("Windows did not confirm the environment change; sign out and back in if a client cannot read it.")
    print("Restart each registered client to load the entry.")
    return 0 if all(outcome.ok for outcome in outcomes) else 1


# ---------------------------------------------------------------------------
# Window (people: installer finish page and tray menu)

_WINDOW_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[System.Windows.Forms.Application]::EnableVisualStyles()
$state = $env:_NTL_REGISTRATION_STATE | ConvertFrom-Json
$width = 560
$form = New-Object System.Windows.Forms.Form
$form.Text = $state.title
$form.StartPosition = 'CenterScreen'
$form.FormBorderStyle = 'FixedDialog'
$form.MaximizeBox = $false
$form.MinimizeBox = $false
$form.AutoScaleMode = 'Dpi'
$form.AutoSize = $true
$form.AutoSizeMode = 'GrowAndShrink'
$form.Font = New-Object System.Drawing.Font('Yu Gothic UI', 9)
$form.TopMost = $true
if ($state.icon -and (Test-Path -LiteralPath $state.icon)) { $form.Icon = New-Object System.Drawing.Icon($state.icon) }
$panel = New-Object System.Windows.Forms.FlowLayoutPanel
$panel.FlowDirection = 'TopDown'
$panel.WrapContents = $false
$panel.AutoSize = $true
$panel.AutoSizeMode = 'GrowAndShrink'
$panel.Padding = New-Object System.Windows.Forms.Padding(16)
$form.Controls.Add($panel)
function Add-Text($text, $left, $gray) {
  $label = New-Object System.Windows.Forms.Label
  $label.Text = ($text -replace "`r?`n", "`r`n")
  $label.AutoSize = $true
  $label.MaximumSize = New-Object System.Drawing.Size(($width - $left), 0)
  $label.Margin = New-Object System.Windows.Forms.Padding($left, 0, 0, 8)
  if ($gray) { $label.ForeColor = [System.Drawing.SystemColors]::GrayText }
  $panel.Controls.Add($label)
}
Add-Text $state.intro 0 $false
$boxes = @{}
foreach ($item in $state.clients) {
  $box = New-Object System.Windows.Forms.CheckBox
  $box.Text = $item.label
  $box.AutoSize = $true
  $box.Checked = [bool]$item.checked
  $box.Enabled = [bool]$item.enabled
  $box.Margin = New-Object System.Windows.Forms.Padding(0, 6, 0, 2)
  $panel.Controls.Add($box)
  Add-Text $item.detail 20 $true
  $boxes[$item.key] = $box
}
$project = New-Object System.Windows.Forms.CheckBox
$project.Text = $state.project_label
$project.AutoSize = $true
$project.Margin = New-Object System.Windows.Forms.Padding(0, 6, 0, 2)
$panel.Controls.Add($project)
Add-Text $state.project_prompt 20 $true
$row = New-Object System.Windows.Forms.FlowLayoutPanel
$row.AutoSize = $true
$row.WrapContents = $false
$row.Margin = New-Object System.Windows.Forms.Padding(20, 0, 0, 8)
$folder = New-Object System.Windows.Forms.TextBox
$folder.Width = $width - 130
$folder.Add_TextChanged({ if ($folder.Text.Trim()) { $project.Checked = $true } })
$browse = New-Object System.Windows.Forms.Button
$browse.Text = $state.browse
$browse.AutoSize = $true
$browse.Add_Click({
  $dialog = New-Object System.Windows.Forms.FolderBrowserDialog
  $dialog.Description = $state.project_prompt
  if ($folder.Text -and (Test-Path -LiteralPath $folder.Text)) { $dialog.SelectedPath = $folder.Text }
  if ($dialog.ShowDialog($form) -eq 'OK') { $folder.Text = $dialog.SelectedPath }
})
$row.Controls.Add($folder)
$row.Controls.Add($browse)
$panel.Controls.Add($row)
Add-Text $state.note 0 $false
$buttons = New-Object System.Windows.Forms.FlowLayoutPanel
$buttons.AutoSize = $true
$buttons.Anchor = 'Right'
$ok = New-Object System.Windows.Forms.Button
$ok.Text = $state.ok
$ok.AutoSize = $true
$cancel = New-Object System.Windows.Forms.Button
$cancel.Text = $state.cancel
$cancel.AutoSize = $true
$cancel.DialogResult = 'Cancel'
$buttons.Controls.Add($ok)
$buttons.Controls.Add($cancel)
$panel.Controls.Add($buttons)
$form.AcceptButton = $ok
$form.CancelButton = $cancel
$script:result = $null
$ok.Add_Click({
  $selected = @($boxes.Keys | Where-Object { $boxes[$_].Checked })
  $path = $folder.Text.Trim()
  if ($project.Checked) {
    if (-not $path -or -not (Test-Path -LiteralPath $path -PathType Container)) {
      [System.Windows.Forms.MessageBox]::Show($form, $state.missing_folder, $state.title) | Out-Null
      return
    }
  } else { $path = '' }
  if ($selected.Count -eq 0 -and -not $path) {
    [System.Windows.Forms.MessageBox]::Show($form, $state.nothing_selected, $state.title) | Out-Null
    return
  }
  $script:result = @{ selected = $selected; project = $path }
  # This window holds the foreground; hand it to the parent, which shows the result box after this window closes.
  try {
    Add-Type -Namespace NtlRegistration -Name Foreground -MemberDefinition '[DllImport("user32.dll")] public static extern bool AllowSetForegroundWindow(int processId);'
    [NtlRegistration.Foreground]::AllowSetForegroundWindow([int]$env:_NTL_REGISTRATION_PARENT) | Out-Null
  } catch { }
  $form.DialogResult = 'OK'
  $form.Close()
})
$form.Add_Shown({ $form.Activate(); $form.TopMost = $false })
if ($form.ShowDialog() -eq 'OK' -and $script:result) {
  [Console]::Out.Write(($script:result | ConvertTo-Json -Compress))
}
"""

_STATE_TEXT = {
    "registered": "登録済み（もう一度登録すると、今の登録を置き換えます）",
    "legacy": f"旧名 {LEGACY_SERVER_NAME} で登録されています。{SERVER_NAME} に置き換えます",
    "none": "まだ登録されていません",
    "unreadable": "設定ファイルを読めません。登録すると理由を表示します",
}


def _window_state() -> dict:
    codex_path = _config_path("codex")
    codex_available = codex_path.parent.is_dir() or shutil.which("codex") is not None
    codex_state = _state(codex_path, toml=True)
    user_path = _config_path("claude")
    user_available = user_path.is_file() or shutil.which("claude") is not None
    user_state = _state(user_path)
    desktop = desktop_candidates()
    desktop_states = [_state(path) for path in desktop]
    desktop_state = ("legacy" if "legacy" in desktop_states else "unreadable" if "unreadable" in desktop_states
                     else "none" if "none" in desktop_states else "registered")
    clients = [
        {"key": "codex", "label": "Codex（CLI とデスクトップ版）", "enabled": codex_available,
         "checked": codex_state == "legacy",
         "detail": (f"{codex_path}\n{_STATE_TEXT[codex_state]}" if codex_available
                    else "Codex が見つかりません（~/.codex がありません）")},
        {"key": "claude-user", "label": "Claude Code（このユーザーの全プロジェクト）", "enabled": user_available,
         "checked": user_state == "legacy",
         "detail": (f"{user_path}\n{_STATE_TEXT[user_state]}" if user_available
                    else "Claude Code が見つかりません（~/.claude.json がありません）")},
        {"key": "claude-desktop", "label": "Claude Desktop", "enabled": bool(desktop),
         "checked": bool(desktop) and desktop_state == "legacy",
         "detail": ("\n".join([*map(str, desktop), _STATE_TEXT[desktop_state]]) if desktop
                    else "Claude Desktop の設定ファイルが見つかりません")},
    ]
    icon = Path(__file__).resolve().parent / "assets" / "ntl.ico"
    return {
        "title": "Neuron Tickets Library - MCP の登録",
        "intro": ("共有 NTL（Neuron Tickets Library）を使う AI を選んで「登録」を押してください。"
                  f"MCP サーバー名は {SERVER_NAME} です。"),
        "clients": clients,
        "project_label": "Claude Code（プロジェクトごと、フォルダの .mcp.json）",
        "project_prompt": PROJECT_PROMPT,
        "browse": "参照...",
        "note": ("今の設定ファイルは書き換える前に ~/.ntl/backups/clients に保存します。ほかの MCP サーバーの登録は"
                 "そのまま残します。登録はあとからトレイの「MCP の登録...」でもやり直せます。"),
        "ok": "登録",
        "cancel": "キャンセル",
        "missing_folder": "プロジェクトのフォルダが見つかりません。「参照...」で選んでください。",
        "nothing_selected": "登録する AI を選んでください。",
        "icon": str(icon),
    }


def _show_window(state: dict) -> dict | None:
    encoded = base64.b64encode(_WINDOW_SCRIPT.encode("utf-16-le")).decode("ascii")
    environment = dict(os.environ, _NTL_REGISTRATION_STATE=json.dumps(state), _NTL_REGISTRATION_PARENT=str(os.getpid()))
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-STA", "-EncodedCommand", encoded],
                            env=environment, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            text=True, encoding="utf-8", errors="replace", check=False,
                            stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode != 0:
        raise OSError("The registration window could not be opened (Windows PowerShell failed)")
    output = result.stdout.strip()
    if not output:
        return None
    choice = json.loads(output)
    selected = choice.get("selected") or []
    if isinstance(selected, str):
        selected = [selected]
    return {"selected": list(selected), "project": choice.get("project") or ""}


def _message(text: str, *, error: bool = False) -> None:
    import ctypes

    flags = (0x10 if error else 0x40) | 0x10000 | 0x40000  # icon | MB_SETFOREGROUND | MB_TOPMOST
    ctypes.windll.user32.MessageBoxW(None, text, "Neuron Tickets Library - MCP の登録", flags)


def _hide_own_console() -> None:
    """Hide a console window created only for this process (installer finish page)."""
    import ctypes

    kernel32 = ctypes.windll.kernel32
    window = kernel32.GetConsoleWindow()
    if not window:
        return
    processes = (ctypes.c_uint * 2)()
    if kernel32.GetConsoleProcessList(processes, 2) == 1:
        ctypes.windll.user32.ShowWindow(window, 0)


def _summary(outcomes: list[Outcome], notified: bool) -> tuple[str, bool]:
    done = [outcome for outcome in outcomes if outcome.ok]
    failed = [outcome for outcome in outcomes if not outcome.ok]
    lines = []
    if done:
        lines.append("登録しました。")
        for outcome in done:
            note = f"（{outcome.detail}）" if outcome.detail else ""
            lines.append(f"・{CLIENT_LABELS[outcome.client]}: {outcome.target}{note}")
        lines.append("")
    if failed:
        lines.append("登録できませんでした。この設定ファイルは変更していません。")
        for outcome in failed:
            where = f" {outcome.target}" if outcome.target else ""
            lines.append(f"・{CLIENT_LABELS[outcome.client]}{where}")
            lines.append(f"  理由: {outcome.detail}")
        lines.append("")
    if done:
        lines.append("書き換える前の設定は ~/.ntl/backups/clients に保存しました。")
        lines.append("登録を読み込むには、登録した AI のアプリを一度終了して開き直してください。")
    if not notified:
        lines.append("Windows が環境変数の変更を確認できませんでした。開き直しても NTL につながらないときは、"
                     "一度サインアウトしてください。")
    return "\n".join(lines).strip(), bool(failed)


def window_main() -> None:
    if os.name != "nt":
        raise SystemExit("The registration window requires Windows")
    _hide_own_console()
    if not getattr(sys, "frozen", False):
        _message("MCP の登録画面は、インストールした Windows 版の NTL（NTL.exe）で使えます。", error=True)
        return
    try:
        _prepare()
        choice = _show_window(_window_state())
    except (OSError, ValueError, RuntimeError) as error:
        _message(f"登録の準備で止まりました。設定ファイルは変更していません。\n\n理由: {error}", error=True)
        return
    if choice is None:
        return
    selected = set(choice["selected"])
    try:
        outcomes = register_selected(codex="codex" in selected, claude_user="claude-user" in selected,
                                     claude_desktop="claude-desktop" in selected,
                                     projects=[Path(choice["project"])] if choice["project"] else [])
    except (OSError, ValueError, RuntimeError) as error:
        _message(f"登録の準備で止まりました。設定ファイルは変更していません。\n\n理由: {error}", error=True)
        return
    text, failed = _summary(outcomes, _notify_environment())
    _message(text, error=failed)


def main(argv: list[str] | None = None) -> None:
    arguments = sys.argv[1:] if argv is None else argv
    if arguments:
        raise SystemExit(cli_main(arguments))
    window_main()


if __name__ == "__main__":
    main()
