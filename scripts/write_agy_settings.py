#!/usr/bin/env python3
"""Write Antigravity CLI settings for headless Gemini API key auth."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.agy_setup import prepare_agy_runtime


def main() -> None:
    status = prepare_agy_runtime(install_if_missing=False)
    print(
        "agy runtime ready:",
        f"installed={status['agy_installed']}",
        f"settings={status['settings_path']}",
        f"modelProvider={status['model_provider']}",
        f"gemini_api_key_set={status['gemini_api_key_set']}",
    )


if __name__ == "__main__":
    main()
