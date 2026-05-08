"""Enable `python -m special_r.mcp`."""
from __future__ import annotations

import os
import sys

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from special_r.mcp.cli import main  # noqa: E402


if __name__ == "__main__":
    sys.exit(main())
