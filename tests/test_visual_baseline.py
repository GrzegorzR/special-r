"""Render a handful of reference scenes and diff them against committed
baseline PNGs. Catches unintended visual drift during refactors.

Regenerate baselines after an *intentional* visual change:

    UPDATE_BASELINES=1 SDL_VIDEODRIVER=dummy \
        .venv/bin/python -m pytest tests/test_visual_baseline.py
"""
from __future__ import annotations

import importlib
import os
import shutil
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageChops

BASELINE_DIR = Path(__file__).parent / "baselines"
PIXEL_TOL = 2  # per-channel difference tolerated for AA jitter


SCENES = [
    # (test-id, module, factory, dt, frame indices to check)
    ("movie_1_scene_1", "special_r.movie_1.scene_1", "get_scene_1_obj", 0.05, (0, 5)),
    ("movie_1_scene_3", "special_r.movie_1.scene_3", "get_scene_3_obj", 0.05, (0, 5)),
]


def _render(module: str, factory: str, dt: float, max_frame: int, out_dir: Path) -> None:
    mod = importlib.import_module(module)
    scene = getattr(mod, factory)()
    out_dir.mkdir(parents=True, exist_ok=True)
    scene.animate(dt=dt, output_dir=str(out_dir), save_range=(0, max_frame + 1))


def _max_channel_diff(a: Image.Image, b: Image.Image) -> int:
    assert a.size == b.size, f"size mismatch {a.size} vs {b.size}"
    diff = ImageChops.difference(a.convert("RGBA"), b.convert("RGBA"))
    if diff.getbbox() is None:
        return 0
    return int(np.asarray(diff).max())


@pytest.mark.parametrize(("module", "factory", "dt", "frames"),
                         [(s[1], s[2], s[3], s[4]) for s in SCENES],
                         ids=[s[0] for s in SCENES])
def test_scene_matches_baseline(tmp_path: Path, module: str, factory: str,
                                dt: float, frames: tuple[int, ...]) -> None:
    scene_id = module.rsplit(".", 2)[-2] + "_" + module.rsplit(".", 1)[-1]
    _render(module, factory, dt, max(frames), tmp_path)

    baseline_subdir = BASELINE_DIR / scene_id
    update = bool(os.environ.get("UPDATE_BASELINES"))
    if update:
        if baseline_subdir.exists():
            shutil.rmtree(baseline_subdir)
        baseline_subdir.mkdir(parents=True)

    for idx in frames:
        rendered = tmp_path / f"pym{idx:04d}.png"
        assert rendered.exists(), f"render did not produce {rendered}"
        baseline = baseline_subdir / f"pym{idx:04d}.png"

        if update:
            shutil.copy(rendered, baseline)
            continue

        assert baseline.exists(), (
            f"baseline missing: {baseline}\n"
            f"run with UPDATE_BASELINES=1 to generate"
        )
        diff = _max_channel_diff(Image.open(rendered), Image.open(baseline))
        assert diff <= PIXEL_TOL, (
            f"{scene_id} frame {idx}: max per-channel diff {diff} > {PIXEL_TOL}"
        )
