"""Generic polygon drawables: Shape, ShapeB (bordered), Triangle."""
from __future__ import annotations

import copy
import math

import numpy as np
import pygame
import pygame.gfxdraw


class Shape:
    def __init__(self, ver_points_arr, color=(100, 150, 150)):
        self.ver_points_arr = ver_points_arr
        self.color = color

    def update(self, ts):
        float(ts)

    def centroid(self):
        return np.average(self.ver_points_arr, axis=0)

    def rotate(self, angle, p):
        r00, r01, r10, r11 = math.cos(angle), math.sin(angle), -math.sin(angle), math.cos(angle)
        rot_matrix = np.array([
            [r00, r01, p[0] - (r00 * p[0]) - (r01 * p[1])],
            [r10, r11, p[1] - (r10 * p[0]) - (r11 * p[1])],
            [0, 0, 1],
        ])
        points_tmp = np.pad(self.ver_points_arr, ((0, 0), (0, 1)), constant_values=1)
        self.ver_points_arr = np.dot(rot_matrix, points_tmp.T)[:2, :].T

    def rotate_self(self, angle):
        self.rotate(angle, self.centroid())

    def translation(self, dx, dy):
        self.ver_points_arr += np.array([dx, dy])

    def scale(self, xs, ys, x, y):
        self.translation(-x, -y)
        scale_mat = np.array([[1, 0, 0], [0, float(ys), 0], [0, 0, 1]])
        points_tmp = np.pad(self.ver_points_arr, ((0, 0), (0, 1)), constant_values=1)
        self.ver_points_arr = np.dot(scale_mat, points_tmp.T)[:2, :].T
        scale_mat = np.array([[float(xs), 0, 0], [0, 1, 0], [0, 0, 1]])
        points_tmp = np.pad(self.ver_points_arr, ((0, 0), (0, 1)), constant_values=1)
        self.ver_points_arr = np.dot(scale_mat, points_tmp.T)[:2, :].T
        self.translation(x, y)

    def scale_self(self, s):
        xy = self.centroid()
        self.scale(s, s, xy[0], xy[1])

    def max_size(self):
        max_x, min_x = np.max(self.ver_points_arr[:, 0]), np.min(self.ver_points_arr[:, 0])
        max_y, min_y = np.max(self.ver_points_arr[:, 1]), np.min(self.ver_points_arr[:, 1])
        return (max_x - min_x) * (max_y - min_y)

    def draw(self, surface):
        if self.color is not None:
            self.ver_points_arr = self.ver_points_arr.astype(float)
            if self.max_size() > 50:
                pygame.gfxdraw.filled_polygon(
                    surface, self.ver_points_arr.astype(int), pygame.Color(self.color)
                )
                pygame.gfxdraw.aapolygon(
                    surface, self.ver_points_arr.astype(int), pygame.Color(self.color)
                )


class ShapeB:
    def __init__(self, shape, border_ratio, border_color):
        self.b_shape = copy.deepcopy(shape)
        self.b_shape.color = border_color
        self.shape = shape
        self.shape.scale_self(border_ratio)

    def draw(self, surface):
        self.b_shape.draw(surface)
        self.shape.draw(surface)

    def update(self, ts):
        pass


class Triangle(Shape):
    def __init__(self, a, b, c, color=(150, 150, 100)):
        super().__init__(np.array([a, b, c]), color)
