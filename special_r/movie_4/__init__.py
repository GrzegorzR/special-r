"""movie_4 scene registry (drawSvg-backed animations).

`SCENES` maps scene names to zero-arg callables. Each wrapper
computes an output directory under `out/movie_4/…` via
`io.paths.out_path` and calls the underlying scene function.

Driven by `scripts/render_svg.py`. See Phase 5.6 in the refactor plan.

Entries intentionally exclude the few functions in
`movie_4/scene_6.py` / `short_2*.py` / `short_3.py` that either (a)
depend on optional third-party packages not in `pyproject.toml`
(`scipy`, `planar`, `cairo`), or (b) reference undefined free
variables in their source. Those modules still import cleanly but
are not exposed as maintained entries.
"""
from __future__ import annotations

from pathlib import Path

from special_r.io.paths import out_path
from special_r.movie_4 import scene_1 as _s1
from special_r.movie_4 import scene_2 as _s2
from special_r.movie_4 import scene_3 as _s3
from special_r.movie_4 import scene_4 as _s4
from special_r.movie_4 import scene_5 as _s5
from special_r.movie_4 import scene_6 as _s6


def _prepare(name: str) -> str:
    path = Path(out_path("movie_4", name))
    path.mkdir(parents=True, exist_ok=True)
    return str(path)


def scene_1() -> None:
    _s1.main(_prepare("scene_1"))


def scene_2() -> None:
    _s2.main(_prepare("scene_2"))


def scene_3_vertical() -> None:
    _s3.animate_order(7, _s3.R_svg, 0, 0, _prepare("scene_3_vertical"))


def scene_4() -> None:
    _s4.main(_prepare("scene_4"))


def scene_5_vertical_out() -> None:
    _s5.scene_vertical_out(_prepare("scene_5_vertical_out"), 120)


def scene_6_main_3() -> None:
    _s6.main_3(_prepare("scene_6_main_3"))


SCENES: dict = {
    "scene_1": scene_1,
    "scene_2": scene_2,
    "scene_3_vertical": scene_3_vertical,
    "scene_4": scene_4,
    "scene_5_vertical_out": scene_5_vertical_out,
    "scene_6_main_3": scene_6_main_3,
}
