"""Back-compat shim. The contents of this module were split by concern:

- `Shape`, `ShapeB`, `Triangle` → `special_r.geometry.shapes`
- `Rhombus` → `special_r.geometry.rhombus`
- `RhombusFractal`, `HorRhombusFractal` → `special_r.compositions.rhombus_fractal`
"""
from special_r.compositions.rhombus_fractal import (  # noqa: F401
    HorRhombusFractal,
    RhombusFractal,
)
from special_r.geometry.rhombus import Rhombus  # noqa: F401
from special_r.geometry.shapes import Shape, ShapeB, Triangle  # noqa: F401
