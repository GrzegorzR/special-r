"""Time-parametric transition functions, used for both color and animation."""
from __future__ import annotations

from numpy import tanh


def create_transition_fun(v0, v1, t0, t1, slope_param=6.):
    def out_fun(t):
        dt = t1 - t0
        dv = v1 - v0
        return ((tanh((t - t0 - (t1 - t0) / 2.) + slope_param / dt) + 1.) / 2.) * dv + v0

    return out_fun


def create_smooth_transition_fun(v0, v1, t0, t1, slope_param=6.):
    def out(x):
        if x < t0:
            return v0
        if x > t1:
            return v1
        return (tanh((x - t0 - (t1 - t0) / 2.) * slope_param / (t1 - t0)) + 1) / 2 * (v1 - v0) + v0

    return out


def create_linear_transition_fun(v0, v1, t0, t1):
    def out_fun(t):
        if t > t1:
            return v1
        if t < t0:
            return v0
        a = (v1 - v0) / (t1 - t0)
        b = v0 - a * t0
        return a * t + b

    return out_fun
