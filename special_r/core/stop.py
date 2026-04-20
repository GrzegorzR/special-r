"""Stop conditions for `Scene.run`: decide when the loop terminates."""
from __future__ import annotations

from typing import Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from special_r.Scene import Scene


class StopCondition:
    def should_stop(self, scene: "Scene") -> bool:
        raise NotImplementedError


class FrameBudget(StopCondition):
    """Stop once `scene.c > max_frames`."""

    def __init__(self, max_frames: int):
        self.max_frames = max_frames

    def should_stop(self, scene):
        return scene.c > self.max_frames


class Duration(StopCondition):
    """Stop once `scene.t > seconds`."""

    def __init__(self, seconds: float):
        self.seconds = seconds

    def should_stop(self, scene):
        return scene.t > self.seconds


class Predicate(StopCondition):
    """Stop when `fn(scene)` first returns truthy."""

    def __init__(self, fn: Callable[["Scene"], bool]):
        self.fn = fn

    def should_stop(self, scene):
        return bool(self.fn(scene))
