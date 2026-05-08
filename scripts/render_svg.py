"""Render a drawSvg-backed movie or single scene to SVG/PNG.

Usage:
    python scripts/render_svg.py movie_3                    # every scene in movie_3
    python scripts/render_svg.py movie_3 order_2            # one scene
    python scripts/render_svg.py movie_4 scene_1            # movie_4 scene

Each movie package (movie_3, movie_4) exposes `SCENES: dict[str, Callable[[], None]]`
in its `__init__.py`. Each entry is a zero-arg wrapper that computes
its own output path (under `out/movie_X/scene_Y`) and emits SVG/PNG
via `drawSvg`.

This is the SVG sibling of `scripts/render_movie.py`. Kept separate
because the underlying scene functions don't share the `Scene`
interface of pygame movies and don't produce pygame surfaces. Phase 7
(see `docs/REFACTOR_PLAN.md`) will unify both CLIs behind a `Canvas`
abstraction.
"""
from __future__ import annotations

import argparse
import importlib
import sys


ALLOWED_MOVIES = ("movie_3", "movie_4")


def _load_movie(name: str):
    if name not in ALLOWED_MOVIES:
        raise SystemExit(
            f"render_svg.py only drives {', '.join(ALLOWED_MOVIES)}; "
            f"got {name!r}. For pygame movies use render_movie.py."
        )
    try:
        return importlib.import_module(f"special_r.{name}")
    except ModuleNotFoundError as exc:
        raise SystemExit(f"cannot import special_r.{name}: {exc}") from exc


def _render_all(movie_module, movie_name: str) -> None:
    order = getattr(movie_module, "MOVIE_ORDER", None) or tuple(movie_module.SCENES)
    for name in order:
        print(f"[render_svg] {movie_name} / {name}")
        movie_module.SCENES[name]()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("movie", help=f"movie package name; one of: {', '.join(ALLOWED_MOVIES)}")
    parser.add_argument(
        "scene",
        nargs="?",
        help="scene name from SCENES; omit to render every scene in registry order",
    )
    args = parser.parse_args(argv)

    movie = _load_movie(args.movie)
    scenes: dict = getattr(movie, "SCENES", None)
    if scenes is None:
        raise SystemExit(f"special_r.{args.movie} has no SCENES registry")

    if args.scene is None:
        _render_all(movie, args.movie)
        return 0

    if args.scene not in scenes:
        known = ", ".join(scenes)
        raise SystemExit(f"unknown scene {args.scene!r} in {args.movie} (known: {known})")

    scenes[args.scene]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
