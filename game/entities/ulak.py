import math
from pygame.math import Vector2 as V2

from game import config

class Ulak:
    def __init__(self):
        self.pos = V2(config.FIELD.center)
        self.vel = V2()
        self.z = 0.0
        self.vz = 0.0
        self.holder = None
        self.state = "GROUND"
        self.idle = 0.0

    def reset(self):
        self.pos = V2(config.FIELD.center)
        self.vel = V2()
        self.z = self.vz = 0.0
        self.holder = None
        self.state = "GROUND"
        self.idle = 0.0

    def update(self, dt):
        if self.holder:
            h = self.holder
            self.pos = h.pos + h.forward().rotate_rad(0.44) * (h.r + 8)
            self.vel = V2(h.vel)
            self.z = self.vz = 0.0
            self.state = "CARRIED"
            return
        if self.z > 0 or self.vz != 0:
            self.vz -= config.GRAVITY * dt
            self.z += self.vz * dt
            if self.z <= 0:
                self.z = 0.0
                self.vz = 0.0 if abs(self.vz) < 60 else -self.vz * 0.35
        else:
            self.vel *= math.exp(-config.ULAK_FRICTION * dt)
            if self.vel.length() < 6:
                self.vel.update(0, 0)
        self.pos += self.vel * dt
        r = config.ULAK_R
        if self.pos.x < r:
            self.pos.x, self.vel.x = r, abs(self.vel.x) * 0.6
        if self.pos.x > config.FIELD.w - r:
            self.pos.x, self.vel.x = config.FIELD.w - r, -abs(self.vel.x) * 0.6
        if self.pos.y < r:
            self.pos.y, self.vel.y = r, abs(self.vel.y) * 0.6
        if self.pos.y > config.FIELD.h - r:
            self.pos.y, self.vel.y = config.FIELD.h - r, -abs(self.vel.y) * 0.6
        self.state = "GROUND" if self.z == 0 and self.vz == 0 else "THROWN"

        # застрял у стенки — вернуть в центр
        near_wall = (min(self.pos.x, config.FIELD.w - self.pos.x) < 70
                     or min(self.pos.y, config.FIELD.h - self.pos.y) < 70)
        if self.state == "GROUND" and self.vel.length() == 0 and near_wall:
            self.idle += dt
            if self.idle > 4.0:
                self.reset()
        else:
            self.idle = 0.0


class Kazan:
    def __init__(self, pos, owner_team):
        self.pos = V2(pos)
        self.owner = owner_team     # команда, которая этот казан защищает
