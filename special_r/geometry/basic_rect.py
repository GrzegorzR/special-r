"""Physics-backed rectangle geometry: BasicRect → PinRect → LoopRect.

Reads end-to-end as one file. `BasicRect` owns translation and rotation
around a pivot (`xp`, `yp`); `PinRect` adds a pin/unpin toggle with
simple gravity; `LoopRect` drives `PinRect` toward a target rotation
and auto-toggles the pin when it arrives.
"""
from __future__ import annotations

import math

import numpy as np
import pygame
import pygame.gfxdraw

BLUE = (0, 0, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)


class BasicRect:
    def __init__(self, x, y, w, h, *, xp=0, yp=0, r=0., vr=0., color=(0, 0, 255)):
        self.center = np.array([x, y])
        if not xp and not yp:
            self.xp, self.yp = x, y
        else:
            self.xp, self.yp = xp, yp
        self.xo, self.yo = x - xp, yp - y
        self.points_to_print = []
        self.vr = vr
        self.ar = 0
        self.r = r
        self.l = h / 2. + abs(y - yp)
        self.v = np.array([0, 0])
        self.rotation_fraction = 1
        self.w, self.h = w, h
        self.a = np.array([0, 0])
        self.color = pygame.Color(color)
        self.gravity_dir = 1
        self.diagonal_len = math.sqrt((w * w) + (h * h))

        self.ver_points_mat = np.array(
            [[w / 2., h / 2.], [w / 2., -h / 2.], [-w / 2., -h / 2.], [-w / 2., h / 2.]]
        )
        self.piv_points_mat = np.array([[self.xo, self.yo], [self.xo, -self.yo], [0, 0]])
        self.update_positions_arrays()

        rot_matrix = self.get_rotation_matrix(r)

        points_tmp = np.pad(self.ver_points_arr, ((0, 0), (0, 1)), constant_values=1)
        self.ver_points_arr = np.dot(rot_matrix, points_tmp.T)[:2, :].T

        points_tmp = np.pad(self.piv_points_arr, ((0, 0), (0, 1)), constant_values=1)
        self.piv_points_arr = np.dot(rot_matrix, points_tmp.T)[:2, :].T

    def update_positions_arrays(self):
        self.ver_points_arr = np.tile(self.center, [4, 1]) + self.ver_points_mat
        self.piv_points_arr = np.round(self.center + self.piv_points_mat)

    def get_rotation_matrix(self, r):
        r00, r01, r10, r11 = math.cos(r), math.sin(r), -math.sin(r), math.cos(r)
        rot_matrix = np.array([
            [r00, r01, self.xp - (r00 * self.xp) - (r01 * self.yp)],
            [r10, r11, self.yp - (r10 * self.xp) - (r11 * self.yp)],
            [0, 0, 1],
        ])
        return rot_matrix

    def update_position(self, ts):
        ts = float(ts)
        self.v = self.v + (self.a * float(ts) * self.gravity_dir)
        ds = self.v * ts
        self.center += ds
        self.ver_points_arr += ds
        self.piv_points_arr += ds

    def update_rotation(self, ts):
        self.vr += self.ar * ts
        self.vr *= self.rotation_fraction
        dr = round(self.vr * ts, 5)
        self.r += dr
        self.points_to_print.append([self.piv_points_arr[0][0], self.piv_points_arr[0][1]])

        rot_matrix = self.get_rotation_matrix(dr)
        points_tmp = np.pad(self.ver_points_arr, ((0, 0), (0, 1)), constant_values=1)
        self.ver_points_arr = np.dot(rot_matrix, points_tmp.T)[:2, :].T

        points_tmp = np.pad(self.piv_points_arr, ((0, 0), (0, 1)), constant_values=1)
        self.piv_points_arr = np.dot(rot_matrix, points_tmp.T)[:2, :].T

        self.center = np.array([self.piv_points_arr[2][0], self.piv_points_arr[2][1]])

    def update(self, ts):
        ts = float(ts)
        self.update_position(ts)
        self.update_rotation(ts)

    def draw(self, surface):
        if self.color:
            pygame.gfxdraw.filled_polygon(surface, self.ver_points_arr.astype(int), self.color)
            pygame.gfxdraw.aapolygon(surface, self.ver_points_arr.astype(int), self.color)


class PinRect(BasicRect):
    def __init__(self, x, y, w, h, *, xp=0, yp=0, r=0, vr=0.05, color=(0, 0, 255)):
        super().__init__(x, y, w, h, xp=xp, yp=yp, r=r, vr=vr, color=color)
        self.pinned = True

    def draw(self, surface):
        super().draw(surface)

    def update_rotation(self, ts):
        if not self.pinned:
            self.xp, self.yp = self.center[0], self.center[1]

        super().update_rotation(ts)

        if self.pinned:
            self.ar = -math.sin(self.r) * 0.01 * self.gravity_dir

    def unpin(self):
        self.v = -np.cross(
            np.array([0, 0, self.vr]),
            np.array([self.center[0] - self.xp, self.center[1] - self.yp, 0]),
        )[:2] * 1
        self.ar = 0
        self.xp, self.yp = self.center[0], self.center[1]
        self.a = np.array([0., 0.1])
        self.pinned = False
        self.rotation_fraction = 1

    def pin(self):
        self.pinned = True
        self.v = np.array([0., 0.])
        self.a = np.array([0., 0.])
        self.xp, self.yp = self.piv_points_arr[0][0], self.piv_points_arr[0][1]
        self.rotation_fraction = 1.


class LoopRect(PinRect):
    def __init__(self, x, y, w, h, *, xp=0, yp=0, r=0., target_r=0., color=(0, 55, 255)):
        super().__init__(x, y, w, h, xp=xp, yp=yp, r=r, color=color)
        self.target_r = target_r
        self.updates_since_state_change = 0

    def update(self, ts):
        super().update(ts)
        self.updates_since_state_change += 1
        tmp_s = math.sin(self.r)
        tmp_c = math.cos(self.r)
        if self.pinned:
            target_s = math.sin(self.target_r)
            target_c = math.cos(self.target_r)
        else:
            target_s = math.sin(self.target_r + math.pi)
            target_c = math.cos(self.target_r + math.pi)
        if (
            math.isclose(target_s, tmp_s, abs_tol=0.1)
            and math.isclose(target_c, tmp_c, abs_tol=0.1)
            and self.updates_since_state_change > 50
        ):
            if self.pinned:
                self.unpin()
            else:
                self.pin()
                self.gravity_dir *= -1.
                self.target_r += math.pi
            self.updates_since_state_change = 0
