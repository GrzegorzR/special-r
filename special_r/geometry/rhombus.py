"""Rhombus: a four-vertex Shape defined by diagonals p (vertical) and q (horizontal)."""
from __future__ import annotations

import numpy as np

from special_r.geometry.shapes import Shape


class Rhombus(Shape):
    def __init__(self, x, y, p, q, color):
        self.x, self.y = x, y
        self.p, self.q = p, q
        ver_points_arr = np.array([
            (x, y + (p / 2.)),
            (x + (q / 2.), y),
            (x, y - (p / 2.)),
            (x - (q / 2.), y),
        ])
        super().__init__(ver_points_arr, color)
