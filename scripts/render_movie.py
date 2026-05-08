"""Render a full pygame-backed movie or a single scene.

Usage:
    python scripts/render_movie.py movie_1                  # render full movie → out/movie_1/
    python scripts/render_movie.py movie_1 scene_3          # render one scene → out/movie_1/scene_3/
    python scripts/render_movie.py movie_1 scene_3 --display   # windowed playback, no output

    python scripts/render_movie.py movie_2                  # every movie_2 scene in registry order
    python scripts/render_movie.py movie_2 scene_1          # one movie_2 scene (self-rendered)

Scene names come from the `SCENES` dict in each movie package's
`__init__.py`. Two calling conventions are supported:

1. **Factory-style** (`movie_1`): `SCENES[name]()` returns a `Scene`
   object. The CLI owns the output directory; `--display` is
   honored.

2. **Self-rendering** (`movie_2`): `SCENES[name]()` performs its own
   rendering and returns `None`. The scene writes to its own
   hardcoded path (typically `out/<movie>/<scene>/`); `--out` /
   `--display` are not supported.

See `docs/REFACTOR_PLAN.md` (Phase 5.6) for why the two conventions
coexist; Phase 7 will unify them via a Canvas abstraction.

For SVG-backed movies (movie_3, movie_4) use `scripts/render_svg.py`.
"""
from __future__ import annotations

import argparse
import importlib
import os
import shutil
import sys
from pathlib import Path
from typing import Any

from special_r.io.paths import out_path


def _load_movie(name: str):
    try:
        return importlib.import_module(f"special_r.{name}")
    except ModuleNotFoundError as exc:
        raise SystemExit(f"unknown movie: {name!r} ({exc})") from exc


def _is_scene_object(obj: Any) -> bool:
    """Factory-style entries return a Scene instance; detect by duck type."""
    return obj is not None and (
        hasattr(obj, "save_frames") or hasattr(obj, "display") or hasattr(obj, "animate")
    )


def _render_scene(scene, output_dir: Path, display: bool) -> None:
    if display:
        scene.display()
        return
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    scene.save_frames(str(output_dir))


def _invoke_entry(
    entry,
    movie_name: str,
    scene_name: str,
    output_dir: Path | None,
    display: bool,
    self_rendering: bool,
) -> None:
    """Call one SCENES entry. Dispatches factory vs self-rendering."""
    if self_rendering:
        if display:
            raise SystemExit(
                f"--display unsupported for {movie_name}.{scene_name}: scene is "
                "self-rendering (renders on invocation, returns None)."
            )
        if output_dir is not None:
            print(
                f"note: --out ignored for {movie_name}.{scene_name} — scene "
                "writes to its own hardcoded output path.",
                file=sys.stderr,
            )
        entry()
        return

    result = entry()
    if _is_scene_object(result):
        target = output_dir if output_dir is not None else Path(out_path(movie_name, scene_name))
        _render_scene(result, target, display)
        return

    raise SystemExit(
        f"{movie_name}.{scene_name} returned a non-Scene value and "
        f"special_r.{movie_name} is not flagged SELF_RENDERING=True; "
        "either mark the movie self-rendering or update the scene to "
        "return a Scene instance."
    )


def _render_full(movie_module, movie_name: str) -> None:
    order = getattr(movie_module, "MOVIE_ORDER", None) or tuple(movie_module.SCENES)
    self_rendering = bool(getattr(movie_module, "SELF_RENDERING", False))

    if self_rendering:
        for name in order:
            print(f"[render_movie] {movie_name} / {name}")
            movie_module.SCENES[name]()
        return

    make_movie = None
    try:
        make_movie = getattr(
            importlib.import_module(f"special_r.{movie_name}.utils"),
            "make_movie",
            None,
        )
    except ModuleNotFoundError:
        pass

    out_dir = Path(out_path(movie_name))
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    scenes = [movie_module.SCENES[name]() for name in order]
    if make_movie is not None:
        make_movie(scenes, str(out_dir))
        return

    for name, scene in zip(order, scenes):
        _render_scene(scene, out_dir / name, display=False)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("movie", help="movie package name, e.g. movie_1")
    parser.add_argument(
        "scene",
        nargs="?",
        help="scene name from SCENES; omit to render the full movie",
    )
    parser.add_argument(
        "--display", action="store_true", help="play in a window instead of saving frames"
    )
    parser.add_argument(
        "--out",
        default=None,
        help="override output directory (factory-style scenes only)",
    )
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

    output_dir = Path(args.out) if args.out else None
    self_rendering = bool(getattr(movie, "SELF_RENDERING", False))
    _invoke_entry(
        scenes[args.scene],
        args.movie,
        args.scene,
        output_dir,
        args.display,
        self_rendering,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
