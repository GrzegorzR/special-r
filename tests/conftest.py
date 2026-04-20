"""Test-suite bootstrap.

pygame needs a video driver at import time; the dummy driver lets
tests run headless on macOS/CI.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
