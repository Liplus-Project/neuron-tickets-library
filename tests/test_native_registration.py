from __future__ import annotations

import base64
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

MCP_AVAILABLE = importlib.util.find_spec("mcp") is not None


class FakeRegistry:
    """In-memory winreg that denies calls the key was not opened for, as Windows does."""

    HKEY_CURRENT_USER = object()
    KEY_QUERY_VALUE = 0x0001
    KEY_SET_VALUE = 0x0002
    KEY_READ = 0x20019
    REG_SZ = 1

    def __init__(self, values: dict[str, str]):
        self.values = values

    @contextlib.contextmanager
    def CreateKeyEx(self, root, name, reserved, access):
        yield access

    def QueryValueEx(self, access, name):
        if not access & self.KEY_QUERY_VALUE:
            raise PermissionError(13, "Access is denied")
        if name not in self.values:
            raise FileNotFoundError(name)
        return self.values[name], self.REG_SZ

    def SetValueEx(self, access, name, reserved, kind, value):
        if not access & self.KEY_SET_VALUE:
            raise PermissionError(13, "Access is denied")
        self.values[name] = value


@unittest.skipUnless(MCP_AVAILABLE, "optional MCP SDK is not installed")
class NativeRegistrationTest(unittest.TestCase):
    def setUp(self):
        from neuron_tickets_library_mcp import native_registration
        self.registration = native_registration
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        home = patch.object(native_registration, "ntl_home", return_value=self.root / ".ntl")
        home.start()
        self.addCleanup(home.stop)

    def backups(self) -> list[Path]:
        directory = self.root / ".ntl/backups/clients"
        return sorted(directory.iterdir()) if directory.is_dir() else []

    def test_desktop_candidates_find_regular_and_store_configurations(self):
        regular = self.root / "roaming/Claude/claude_desktop_config.json"
        store = self.root / "local/Packages/Claude_example/LocalCache/Roaming/Claude/claude_desktop_config.json"
        store.parent.mkdir(parents=True)
        store.write_text("{}")
        environment = {"APPDATA": str(self.root / "roaming"), "LOCALAPPDATA": str(self.root / "local")}
        self.assertEqual(self.registration.desktop_candidates(home=self.root, environ=environment), [store])
        regular.parent.mkdir(parents=True)
        regular.write_text("{}")
        self.assertEqual(self.registration.desktop_candidates(home=self.root, environ=environment), [regular, store])

    def test_json_entry_replaces_same_name_and_legacy_and_preserves_other_values(self):
        path = self.root / "desktop.json"
        document = {"preferences": {"locale": "ja"}, "mcpServers": {
            "other": {"env": {"PRIVATE": "kept"}}, "ntl-shared": {"command": "old"},
            "ngr-shared": {"command": "C:/old/NGR.exe"}}}
        path.write_text(json.dumps(document), encoding="utf-8")
        original = path.read_bytes()
        note = self.registration.register_json("claude-desktop", path)
        result = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(result["preferences"], document["preferences"])
        self.assertEqual(result["mcpServers"], {"other": {"env": {"PRIVATE": "kept"}},
                                                "ntl-shared": {"command": sys.executable, "args": ["--shared"]}})
        self.assertIn("ngr-shared", note)
        self.assertEqual([backup.read_bytes() for backup in self.backups()], [original])

    def test_codex_rewrites_only_its_tables_and_forwards_environment_names(self):
        path = self.root / "codex/config.toml"
        path.parent.mkdir()
        original = ('model = "kept"\n'
                    '[mcp_servers.other]\ncommand = "private command"\n'
                    '[mcp_servers.other.env]\nTOKEN = "private"\n'
                    '[mcp_servers."ntl-shared"]\ncommand = "old"\n'
                    '[mcp_servers.ngr-shared]\ncommand = "C:/old/NGR.exe"\n'
                    '[mcp_servers.ngr-shared.env]\nX = "1"\n'
                    '[profiles.fast]\nmodel = "kept too"\n')
        path.write_text(original, encoding="utf-8")
        with patch.object(self.registration, "_config_path", return_value=path):
            note = self.registration.register_codex()
        result = tomllib.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(result["model"], "kept")
        self.assertEqual(result["profiles"], {"fast": {"model": "kept too"}})
        self.assertEqual(result["mcp_servers"]["other"], {"command": "private command", "env": {"TOKEN": "private"}})
        self.assertNotIn("ngr-shared", result["mcp_servers"])
        entry = result["mcp_servers"]["ntl-shared"]
        self.assertEqual(entry["command"], sys.executable)
        self.assertEqual(entry["args"], ["--shared"])
        self.assertIn("NTL_MCP_HTTP_BEARER_TOKEN", entry["env_vars"])
        self.assertIn("NTL_DATABASE", entry["env_vars"])
        self.assertIn("ngr-shared", note)
        self.assertEqual([backup.read_text(encoding="utf-8") for backup in self.backups()], [original])

    def test_codex_creates_a_missing_configuration(self):
        path = self.root / "new-codex-home/config.toml"
        with patch.object(self.registration, "_config_path", return_value=path):
            self.assertEqual(self.registration.register_codex(), "")
        entry = tomllib.loads(path.read_text(encoding="utf-8"))["mcp_servers"]["ntl-shared"]
        self.assertEqual(entry["args"], ["--shared"])
        self.assertEqual(self.backups(), [])

    def test_codex_inline_entry_is_refused_without_writing(self):
        path = self.root / "config.toml"
        original = b'[mcp_servers]\nntl-shared = { command = "old" }\n'
        path.write_bytes(original)
        with patch.object(self.registration, "_config_path", return_value=path):
            with self.assertRaisesRegex(ValueError, "by hand"):
                self.registration.register_codex()
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.backups(), [])

    def test_codex_invalid_configuration_names_the_file_and_is_kept(self):
        path = self.root / "config.toml"
        path.write_bytes(b"model = \n")
        with patch.object(self.registration, "_config_path", return_value=path):
            with self.assertRaisesRegex(ValueError, "not valid UTF-8 TOML"):
                self.registration.register_codex()
        self.assertEqual(path.read_bytes(), b"model = \n")

    def test_claude_project_writes_portable_entry_and_replaces_legacy(self):
        project = self.root / "project"
        project.mkdir()
        config = project / ".mcp.json"
        original = '{"mcpServers":{"other":{"command":"private"},"ngr-shared":{"command":"${NGR_MCP_EXE}"}}}'
        config.write_text(original, encoding="utf-8")
        with patch.object(self.registration, "_ensure_executable_env") as executable_env:
            note = self.registration.register_claude_project(project)
        executable_env.assert_called_once_with()
        servers = json.loads(config.read_text(encoding="utf-8"))["mcpServers"]
        self.assertEqual(servers, {"other": {"command": "private"},
                                   "ntl-shared": {"type": "stdio", "command": "${NTL_MCP_EXE}",
                                                  "args": ["--shared"], "env": {}}})
        self.assertIn("ngr-shared", note)
        self.assertEqual([backup.read_text(encoding="utf-8") for backup in self.backups()], [original])

    def test_claude_project_reads_legacy_variable_with_read_access(self):
        project = self.root / "project"
        for legacy in (None, "C:/old/NGR.exe"):
            with self.subTest(legacy=legacy):
                shutil.rmtree(project, ignore_errors=True)
                project.mkdir()
                registry = FakeRegistry({} if legacy is None else {"NGR_MCP_EXE": legacy})
                with (patch.dict(sys.modules, {"winreg": registry}), patch.dict(os.environ)):
                    self.registration.register_claude_project(project)
                expected = {"NTL_MCP_EXE": sys.executable}
                if legacy is not None:
                    expected["NGR_MCP_EXE"] = sys.executable
                self.assertEqual(registry.values, expected)
                servers = json.loads((project / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
                self.assertIn("ntl-shared", servers)

    def test_claude_project_invalid_or_missing_folder_stops_before_any_write(self):
        project = self.root / "project"
        project.mkdir()
        config = project / ".mcp.json"
        config.write_text("{invalid private configuration", encoding="utf-8")
        with patch.object(self.registration, "_ensure_executable_env") as executable_env:
            with self.assertRaisesRegex(ValueError, "not valid UTF-8 JSON"):
                self.registration.register_claude_project(project)
            with self.assertRaisesRegex(ValueError, "does not exist"):
                self.registration.register_claude_project(self.root / "missing")
        executable_env.assert_not_called()
        self.assertEqual(config.read_text(encoding="utf-8"), "{invalid private configuration")

    def test_concurrent_native_configuration_change_refuses_write(self):
        project = self.root / "project"
        project.mkdir()
        config = project / ".mcp.json"
        config.write_bytes(b"{}")

        def concurrent_edit():
            config.write_bytes(b'{"new":"edit"}')

        with patch.object(self.registration, "_ensure_executable_env", side_effect=concurrent_edit):
            with self.assertRaises(RuntimeError):
                self.registration.register_claude_project(project)
        self.assertEqual(config.read_bytes(), b'{"new":"edit"}')

    def test_one_failed_client_does_not_stop_the_others(self):
        codex = self.root / "config.toml"
        codex.write_bytes(b"model = \n")
        user = self.root / ".claude.json"
        user.write_text("{}", encoding="utf-8")
        paths = {"codex": codex, "claude": user}
        with (patch.object(self.registration, "ensure_config"), patch.object(self.registration, "_ensure_token"),
              patch.object(self.registration, "_config_path", side_effect=paths.__getitem__),
              patch.object(self.registration, "desktop_candidates", return_value=[])):
            outcomes = self.registration.register_selected(codex=True, claude_user=True, claude_desktop=True)
        self.assertEqual([(outcome.client, outcome.ok) for outcome in outcomes],
                         [("codex", False), ("claude-user", True), ("claude-desktop", False)])
        self.assertIn("ntl-shared", json.loads(user.read_text(encoding="utf-8"))["mcpServers"])
        text, failed = self.registration._summary(outcomes, True)
        self.assertTrue(failed)
        self.assertIn("登録しました", text)
        self.assertIn("登録できませんでした", text)
        self.assertIn("not valid UTF-8 TOML", text)

    def test_command_line_maps_options_and_reports_failure_by_exit_code(self):
        from neuron_tickets_library_mcp.native_registration import Outcome

        calls = []

        def register(**kwargs):
            calls.append(kwargs)
            return [Outcome("codex", self.root / "config.toml", True, ""),
                    Outcome("claude-project", self.root / "p/.mcp.json", False, "reason shown")]

        error = io.StringIO()
        with (patch.object(self.registration, "_require_installed"), patch.object(self.registration, "_prepare"),
              patch.object(self.registration, "register_selected", side_effect=register),
              patch.object(self.registration, "_notify_environment", return_value=True),
              contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(error)):
            code = self.registration.cli_main(["--codex", "--claude-project", str(self.root / "p")])
            self.assertEqual(code, 1)
            self.assertEqual(calls, [{"codex": True, "claude_user": False, "claude_desktop": False,
                                      "projects": [self.root / "p"]}])
            self.assertIn("reason shown", error.getvalue())
            with self.assertRaises(SystemExit):
                self.registration.cli_main(["--unknown"])

    def test_command_line_requires_a_client(self):
        with (patch.object(self.registration, "_require_installed"),
              contextlib.redirect_stderr(io.StringIO())):
            with self.assertRaises(SystemExit) as raised:
                self.registration.cli_main([])
        self.assertEqual(raised.exception.code, 2)

    def test_window_uses_windows_powershell_and_returns_the_selection(self):
        state = self.registration._window_state()
        self.assertIn(self.registration.PROJECT_PROMPT, json.dumps(state, ensure_ascii=False))
        self.assertEqual([client["key"] for client in state["clients"]], ["codex", "claude-user", "claude-desktop"])
        output = json.dumps({"selected": "codex", "project": "D:/project"})
        result = subprocess.CompletedProcess([], 0, output, "private diagnostic")
        with patch.object(self.registration.subprocess, "run", return_value=result) as run:
            self.assertEqual(self.registration._show_window(state), {"selected": ["codex"], "project": "D:/project"})
        command = run.call_args.args[0]
        self.assertEqual(command[:4], ["powershell.exe", "-NoProfile", "-NonInteractive", "-STA"])
        script = base64.b64decode(command[-1]).decode("utf-16-le")
        self.assertIn("FolderBrowserDialog", script)
        self.assertEqual(json.loads(run.call_args.kwargs["env"]["_NTL_REGISTRATION_STATE"]), state)
        # The result box comes from this process after the window closes, so the window hands it the foreground (#378).
        self.assertEqual(run.call_args.kwargs["env"]["_NTL_REGISTRATION_PARENT"], str(os.getpid()))
        self.assertIn("AllowSetForegroundWindow([int]$env:_NTL_REGISTRATION_PARENT)", script)
        cancelled = subprocess.CompletedProcess([], 0, "", "")
        with patch.object(self.registration.subprocess, "run", return_value=cancelled):
            self.assertIsNone(self.registration._show_window(state))

    @unittest.skipUnless(os.name == "nt" and shutil.which("powershell.exe"), "Windows PowerShell")
    def test_window_script_parses_in_windows_powershell(self):
        check = ("$errors = $null; "
                 "[System.Management.Automation.Language.Parser]::ParseInput($env:_NTL_TEST_SCRIPT, "
                 "[ref]$null, [ref]$errors) | Out-Null; $errors.Count")
        result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", check],
                                env=dict(os.environ, _NTL_TEST_SCRIPT=self.registration._WINDOW_SCRIPT),
                                capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual((result.returncode, result.stdout.strip()), (0, "0"), result.stderr)

    def test_tray_menu_opens_the_window_as_a_separate_process(self):
        from neuron_tickets_library_mcp import tray_controller

        with patch("subprocess.Popen") as popen:
            tray_controller._open_registration()
        command = popen.call_args.args[0]
        self.assertEqual(command[-1], "--configure-clients")


if __name__ == "__main__":
    unittest.main()
