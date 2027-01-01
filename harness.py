"""The harness entry point named in the submission rules.

The implementation lives in two files: `serve.py` holds the three roles, the tool
dispatch, the MCP client, context compaction and the retries; `taskbridge.py`
holds the WebSocket serve protocol. This module is the documented entry point
and runs exactly that harness, so `python harness.py` and `python serve.py` are
the same program.
"""

from __future__ import annotations

import pathlib
import runpy
import sys

HERE = pathlib.Path(__file__).resolve().parent

if __name__ == "__main__":
  sys.path.insert(0, str(HERE))
  runpy.run_path(str(HERE / "serve.py"), run_name="__main__")
