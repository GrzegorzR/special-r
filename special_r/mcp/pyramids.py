"""Canonical pyramid primitive for the MCP generator.

`SmoothStatePym` is a `StatePym` subclass whose `change_*` methods use
`create_smooth_transition_fun` instead of the legacy
`create_transition_fun`. The legacy variant adds `slope_param / dt`
inside the `tanh` argument, which saturates (and therefore collapses
the transition to a single step) whenever `transition_time` is small.
The smooth variant multiplies `slope_param` by `1 / (t1 - t0)`, giving
a proper S-curve regardless of transition_time. This lets the
generator pick sub-second transitions without the motion flattening
out.

`SelectableStatePym` additionally takes a `tween` callable so the
generator can route `linear` or legacy `tanh` spec options through the
same pyramid, keeping the change-method plumbing identical across
transitions.
"""

from __future__ import annotations

from typing import Callable

from special_r.compositions.state_pym import StatePym
from special_r.palettes.transitions import (
    create_linear_transition_fun,
    create_smooth_transition_fun,
    create_transition_fun,
)


TweenFactory = Callable[[float, float, float, float], Callable[[float], float]]


def smooth_tween(v0: float, v1: float, t0: float, t1: float) -> Callable[[float], float]:
    return create_smooth_transition_fun(v0, v1, t0, t1)


def linear_tween(v0: float, v1: float, t0: float, t1: float) -> Callable[[float], float]:
    return create_linear_transition_fun(v0, v1, t0, t1)


def legacy_tanh_tween(v0: float, v1: float, t0: float, t1: float) -> Callable[[float], float]:
    return create_transition_fun(v0, v1, t0, t1)


class SelectableStatePym(StatePym):
    """`StatePym` whose change-methods route through a caller-supplied tween.

    Instances are given a `tween_factory(v0, v1, t0, t1) -> f(t)` via
    `set_tween`. All `change_*` methods delegate to that factory so
    a single pyramid class serves all transition spec options.
    """

    _tween_factory: TweenFactory = staticmethod(smooth_tween)

    def set_tween(self, tween_factory: TweenFactory) -> None:
        self._tween_factory = tween_factory

    def change_pos(self, x1, y1, translation_time):  # type: ignore[override]
        x0, y0 = self.x, self.y
        t0, t1 = self.t, self.t + translation_time
        fx = self._tween_factory(x0, x1, t0, t1)
        fy = self._tween_factory(y0, y1, t0, t1)
        self.pos_fun = lambda t: (int(fx(t)), int(fy(t)))

    def change_xyt(self, x1, y1, translation_time=10.0):  # type: ignore[override]
        x0, y0 = self.x_t, self.y_t
        t0, t1 = self.t, self.t + translation_time
        fx = self._tween_factory(x0, x1, t0, t1)
        fy = self._tween_factory(y0, y1, t0, t1)
        self.xyt_fun = lambda t: (fx(t), fy(t))

    def change_scale(self, s1, translation_time=10):  # type: ignore[override]
        s0 = self.scale
        t0, t1 = self.t, self.t + translation_time
        fs = self._tween_factory(s0, s1, t0, t1)
        self.scale_fun = lambda t: fs(t)

    def change_size(self, h1, w1, translation_time):  # type: ignore[override]
        h0, w0 = self.h, self.w
        t0, t1 = self.t, self.t + translation_time
        fh = self._tween_factory(h0, h1, t0, t1)
        fw = self._tween_factory(w0, w1, t0, t1)
        self.size_fun = lambda t: (fw(t), fh(t))


__all__ = [
    "SelectableStatePym",
    "TweenFactory",
    "smooth_tween",
    "linear_tween",
    "legacy_tanh_tween",
]
