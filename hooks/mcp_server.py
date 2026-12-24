"""Start the MCP server by path. Unlike `python -m`, this never imports modules from the current folder."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from injguard.mcp import main

if __name__ == "__main__":
    raise SystemExit(main())
