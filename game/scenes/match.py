import math
import random
from pygame.math import Vector2 as V2

from game import config
from game.controllers.bot import Bot
from game.entities.horse import Horse
from game.entities.kazan import Kazan
from game.entities.ulak import Ulak
from game.systems.clinch import Clinch
from game.utils.mathx import clamp, lerp
from game.input_state import InputState

class World:
    def __init__(self, n=3, demo=False, level="normal"):
        self.n = n
        self.demo = demo
        self.level = level
        self.reset_match()

    def kazan_of(self, owner):
        return self.kazans[owner]

    def reset_match(self):
        self.ulak = Ulak()
        self.kazans = [Kazan((260, config.FIELD.h / 2), 0), Kazan((config.FIELD.w - 260, config.FIELD.h / 2), 1)]
        self.score = [0, 0]
        self.time_left = config.MATCH_TIME
        self.state = "KICKOFF"
        self.timer = 3.0
        self.clinches = []
        self.role_t = 0.0
        self.message = ""
        self.horses = []
        xs = {3: [0.40, 0.30, 0.30], 4: [0.42, 0.32, 0.32, 0.22]}[self.n]
        ys = {3: [0.5, 0.33, 0.67], 4: [0.5, 0.3, 0.7, 0.5]}[self.n]
        for team in (0, 1):
            for x, y in zip(xs, ys):
                px = config.FIELD.w * (x if team == 0 else 1 - x)
                self.horses.append(Horse((px, config.FIELD.h * y), 0.0 if team == 0 else math.pi,
                                         team, Bot(self.level)))
        self.player = None if self.demo else self.horses[0]
        self.place_formation()

    def place_formation(self):
        xs = {3: [0.40, 0.30, 0.30], 4: [0.42, 0.32, 0.32, 0.22]}[self.n]
        ys = {3: [0.5, 0.33, 0.67], 4: [0.5, 0.3, 0.7, 0.5]}[self.n]
        i = 0
        for h in self.horses:
            k = i % self.n
            px = config.FIELD.w * (xs[k] if h.team == 0 else 1 - xs[k])
            h.pos = V2(px, config.FIELD.h * ys[k])
            h.vel = V2()
            h.speed = 0.0
            h.heading = 0.0 if h.team == 0 else math.pi
            h.stamina = 100.0
            h.carry = None
            h.clinch = None
            h.stun = 0.0
            h.charge = 0.0
            h.clinch_cd = 0.0
            i += 1
        self.clinches.clear()
        self.ulak.reset()

    # ---- улак: владение
    def set_holder(self, h):
        u = self.ulak
        if u.holder:
            u.holder.carry = None
        u.holder = h
        h.carry = u
        h.charge = 0.0
        u.state = "CARRIED"

    def drop_ulak(self, speed=100.0):
        u = self.ulak
        if u.holder:
            h = u.holder
            h.carry = None
            h.pickup_lock = 0.5
            u.holder = None
            u.vel = V2(1, 0).rotate(random.uniform(0, 360)) * speed
            u.state = "GROUND"

    def can_pickup(self, h):
        u = self.ulak
        if u.holder or h.carry or h.pickup_lock > 0 or h.clinch or u.z > 20:
            return False
        d = u.pos - h.pos
        dist = d.length()
        if dist > h.r + config.ULAK_R + config.PICKUP_REACH or dist == 0:
            return False
        if not (config.PICKUP_V_MIN <= h.vel.length() <= config.PICKUP_V_MAX):
            return False
        if h.forward().dot(d / dist) < config.PICKUP_CONE:
            return False
        return (u.vel - h.vel).length() < 350

    def pass_ulak(self, h):
        u = self.ulak
        h.carry = None
        u.holder = None
        h.pickup_lock = 0.25
        u.vel = h.forward() * config.PASS_SPEED + h.vel * 0.5
        u.state = "THROWN"

    def throw_ulak(self, h):
        u = self.ulak
        c = h.charge
        h.carry = None
        u.holder = None
        h.pickup_lock = 0.3
        u.vel = h.forward() * lerp(config.THROW_MIN, config.THROW_MAX, c) + h.vel * 0.5
        u.z, u.vz = 1.0, lerp(config.THROW_V_MIN, config.THROW_V_MAX, c)
        u.state = "THROWN"
        h.charge = 0.0

    # ---- правила
    def goal(self, scoring_team):
        self.score[scoring_team] += 1
        self.state = "GOAL_PAUSE"
        self.timer = 2.5
        self.message = "ГОЛ!  " + ("синие" if scoring_team == 0 else "красные")
        self.ulak.reset()
        for h in self.horses:
            h.carry = None

    def check_goal(self):
        u = self.ulak
        for k in self.kazans:
            if u.holder is None and u.z <= 60 and (u.pos - k.pos).length() <= config.GOAL_R:
                self.goal(1 - k.owner)
                return

    # ---- роли ботов
    def assign_roles(self):
        for team in (0, 1):
            mates = [h for h in self.horses if h.team == team and h is not self.player]
            mates.sort(key=lambda h: (h.pos - self.ulak.pos).length())
            ally_has = self.ulak.holder and self.ulak.holder.team == team
            for i, h in enumerate(mates):
                if ally_has:
                    h.role = "SUPPORT" if i < 2 else "DEFEND"
                else:
                    h.role = "CHASE" if i == 0 else "SUPPORT" if i == 1 else "DEFEND"

    # ---- коллизии
    def collide(self):
        hs = self.horses
        for i in range(len(hs)):
            for j in range(i + 1, len(hs)):
                a, b = hs[i], hs[j]
                d = b.pos - a.pos
                dist = d.length()
                overlap = a.r + b.r - dist
                if overlap <= 0:
                    continue
                n = d / dist if dist > 1e-6 else V2(1, 0).rotate(random.uniform(0, 360))
                wa, wb = b.mass / (a.mass + b.mass), a.mass / (a.mass + b.mass)
                a.pos -= n * overlap * wa
                b.pos += n * overlap * wb
                closing = (a.vel - b.vel).dot(n)
                if closing > 0 and not (a.clinch or b.clinch):
                    a.vel -= n * closing * 0.6 * wa
                    b.vel += n * closing * 0.6 * wb
                    if closing > config.HIT_V and a.team != b.team:     # удар на скорости
                        victim = a.carry and a or b.carry and b or None
                        if victim and random.random() < clamp((closing - config.HIT_V) / 300, 0, 1):
                            self.drop_ulak(200)

    def try_clinches(self):
        hs = self.horses
        for i in range(len(hs)):
            for j in range(i + 1, len(hs)):
                a, b = hs[i], hs[j]
                if a.team == b.team or a.clinch or b.clinch or a.clinch_cd or b.clinch_cd:
                    continue
                if not (a.carry or b.carry):
                    continue
                d = b.pos - a.pos
                dist = d.length()
                if dist == 0 or dist > a.r + b.r + 6:
                    continue
                if (a.vel - b.vel).length() >= 280:
                    continue
                n = d / dist
                if a.forward().dot(n) > 0.3 or b.forward().dot(-n) > 0.3:
                    self.clinches.append(Clinch(a, b))

    # ---- главный шаг физики
    def update(self, dt, player_inp):
        playing = self.state == "PLAYING"
        self.role_t -= dt
        if self.role_t <= 0:
            self.role_t = 0.3
            self.assign_roles()

        for h in self.horses:
            if not playing:
                h.inp = InputState()
            elif h is self.player:
                h.inp = player_inp
            else:
                h.inp = h.bot.read(h, self, dt)

        if playing:
            for c in list(self.clinches):
                c.update(dt, self)
            for h in self.horses:
                if h.clinch:
                    continue
                inp = h.inp
                edge_b = inp.action_b and not h.prev_b
                if h.carry:
                    kz = self.kazan_of(1 - h.team)
                    if edge_b:
                        if (h.pos - kz.pos).length() <= config.KAZAN_R:
                            self.goal(h.team)
                            break
                        self.pass_ulak(h)
                    elif inp.action_a:
                        h.charge = min(1.0, h.charge + dt / config.CHARGE_TIME)
                    elif h.charge > 0:
                        self.throw_ulak(h)
                else:
                    h.charge = 0.0
            for h in self.horses:
                if self.can_pickup(h):
                    self.set_holder(h)
                    break

        for h in self.horses:
            h.update(dt, h.inp)
        self.collide()
        if playing:
            self.try_clinches()
        self.ulak.update(dt)
        for h in self.horses:
            h.prev_a, h.prev_b = h.inp.action_a, h.inp.action_b

        # состояния матча
        if self.state == "KICKOFF":
            self.timer -= dt
            if self.timer <= 0:
                self.state = "PLAYING"
                self.message = ""
        elif self.state == "PLAYING":
            self.time_left -= dt
            self.check_goal()
            if self.time_left <= 0:
                self.time_left = 0
                self.state = "FINISHED"
                s = self.score
                self.message = ("Победа синих!" if s[0] > s[1] else
                                "Победа красных!" if s[1] > s[0] else "Ничья!") + "  (R — реванш)"
        elif self.state == "GOAL_PAUSE":
            self.timer -= dt
            if self.timer <= 0:
                self.place_formation()
                self.state = "KICKOFF"
                self.timer = 3.0
                self.message = ""
