"""Idempotent runtime setup for Google Antigravity CLI (`agy`) headless use."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INSTALL_DIR = REPO_ROOT / ".local" / "bin"
SETTINGS_RELATIVE = Path(".gemini") / "antigravity-cli" / "settings.json"
OFFICIAL_INSTALL_URL = "https://antigravity.google/cli/install.sh"


def install_dir() -> Path:
    raw = os.getenv("AGY_INSTALL_DIR", "").strip()
    return Path(raw).expanduser().resolve() if raw else DEFAULT_INSTALL_DIR


def agy_binary_candidates() -> list[Path]:
    home_local = Path.home() / ".local" / "bin" / "agy"
    return [install_dir() / "agy", home_local]


def find_agy() -> Path | None:
    for candidate in agy_binary_candidates():
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    found = shutil.which("agy")
    return Path(found) if found else None


def prepend_agy_path() -> None:
    """Ensure project and user install dirs are on PATH for child processes."""
    extras = [str(install_dir()), str(Path.home() / ".local" / "bin")]
    current = os.environ.get("PATH", "")
    parts = [p for p in current.split(os.pathsep) if p]
    for extra in reversed(extras):
        if extra and extra not in parts:
            parts.insert(0, extra)
    os.environ["PATH"] = os.pathsep.join(parts)


def settings_path(home: Path | None = None) -> Path:
    return (home or Path.home()) / SETTINGS_RELATIVE


def ensure_antigravity_settings(home: Path | None = None) -> Path:
    """Write/merge ~/.gemini/antigravity-cli/settings.json with modelProvider=gemini.

    Existing keys are preserved. GEMINI_API_KEY is never written to this file;
    the CLI reads it from the process environment.
    """
    path = settings_path(home)
    data: dict[str, Any] = {}
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, json.JSONDecodeError):
            data = {}
    data["modelProvider"] = "gemini"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def install_agy_if_needed(*, required: bool = False) -> Path | None:
    """Install agy via the official Linux installer when the binary is missing.

    Failures are non-fatal unless *required* is true.
    """
    existing = find_agy()
    if existing is not None:
        return existing

    target = install_dir()
    target.mkdir(parents=True, exist_ok=True)
    install_url = os.getenv("AGY_INSTALL_URL", OFFICIAL_INSTALL_URL).strip() or OFFICIAL_INSTALL_URL
    command = f'curl -fsSL "{install_url}" | bash -s -- --dir "{target}"'
    try:
        completed = subprocess.run(
            command,
            shell=True,
            check=False,
            capture_output=True,
            text=True,
            timeout=180,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        if required:
            raise RuntimeError(f"Antigravity CLI install failed: {exc}") from exc
        return None

    binary = target / "agy"
    if completed.returncode == 0 and binary.is_file():
        binary.chmod(binary.stat().st_mode | 0o111)
        return binary

    if required:
        detail = (completed.stderr or completed.stdout or "unknown error").strip()
        raise RuntimeError(f"Antigravity CLI install failed: {detail}")
    return find_agy()


def prepare_agy_runtime(*, install_if_missing: bool = False) -> dict[str, Any]:
    """Prepare PATH, settings.json, and optionally install agy.

    Never logs or returns GEMINI_API_KEY.
    """
    prepend_agy_path()
    settings = ensure_antigravity_settings()
    binary = find_agy()
    if binary is None and install_if_missing:
        required = os.getenv("AGY_SETUP_REQUIRED", "").strip().lower() in {"1", "true", "yes", "on"}
        binary = install_agy_if_needed(required=required)
        prepend_agy_path()
    return {
        "agy_installed": binary is not None,
        "agy_path": str(binary) if binary else "",
        "settings_path": str(settings),
        "model_provider": "gemini",
        "gemini_api_key_set": bool(os.getenv("GEMINI_API_KEY", "").strip()),
    }
