"""Repo-root-relative path helpers for fonts, data, and output directories."""
from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def font_path(name: str) -> str:
    return str(REPO_ROOT / "fonts" / name)


def data_path(name: str) -> str:
    return str(REPO_ROOT / "data" / name)


def out_path(*parts: str) -> str:
    return str(REPO_ROOT / "out" / Path(*parts))
