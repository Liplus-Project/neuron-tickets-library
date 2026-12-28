"""Windows user-environment and naming helpers for MCP client registration.

The registration itself (window and command line) lives in native_registration.
"""

from __future__ import annotations

import os
import json
import secrets
import sys
from pathlib import Path

from .http_server import LEGACY_TOKEN_ENV, TOKEN_ENV, _validate_bearer_token

SERVER_NAME = "ntl-shared"
EXE_ENV = "NTL_MCP_EXE"
# Names used before the rename to Neuron Tickets Library (#361). Registration
# replaces a legacy entry with SERVER_NAME and keeps legacy variables pointing here.
LEGACY_SERVER_NAME = "ngr-shared"
LEGACY_EXE_ENV = "NGR_MCP_EXE"


def _config_path(client: str) -> Path:
    if client == "codex":
        return Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "config.toml"
    return Path.home() / ".claude.json"


def _mcp_servers(path: Path) -> dict:
    if not path.exists():
        return {}
    if not path.is_file():
        raise ValueError("MCP configuration path is not a file")
    try:
        document = json.loads(path.read_text(encoding="utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("MCP configuration is not valid UTF-8 JSON") from error
    if not isinstance(document, dict):
        raise ValueError("MCP configuration root must be an object")
    servers = document.get("mcpServers", {})
    if not isinstance(servers, dict):
        raise ValueError("MCP configuration mcpServers must be an object")
    return servers


def _ensure_executable_env() -> None:
    import winreg

    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, "Environment", 0,
                            winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, EXE_ENV, 0, winreg.REG_SZ, sys.executable)
        try:
            winreg.QueryValueEx(key, LEGACY_EXE_ENV)
        except FileNotFoundError:
            pass
        else:
            # Pre-rename project entries launch ${NGR_MCP_EXE}; point it at this EXE.
            winreg.SetValueEx(key, LEGACY_EXE_ENV, 0, winreg.REG_SZ, sys.executable)
            os.environ[LEGACY_EXE_ENV] = sys.executable
    os.environ[EXE_ENV] = sys.executable


def _ensure_token() -> None:
    import winreg

    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, "Environment", 0,
                            winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
        try:
            current, _ = winreg.QueryValueEx(key, TOKEN_ENV)
        except FileNotFoundError:
            current = ""
        if not current:
            # Carry the pre-rename token over so running legacy entries keep matching.
            try:
                current, _ = winreg.QueryValueEx(key, LEGACY_TOKEN_ENV)
            except FileNotFoundError:
                current = ""
            if current:
                _validate_bearer_token(current)
                winreg.SetValueEx(key, TOKEN_ENV, 0, winreg.REG_SZ, current)
        if current:
            _validate_bearer_token(current)
        else:
            current = secrets.token_urlsafe(32)
            winreg.SetValueEx(key, TOKEN_ENV, 0, winreg.REG_SZ, current)
    os.environ[TOKEN_ENV] = current
