import math
import random
from pygame.math import Vector2 as V2

from game import config
from game.input_state import InputState
from game.utils.mathx import clamp, wrap_pi


class Bot:
    def __init__(self, level="normal"):
        k = {"easy": (0.35, 4.0), "normal": (0.2, 6.0), "hard": (0.1, 8.0)}[level]
        self.reaction, self.mash_rate = k
        self.t = 0.0
        self.mash = 0.0
        self.target = V2()
        self.v_des = config.V_MAX
        self.place = False

    def read(self, h, w, dt):
        inp = InputState()
        if h.clinch:
            self.mash += dt * self.mash_rate * random.uniform(0.8, 1.2)
            if self.mash >= 1:
                self.mash -= 1
                inp.action_b = True
            return inp
        self.t -= dt
        if self.t <= 0:
            self.t = self.reaction * random.uniform(0.8, 1.2)
            self.decide(h, w)
        self.steer_to(h, inp)
        if self.place:
            inp.action_b = True
        return inp

    def decide(self, h, w):
        u = w.ulak
        enemy_kazan = w.kazan_of(1 - h.team)  # куда бьём
        own_kazan = w.kazan_of(h.team)
        self.place = False
        if h.carry:
            away = V2()
            for e in w.horses:
                if e.team != h.team:
                    d = h.pos - e.pos
                    dist = d.length()
                    if 0 < dist < 220:
                        away += d.normalize() * (1 - dist / 220)
            to = enemy_kazan.pos - h.pos
            dir_ = to.normalize() + away * 1.5 if to.length() > 0 else V2(1, 0)
            self.target = h.pos + dir_.normalize() * 300
            self.v_des = config.V_MAX
            self.place = to.length() <= config.KAZAN_R * 0.9
        elif h.role == "CHASE":
            holder = u.holder
            if holder and holder.team != h.team:
                dist = (holder.pos - h.pos).length()
                t = dist / max(abs(h.speed), 100)
                self.target = holder.pos + holder.vel * min(t, 1.0)
                self.v_des = config.V_MAX
            else:
                dist = (u.pos - h.pos).length()
                t = dist / max(abs(h.speed), 100)
                self.target = u.pos + u.vel * min(t, 1.2)
                # целимся чуть ЗА улак: проезжаем сквозь него на ходу (иначе бот встанет, а подбор требует скорость)
                ahead = self.target - h.pos
                if ahead.length() > 1:
                    self.target = self.target + ahead.normalize() * 70
                self.v_des = clamp(
                    dist * 1.4, 150, config.V_MAX
                )  # чтобы попасть в окно скорости подбора
        elif h.role == "SUPPORT":
            fwd = enemy_kazan.pos - u.pos
            fwd = fwd.normalize() if fwd.length() > 0 else V2(1, 0)
            side = V2(-fwd.y, fwd.x) * (120 if id(h) % 2 else -120)
            self.target = u.pos + fwd * 250 + side
            self.v_des = clamp((self.target - h.pos).length() * 1.2, 0, config.V_MAX)
        else:  # DEFEND
            self.target = u.pos.lerp(own_kazan.pos, 0.55)
            self.v_des = clamp(
                (self.target - h.pos).length() * 1.2, 0, config.V_MAX * 0.8
            )

    def steer_to(self, h, inp):
        d = self.target - h.pos
        if d.length() < 30:
            inp.brake = 0.5
            return
        ang = wrap_pi(math.atan2(d.y, d.x) - h.heading)
        inp.steer = clamp(ang / (math.pi / 4), -1, 1)
        v_des = self.v_des
        # цель внутри «круга разворота» -> не кружить, а сбросить скорость и довернуть
        dist = d.length()
        if dist < 280:
            if abs(ang) > 0.5:
                v_des = min(v_des, 50.0)
            else:
                v_des = min(v_des, 115.0 if dist < 200 else v_des)
        err = v_des - h.speed
        inp.throttle = clamp(err / 80, 0, 1) if abs(ang) < math.radians(70) else 0.25
        inp.brake = clamp(-err / 150, 0, 1)
