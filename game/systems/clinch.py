import random
from pygame.math import Vector2 as V2

from game import config

PRESS_POWER = config.PRESS_POWER
CLINCH_DECAY = config.CLINCH_DECAY
CLINCH_MAX = config.CLINCH_MAX
CLINCH_COOLDOWN = config.CLINCH_COOLDOWN

class Clinch:
    def __init__(self, a, b):
        self.a, self.b = a, b
        self.progress = 0.0         # >0 в пользу a, <0 в пользу b
        self.t = 0.0
        a.clinch = b.clinch = self

    def update(self, dt, world):
        self.t += dt
        for h, sign in ((self.a, 1), (self.b, -1)):
            if h.inp.action_b and not h.prev_b:
                self.progress += sign * PRESS_POWER * (0.6 + 0.4 * h.stamina / 100)
                h.stamina = max(0.0, h.stamina - 1.2)
        self.progress -= self.progress * CLINCH_DECAY * dt
        if abs(self.progress) >= 1:
            self.end(world, self.a if self.progress > 0 else self.b)
        elif self.t >= CLINCH_MAX:
            self.end(world, None)

    def end(self, world, winner):
        a, b = self.a, self.b
        a.clinch = b.clinch = None
        a.clinch_cd = b.clinch_cd = CLINCH_COOLDOWN
        if winner:
            loser = b if winner is a else a
            loser.stun = 0.6
            n = loser.pos - winner.pos
            n = n.normalize() if n.length() > 0 else V2(1, 0)
            loser.vel += n * 220
            if loser.carry:
                world.set_holder(winner)
        else:
            if a.carry or b.carry:
                world.drop_ulak(random.uniform(60, 160))
        world.clinches.remove(self)