"""Shared structural types for scene objects."""
from __future__ import annotations

from typing import Protocol, runtime_checkable

import pygame


@runtime_checkable
class Drawable(Protocol):
    """Anything a `Scene` can run: it gets `update(dt)` then `draw(surface)`
    once per frame.
    """

    def update(self, dt: float) -> None: ...

    def draw(self, surface: pygame.Surface) -> None: ...
