"""movie_3 scene registry (drawSvg-backed artwork).

`SCENES` maps scene names to zero-arg callables that emit SVG/PNG
files. Driven by `scripts/render_svg.py`.

Some underlying functions hardcode their output path; the zero-arg
wrappers here accept that and do not try to override it. A later
phase (Phase 7) will unify this with pygame rendering via a `Canvas`
abstraction.
"""
from special_r.movie_3 import scene_2 as _scene_2


def order_2() -> None:
    _scene_2.order_2()


def grid_r_order_5() -> None:
    import os

    import drawSvg as draw

    svg_elem = draw.Text("R", 60, 0, 0)
    out_file = os.path.join("out", "movie_3", "R_5")
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    _scene_2.draw_grid(svg_elem, out_file, 5)


SCENES: dict = {
    "order_2": order_2,
    "grid_r_order_5": grid_r_order_5,
}
