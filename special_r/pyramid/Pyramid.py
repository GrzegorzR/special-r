"""Back-compat shim. Canonical location: `special_r.compositions.Pyramid`.

The canonical copy has a fixed `change_borders_colorsets` spelling (the
legacy one here had the typo `change_borders_colorstes`) and a
shape-signature cache in `PyramidMoving.update` that avoids rebuilding
the rect stack every frame. All call sites should migrate to the
`compositions` path; this shim exists only to keep existing imports
working through Phase 6.6's compat-wrapper sunset.
"""
from special_r.compositions.Pyramid import (  # noqa: F401
    Pyramid,
    PyramidMoving,
    simple,
    simple2,
)
