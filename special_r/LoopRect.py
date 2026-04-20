from math import isclose, sin, cos, pi
from special_r.PinRect import PinRect


class LoopRect(PinRect):
    def __init__(self, x, y, w, h, *, xp=0, yp=0, r=0., target_r=0., color=(0, 55, 255)):
        super().__init__(x, y, w, h, xp=xp, yp=yp, r=r, color=color)
        self.target_r = target_r

        self.updates_since_state_change = 0

    def update(self, ts):
        super(LoopRect, self).update(ts)
        self.updates_since_state_change += 1
        tmp_s = sin(self.r)
        tmp_c = cos(self.r)
        if self.pinned:
            target_s = sin(self.target_r)
            target_c = cos(self.target_r)
        else:
            target_s = sin(self.target_r + pi)
            target_c = cos(self.target_r + pi)
        if isclose(target_s, tmp_s, abs_tol=0.1) and \
           isclose(target_c, tmp_c, abs_tol=0.1) and \
           self.updates_since_state_change > 50:
            if self.pinned:
                self.unpin()
            else:
                self.pin()
                self.gravity_dir *= -1.
                self.target_r += pi

            self.updates_since_state_change = 0
