#!/usr/bin/env python3
import runpy
from pathlib import Path

server = Path(__file__).parent / "mcp_local" / "server.py"
runpy.run_path(str(server), run_name="__main__")
