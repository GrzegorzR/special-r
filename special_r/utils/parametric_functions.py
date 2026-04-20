"""Back-compat shim. New homes:

- Parametric curves / helpers → `special_r.utils.parametric`.
- Transition generators → `special_r.palettes.transitions`.
"""
from special_r.palettes.transitions import (  # noqa: F401
    create_linear_transition_fun,
    create_smooth_transition_fun,
    create_transition_fun,
)
from special_r.utils.parametric import (  # noqa: F401
    LissajousCurve,
    ParametricCircle,
    ParametricSegment,
    circle_clockwise,
    circle_counterclockwise,
    concatenate_functions,
    parametric_functions,
)
