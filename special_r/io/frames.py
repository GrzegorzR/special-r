"""Single-frame PNG export helper."""
from __future__ import annotations

import pygame


def write_frame(surface: pygame.Surface, directory: str, index: int,
                name: str = "pym") -> str:
    """Save `surface` as `{directory}/{name}{index:04d}.png`; return the path."""
    path = f"{directory}/{name}{index:04d}.png"
    pygame.image.save(surface, path)
    return path
