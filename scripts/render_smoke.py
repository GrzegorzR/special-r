"""Render a few frames of a scene to verify it instantiates and draws.

Used as a manual sanity check during refactor and as the basis for the
visual baseline test (Phase 0.6).

Usage:
    python scripts/render_smoke.py special_r.movie_1.scene_1:get_scene_1_obj
    python scripts/render_smoke.py special_r.movie_1.scene_1:get_scene_1_obj --frames 5 --out out/_smoke

The factory must return an object exposing
``animate(dt, output_dir, save_range=(start, end))`` — i.e. anything
derived from ``special_r.Scene.Scene``.
"""
from __future__ import annotations

import argparse
import importlib
import os
import shutil
import sys
from pathlib import Path


def _load_factory(spec: str):
    if ":" not in spec:
        raise SystemExit(f"target must be 'module:factory', got: {spec!r}")
    module_name, attr = spec.split(":", 1)
    module = importlib.import_module(module_name)
    try:
        return getattr(module, attr)
    except AttributeError as exc:
        raise SystemExit(f"{module_name} has no attribute {attr!r}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("target", help="module:factory reference, e.g. special_r.movie_1.scene_1:get_scene_1_obj")
    parser.add_argument("--frames", type=int, default=10, help="number of frames to render (default: 10)")
    parser.add_argument("--dt", type=float, default=0.05, help="simulation timestep (default: 0.05)")
    parser.add_argument("--out", default="out/_smoke", help="output directory (will be wiped)")
    parser.add_argument("--keep", action="store_true", help="don't wipe the output directory before rendering")
    args = parser.parse_args(argv)

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    factory = _load_factory(args.target)
    scene = factory()

    out_dir = Path(args.out)
    if out_dir.exists() and not args.keep:
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    scene.animate(dt=args.dt, output_dir=str(out_dir), save_range=(0, args.frames))

    rendered = sorted(out_dir.glob("*.png"))
    if not rendered:
        print(f"no frames rendered to {out_dir}", file=sys.stderr)
        return 1
    print(f"rendered {len(rendered)} frame(s) to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
