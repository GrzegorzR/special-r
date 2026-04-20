"""Parametric curve callables and generic function helpers."""
from __future__ import annotations

from math import cos, pi, sin


def circle_clockwise(t):
    return sin(t), cos(t)


def circle_counterclockwise(t):
    return -sin(t), -cos(t + pi)


class ParametricCircle:
    def __init__(self, clockwise, phase=0, r_speed=1.):
        self.clockwise = clockwise
        self.phase = phase
        self.r_speed = r_speed

    def __call__(self, *args, **kwargs):
        t = args[0]
        if self.clockwise:
            return sin(self.r_speed * t + self.phase) / 10., cos(self.r_speed * t + self.phase) / 10.
        return sin(-(self.r_speed * t + self.phase)) / 10., cos(-(self.r_speed * t + self.phase)) / 10.


class LissajousCurve:
    def __init__(self, kx=4, ky=1, a=1, b=1):
        self.kx = kx
        self.ky = ky
        self.a = a
        self.b = b

    def __call__(self, *args, **kwargs):
        t = args[0]
        return self.a * cos(t * self.kx) / 20, self.b * sin((t / 2) * self.ky) / 20


class ParametricSegment:
    def __init__(self, a=1):
        self.a = a

    def __call__(self, *args, **kwargs):
        t = args[0]
        return self.a * sin(t), 0


parametric_functions = {
    'clockwise': circle_clockwise,
    'counterclock': circle_counterclockwise,
}


def concatenate_functions(funs, time_ranges):
    def out_fun(t):
        if t < time_ranges[0][0]:
            return funs[0](t)
        if t > time_ranges[-1][1]:
            return funs[-1](t)
        for i, r in enumerate(time_ranges):
            if r[0] <= t < r[1]:
                return funs[i](t)

    return out_fun
