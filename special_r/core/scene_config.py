"""Configuration for `Scene.run` — the split-out driver loop."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SceneConfig:
    dt: float = 0.0
    fps: int = 60
    img_size: tuple[int, int] = (900, 800)
    bg_color: tuple[int, int, int] = (255, 255, 255)
    output_dir: str | None = None
    save_range: tuple[int, int] | None = None
    fullscreen: bool = False
