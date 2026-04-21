"""Render every `movie_1` scene into `out/movie_1_scenes/<scene>/`.

For each scene in `special_r.movie_1.SCENES` this script:
  1. Calls the scene factory to build a fresh `Scene`.
  2. Writes PNG frames to `out/movie_1_scenes/<scene>/frames/`.
  3. Encodes them to `out/movie_1_scenes/<scene>/<scene>.mp4` at 60 fps.

Use `--scenes scene_1 scene_3` to render a subset.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import time
from pathlib import Path

from special_r.io.video import frames_to_mp4
from special_r.movie_1 import SCENES


OUT_ROOT = Path("out/movie_1_scenes")


def render_scene(name: str, out_root: Path, fps: int = 60) -> Path:
    scene_dir = out_root / name
    frames_dir = scene_dir / "frames"
    mp4_path = scene_dir / f"{name}.mp4"

    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)

    print(f"[{name}] building scene")
    scene = SCENES[name]()
    print(f"[{name}] rendering {scene.frames_num} frames -> {frames_dir}")
    t0 = time.time()
    scene.save_frames(str(frames_dir))
    print(f"[{name}] frames done in {time.time() - t0:.1f}s, encoding mp4")

    frames_to_mp4(str(frames_dir), str(mp4_path), fps=fps)
    print(f"[{name}] wrote {mp4_path}")
    return mp4_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--scenes",
        nargs="*",
        default=None,
        help="scenes to render (default: all). Order is the registry order.",
    )
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--out", default=str(OUT_ROOT))
    args = parser.parse_args(argv)

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    names: list[str] = args.scenes if args.scenes else list(SCENES.keys())
    unknown = [n for n in names if n not in SCENES]
    if unknown:
        raise SystemExit(f"unknown scene(s): {unknown}. Known: {list(SCENES.keys())}")

    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)

    start = time.time()
    for name in names:
        render_scene(name, out_root, fps=args.fps)
    print(f"\n[done] rendered {len(names)} scenes in {time.time() - start:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
