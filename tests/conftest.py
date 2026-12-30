"""Test bootstrap: isolate workspace and secrets before settings import."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ["AGENT_WORKSPACE"] = tempfile.mkdtemp(prefix="shellsage-test-ws-")
os.environ.pop("AGENT_EXTRA_ROOTS", None)
os.environ.pop("AGENT_API_TOKEN", None)
os.environ.pop("GEMINI_API_KEY", None)


@pytest.fixture
def ws(tmp_path, monkeypatch):
    """Isolated workspace root wired into core.workspace and shell."""
    import core.tools.shell as shell
    import core.workspace as workspace

    root = (tmp_path / "ws").resolve()
    root.mkdir()
    monkeypatch.setattr(workspace, "WORKSPACE", root)
    monkeypatch.setattr(workspace, "ALLOWED_ROOTS", [root])
    monkeypatch.setattr(shell, "WORKSPACE", root)
    return root
