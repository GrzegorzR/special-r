"""Render a full movie or a single scene.

Usage:
    python scripts/render_movie.py movie_1                  # render full movie to out/movie_1/
    python scripts/render_movie.py movie_1 scene_3          # render one scene to out/movie_1/scene_3/
    python scripts/render_movie.py movie_1 scene_3 --display   # windowed playback, no output

Scene names are whatever keys the movie package's SCENES dict exposes.
Full-movie rendering uses `special_r.movie_1.utils.make_movie` when
available; otherwise each scene in SCENES is rendered sequentially.
"""
from __future__ import annotations

import argparse
import importlib
import os
import shutil
import sys
from pathlib import Path

from special_r.io.paths import out_path


def _load_movie(name: str):
    try:
        return importlib.import_module(f"special_r.{name}")
    except ModuleNotFoundError as exc:
        raise SystemExit(f"unknown movie: {name!r} ({exc})") from exc


def _render_scene(scene, output_dir: Path, display: bool) -> None:
    if display:
        scene.display()
        return
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    scene.save_frames(str(output_dir))


def _render_full(movie_module, movie_name: str) -> None:
    make_movie = getattr(
        importlib.import_module(f"special_r.{movie_name}.utils"),
        "make_movie",
        None,
    )
    order = getattr(movie_module, "MOVIE_ORDER", None) or tuple(movie_module.SCENES)
    scenes = [movie_module.SCENES[name]() for name in order]
    out_dir = Path(out_path(movie_name))
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if make_movie is not None:
        make_movie(scenes, str(out_dir))
    else:
        for name, scene in zip(order, scenes):
            _render_scene(scene, out_dir / name, display=False)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("movie", help="movie package name, e.g. movie_1")
    parser.add_argument("scene", nargs="?", help="scene name from SCENES; omit to render the full movie")
    parser.add_argument("--display", action="store_true", help="play in a window instead of saving frames")
    parser.add_argument("--out", default=None, help="override output directory (scene mode only)")
    args = parser.parse_args(argv)

    if not args.display:
        os.environ.setdefault("SDL_VIDEODRIVER", os.environ.get("SDL_VIDEODRIVER", "dummy"))

    movie = _load_movie(args.movie)
    scenes: dict = getattr(movie, "SCENES", None)
    if scenes is None:
        raise SystemExit(f"special_r.{args.movie} has no SCENES registry")

    if args.scene is None:
        if args.display:
            raise SystemExit("--display requires a specific scene name")
        _render_full(movie, args.movie)
        return 0

    if args.scene not in scenes:
        known = ", ".join(scenes)
        raise SystemExit(f"unknown scene {args.scene!r} in {args.movie} (known: {known})")

    scene = scenes[args.scene]()
    output_dir = Path(args.out) if args.out else Path(out_path(args.movie, args.scene))
    _render_scene(scene, output_dir, display=args.display)
    return 0


if __name__ == "__main__":
    sys.exit(main())
