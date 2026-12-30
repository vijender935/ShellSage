import subprocess

from config.settings import COMMAND_TIMEOUT_MAX
from core.tools.shell import run_command


def test_timeout_max_supports_agy_runs():
    assert COMMAND_TIMEOUT_MAX >= 300


def test_requested_timeout_of_300_is_honored(ws, monkeypatch):
    captured = {}

    def fake_run(*_args, **kwargs):
        captured.update(kwargs)

        class Result:
            returncode = 0
            stdout = "ok"
            stderr = ""

        return Result()

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = run_command("echo hi", timeout=300)
    assert result["success"] is True
    assert result["timeout"] == 300
    assert captured["timeout"] == 300


def test_timeout_above_max_is_clamped(ws, monkeypatch):
    captured = {}

    def fake_run(*_args, **kwargs):
        captured.update(kwargs)

        class Result:
            returncode = 0
            stdout = "ok"
            stderr = ""

        return Result()

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = run_command("echo hi", timeout=10_000)
    assert result["timeout"] == COMMAND_TIMEOUT_MAX
    assert captured["timeout"] == COMMAND_TIMEOUT_MAX


def test_command_times_out(ws):
    result = run_command("sleep 2", timeout=1)
    assert result["success"] is False
    assert "timed out after 1s" in result["error"]


def test_invalid_timeout_is_rejected(ws):
    result = run_command("echo hi", timeout="nope")  # type: ignore[arg-type]
    assert result["success"] is False
    assert "integer" in result["error"]
