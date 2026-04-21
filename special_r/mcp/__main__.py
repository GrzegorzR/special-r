"""Enable `python -m special_r.mcp`."""
from __future__ import annotations

import sys

from special_r.mcp.cli import main


if __name__ == "__main__":
    sys.exit(main())
