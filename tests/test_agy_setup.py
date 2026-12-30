import json
import os
from pathlib import Path

from core.agy_setup import ensure_antigravity_settings, prepare_agy_runtime, settings_path


def test_settings_json_sets_gemini_provider_and_preserves_keys(tmp_path):
    home = tmp_path / "home"
    path = settings_path(home)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"theme": "dark", "modelProvider": "other"}), encoding="utf-8")

    written = ensure_antigravity_settings(home)
    data = json.loads(written.read_text(encoding="utf-8"))
    assert written == path
    assert data["modelProvider"] == "gemini"
    assert data["theme"] == "dark"
    assert "GEMINI_API_KEY" not in written.read_text(encoding="utf-8")


def test_prepare_agy_runtime_does_not_require_api_key(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))

    status = prepare_agy_runtime(install_if_missing=False)
    settings = Path(status["settings_path"])
    assert settings.exists()
    data = json.loads(settings.read_text(encoding="utf-8"))
    assert data["modelProvider"] == "gemini"
    assert status["gemini_api_key_set"] is False
    assert str(home / ".local" / "bin") in os.environ["PATH"]
