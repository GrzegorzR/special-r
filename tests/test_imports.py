"""Smoke test: every module under special_r/ imports cleanly.

Files whose stem isn't a valid Python identifier (e.g. movie_4/1.py) are
skipped — they will be renamed in Phase 5. Modules that depend on
optional third-party packages are skipped if those packages aren't
installed in the current environment.
"""
from __future__ import annotations

import importlib
from pathlib import Path

import pytest

PKG_ROOT = Path(__file__).resolve().parents[1] / "special_r"


def _collect_modules() -> list[str]:
    modules: list[str] = []
    for path in PKG_ROOT.rglob("*.py"):
        if "_vendor" in path.parts:
            continue
        if not path.stem.isidentifier():
            continue
        rel_parts = list(path.relative_to(PKG_ROOT.parent).parts)
        if path.name == "__init__.py":
            rel_parts = rel_parts[:-1]
        else:
            rel_parts[-1] = path.stem
        modules.append(".".join(rel_parts))
    return sorted(set(modules))


MODULES = _collect_modules()

# Modules whose import is broken today and will be fixed in Phase 2 of the
# refactor. Tracked here so the baseline test suite stays green.
XFAIL_PHASE2 = {
    "special_r.movie_2.scene_3": (
        "imports `rotate` from movie_2.scene_2, which does not define it"
    ),
}


def _maybe_xfail(module_name: str) -> None:
    reason = XFAIL_PHASE2.get(module_name)
    if reason:
        pytest.xfail(reason)


@pytest.mark.parametrize("module_name", MODULES)
def test_module_imports(module_name: str) -> None:
    _maybe_xfail(module_name)
    try:
        importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        missing = exc.name or ""
        if missing and not missing.startswith("special_r"):
            pytest.skip(f"third-party dep {missing!r} not installed")
        raise
