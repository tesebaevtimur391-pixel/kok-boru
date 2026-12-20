import math
from pygame.math import Vector2 as V2

from game import config
from game.input_state import InputState
from game.utils.mathx import clamp, lerp, wrap_pi


class Horse:
    def __init__(self, pos, heading, team, bot):
        self.pos = V2(pos)
        self.vel = V2()
        self.heading = heading
        self.speed = 0.0
        self.r = config.HORSE_R
        self.mass = 1.0
        self.team = team
        self.bot = bot
        self.inp = InputState()
        self.prev_a = False
        self.prev_b = False
        self.stamina = 100.0
        self.regen_lock = 0.0
        self.stun = 0.0
        self.pickup_lock = 0.0
        self.clinch_cd = 0.0
        self.clinch = None
        self.carry = None
        self.charge = 0.0
        self.role = "-"

    def forward(self):
        return V2(math.cos(self.heading), math.sin(self.heading))

    def turn_radius(self):
        t = clamp(abs(self.speed) / config.V_MAX, 0.0, 1.0)
        r = config.R_MIN + (config.R_MAX - config.R_MIN) * t * t
        return r * (1.15 if self.carry else 1.0)

    def update(self, dt, inp):
        self.stun = max(0.0, self.stun - dt)
        self.pickup_lock = max(0.0, self.pickup_lock - dt)
        self.clinch_cd = max(0.0, self.clinch_cd - dt)
        self.regen_lock = max(0.0, self.regen_lock - dt)

        mult = 1.0
        if self.carry:
            mult *= config.CARRY_SPEED_MULT
        if self.charge > 0:
            mult *= 0.85
        if self.stun > 0:
            mult *= 0.5
        mult *= lerp(0.6, 1.0, clamp(self.stamina / 30.0, 0, 1))
        vmax = config.V_MAX * mult

        if self.clinch:
            throttle = brake = steer = 0.0
            self.speed *= math.exp(-4 * dt)
        else:
            throttle, brake, steer = inp.throttle, inp.brake, inp.steer
            if throttle > 0:
                self.speed += config.ACCEL * throttle * dt
            if brake > 0:
                self.speed -= config.BRAKE * brake * dt
        self.speed -= self.speed * config.DRAG * dt
        self.speed = max(self.speed, config.V_REVERSE)
        if self.speed > vmax:
            self.speed -= (self.speed - vmax) * min(1.0, 3 * dt)
        if throttle == 0 and abs(self.speed) < 8:
            self.speed = 0.0

        # стамина
        sprint = throttle > 0.9 and self.speed > 0.6 * config.V_MAX and not self.clinch
        if sprint:
            self.stamina -= 14 * dt
            self.regen_lock = 0.6
        elif self.regen_lock <= 0:
            self.stamina += (10 if self.speed < 0.5 * config.V_MAX else 3) * dt
        self.stamina = clamp(self.stamina, 0.0, 100.0)

        # поворот: omega = steer * v / R(v)
        omega = steer * self.speed / self.turn_radius()
        if abs(self.speed) < config.V_WALK:
            omega += steer * config.WALK_TURN * (1 - abs(self.speed) / config.V_WALK)
        self.heading = wrap_pi(self.heading + omega * dt)

        # инерция: вектор скорости догоняет направление носа
        target = self.forward() * self.speed
        self.vel = self.vel.lerp(target, 1 - math.exp(-config.GRIP * dt))
        self.pos += self.vel * dt

        # границы поля
        r, hit = self.r, False
        if self.pos.x < r:
            self.pos.x, self.vel.x, hit = r, abs(self.vel.x) * 0.35, True
        if self.pos.x > config.FIELD.w - r:
            self.pos.x, self.vel.x, hit = config.FIELD.w - r, -abs(self.vel.x) * 0.35, True
        if self.pos.y < r:
            self.pos.y, self.vel.y, hit = r, abs(self.vel.y) * 0.35, True
        if self.pos.y > config.FIELD.h - r:
            self.pos.y, self.vel.y, hit = config.FIELD.h - r, -abs(self.vel.y) * 0.35, True
        if hit:
            self.speed *= 0.5
