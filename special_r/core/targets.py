"""Render targets for `Scene.run`: decide where each frame goes."""
from __future__ import annotations

import os

import pygame


class RenderTarget:
    def setup(self, img_size: tuple[int, int]) -> pygame.Surface:
        raise NotImplementedError

    def present(self, surface: pygame.Surface, frame_index: int) -> None:
        raise NotImplementedError


class WindowTarget(RenderTarget):
    """Live pygame window; frames pushed via `pygame.display.update()`."""

    def setup(self, img_size):
        return pygame.display.set_mode(img_size)

    def present(self, surface, frame_index):
        pygame.display.update()


class OffscreenTarget(RenderTarget):
    """Off-screen surface; frames written as pymNNNN.png under `output_dir`.

    `save_range` gates which frame indices get saved. If `output_dir`
    already contains files, new frames are numbered past them so two
    consecutive runs don't clobber each other.
    """

    def __init__(self, output_dir: str, save_range: tuple[int, int]):
        self.output_dir = output_dir
        self.save_range = save_range
        self.initial_num = 0
        self.saved = 0

    def setup(self, img_size):
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            self.initial_num = 0
        else:
            self.initial_num = len(os.listdir(self.output_dir))
        return pygame.Surface(img_size)

    def present(self, surface, frame_index):
        lo, hi = self.save_range
        if lo <= frame_index <= hi:
            pygame.image.save(
                surface,
                "{}/pym{}.png".format(
                    self.output_dir, str(self.saved + self.initial_num).zfill(4)
                ),
            )
            self.saved += 1


class FrameTarget(RenderTarget):
    """In-memory frame capture for tests. Frames are copied pygame.Surfaces."""

    def __init__(self):
        self.frames: list[pygame.Surface] = []

    def setup(self, img_size):
        return pygame.Surface(img_size)

    def present(self, surface, frame_index):
        self.frames.append(surface.copy())
