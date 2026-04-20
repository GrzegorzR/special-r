"""Pygame-backed animation driver: update/draw a list of Drawables each frame."""
from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING

import pygame
from pygame.locals import *

from special_r.core.scene_config import SceneConfig

if TYPE_CHECKING:
    from special_r.core.protocol import Drawable


class Scene:
    # takes Rects, and animations parameters
    # outputs animation as gif, series of png or live in window
    def __init__(self, objects: list["Drawable"], img_size=(900, 800), bg_color=(255, 255, 255)):
        self.objects: list["Drawable"] = objects
        self.img_size = img_size
        self.bg_col = bg_color
        self.c = 0
        self.t = 0

    def update_rule(self, dt=0.1):
        pass

    def post_update_rule(self):
        pass

    def step(self, dt, surface):
        self.update_bg(surface)
        for r in self.objects:
            r.update(dt)
            r.draw(surface)
        self.post_update_rule()

    def run(self, config: SceneConfig):
        pygame.init()

        dt = config.dt if config.dt else 1. / config.fps
        save_range = config.save_range if config.save_range else (0, 100000)

        if config.output_dir:
            if not os.path.exists(config.output_dir):
                os.makedirs(config.output_dir)
                initial_num = 0
            else:
                initial_num = len(os.listdir(config.output_dir))
            screen = pygame.Surface(config.img_size)
        else:
            initial_num = 0
            screen = pygame.display.set_mode(config.img_size)

        unpin_n = 0
        while True:
            self.t += dt
            self.update_rule(dt)
            for event in pygame.event.get():
                if event.type == QUIT:
                    pygame.quit()
                    sys.exit()

            self.step(dt, screen)
            self.c += 1
            if self.c > save_range[1]:
                return
            if not self.c % 100:
                print(f'{self.c}/{save_range[1]}')
            if config.output_dir:
                if save_range[0] <= self.c <= save_range[1]:
                    pygame.image.save(
                        screen,
                        "{}/pym{}.png".format(config.output_dir, str(unpin_n + initial_num).zfill(4)),
                    )
                    unpin_n += 1
            else:
                pygame.display.update()

    def animate(self, dt=0, output_dir=None, fps=60, save_range=None):
        self.run(SceneConfig(
            dt=dt,
            fps=fps,
            img_size=self.img_size,
            bg_color=self.bg_col,
            output_dir=output_dir,
            save_range=save_range,
        ))

    def save_imgs(self, steps):

        pass

    def display(self):
        pass

    def update_bg(self, surface):
        surface.fill(self.bg_col)


class SceneBackground(Scene):
    def __init__(self, objects, background_img, img_size=1000):
        super().__init__(objects=objects, img_size=img_size)
        self.bg = pygame.image.load(background_img)

    def update_bg(self, surface):
        surface.blit(self.bg, (0, 0))
