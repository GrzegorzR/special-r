"""Recursive rhombus fractal: a central rhombus decomposed into sub-shapes."""
from __future__ import annotations

from math import pi

import numpy as np

from special_r.geometry.math import line_intersection
from special_r.geometry.rhombus import Rhombus
from special_r.geometry.shapes import Shape, Triangle
from special_r.utils.callable_objects import CallableNumerical as CN


class RhombusFractal:
    def __init__(self, x, y, p_fun, q_fun, colorset, debug=False):
        self.x, self.y = x, y
        self.p_fun, self.q_fun = p_fun, q_fun
        self.p, self.q = p_fun(0.), q_fun(0.)
        self.t = 0
        self.colorset = colorset
        self.scale_time_fun = None
        self.scale_size_fun = None
        self.translations_fun = None
        self.debug = debug
        self.objects = []

    def get_objects_down(self):
        p, q = self.p, self.q
        small_q = p / 2.
        small_p = (p * p) / (2. * q)
        x_1, y_1 = self.x, self.y + p / 4.
        x_2, y_2 = self.x, self.y - p / 4.
        x_3, y_3 = self.x + p / 4., self.y
        x_4, y_4 = self.x - p / 4., self.y

        r_1 = HorRhombusFractal(x_1, y_1, CN(small_p), CN(small_q), self.colorset)
        r_2 = HorRhombusFractal(x_2, y_2, CN(small_p), CN(small_q), self.colorset)
        r_3 = RhombusFractal(x_3, y_3, CN(small_p), CN(small_q), self.colorset)
        r_4 = RhombusFractal(x_4, y_4, CN(small_p), CN(small_q), self.colorset)

        return [r_1, r_2, r_3, r_4]

    def size(self):
        points = np.concatenate([o.ver_points_arr for o in self.objects])
        max_val = np.max(points, axis=0)
        min_val = np.min(points, axis=0)
        return (max_val[0] - min_val[0]) * (max_val[1] - min_val[1])

    def center(self):
        points = np.concatenate([o.ver_points_arr for o in self.objects])
        max_val = np.max(points, axis=0)
        min_val = np.min(points, axis=0)
        x_center = (max_val[0] + min_val[0]) / 2.
        y_center = (max_val[1] + min_val[1]) / 2.
        return x_center, y_center

    def rotate_self(self, angle):
        x, y = self.center()
        for o in self.objects:
            o.rotate(angle, (x, y))

    def update(self, ts):
        ts = float(ts)
        self.t += ts
        self.p = self.p_fun(self.t)
        self.q = self.q_fun(self.t)
        self.update_objects()

    def scale_self(self, v):
        for o in self.objects:
            o.scale_self(v)

    def scale_time(self):
        if self.scale_time_fun:
            s_v, s_p = self.scale_time_fun(self.t)
            if s_p is None:
                s_p = self.center()
            for o in self.objects:
                o.scale(s_v, s_v, s_p[0], s_p[1])

    def update_objects(self):
        self.objects = []
        if self.debug:
            x, y, p, q = self.x, self.y, self.p, self.q
            self.objects.append(Rhombus(x, y, p, q, self.colorset[2]))
        else:
            self.update_rhombuses()
            self.update_trapezoides()
            self.update_triangles()

        if self.translations_fun:
            dx, dy = self.translations_fun(self.t)
            for o in self.objects:
                o.translation(dx, dy)
        self.scale_time()

        if self.scale_size_fun:
            scale_v = self.scale_size_fun(self.size())
            for o in self.objects:
                o.scale_self(scale_v)

    def update_rhombuses(self):
        x, y, p, q = self.x, self.y, self.p, self.q
        self.objects.append(Rhombus(x, y, p, q, self.colorset[4]))
        self.objects.append(Rhombus(x - (p / 4.), y, (p / 2.) * (p / q), p / 2., self.colorset[1]))
        self.objects.append(Rhombus(x, y + (p / 4.), p / 2., (p / 2.) * (p / q), self.colorset[1]))
        self.objects.append(Rhombus(x, y - (p / 4.), p / 2., (p / 2.) * (p / q), self.colorset[1]))
        self.objects.append(Rhombus(x + (p / 4.), y, (p / 2.) * (p / q), p / 2, self.colorset[1]))

    def update_trapezoides(self):
        x, y = self.x, self.y
        A, B, C, D = tuple(self.objects[0].ver_points_arr)
        line_1 = ((x, y), (self.objects[3].ver_points_arr[1] + self.objects[4].ver_points_arr[2]) / 2)
        line_2 = ((x, y), (self.objects[2].ver_points_arr[1] + self.objects[4].ver_points_arr[0]) / 2)
        line_AB = (A, B)
        line_CB = (C, B)
        line_DA = (D, A)
        line_DC = (D, C)

        x_t1, y_t1 = line_intersection(line_1, line_CB)
        x_t2, y_t2 = line_intersection(line_1, line_DA)
        x_t3, y_t3 = line_intersection(line_2, line_AB)
        x_t4, y_t4 = line_intersection(line_2, line_DC)

        trapezoid_1 = np.array([[x, y], self.objects[3].ver_points_arr[1], [x_t1, y_t1],
                                self.objects[4].ver_points_arr[2]])
        trapezoid_2 = np.array([[x, y], self.objects[1].ver_points_arr[0], [x_t2, y_t2],
                                self.objects[2].ver_points_arr[3]])
        trapezoid_3 = np.array([[x, y], self.objects[2].ver_points_arr[1], [x_t3, y_t3],
                                self.objects[4].ver_points_arr[0]])
        trapezoid_4 = np.array([[x, y], self.objects[3].ver_points_arr[3], [x_t4, y_t4],
                                self.objects[1].ver_points_arr[2]])

        self.objects.append(Shape(trapezoid_3))
        self.objects.append(Shape(trapezoid_4))
        self.objects.append(Shape(trapezoid_1))
        self.objects.append(Shape(trapezoid_2))

    def update_triangles(self):
        t1 = Triangle(self.objects[0].ver_points_arr[3],
                      self.objects[6].ver_points_arr[2],
                      self.objects[1].ver_points_arr[2],
                      color=self.colorset[2])
        t2 = Triangle(self.objects[0].ver_points_arr[3],
                      self.objects[8].ver_points_arr[2],
                      self.objects[1].ver_points_arr[0],
                      color=self.colorset[2])
        t3 = Triangle(self.objects[0].ver_points_arr[1],
                      self.objects[5].ver_points_arr[2],
                      self.objects[5].ver_points_arr[3],
                      color=self.colorset[2])
        t4 = Triangle(self.objects[0].ver_points_arr[1],
                      self.objects[7].ver_points_arr[2],
                      self.objects[7].ver_points_arr[3],
                      color=self.colorset[2])
        self.objects += [t1, t2, t3, t4]

    def draw(self, surface):
        for o in self.objects:
            o.draw(surface)

    def scale_f_size(self, size):
        return


class HorRhombusFractal(RhombusFractal):
    def __init__(self, x, y, p_fun, q_fun, colorset):
        super().__init__(x, y, p_fun, q_fun, colorset)

    def update(self, ts):
        super().update(ts)
        self.rotate_self(pi / 2.)
