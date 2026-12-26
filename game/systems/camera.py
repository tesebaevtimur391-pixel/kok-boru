import math
import pygame
from pygame.math import Vector2 as V2

from game import config
from game.utils.mathx import clamp


class Camera:
    def __init__(self):
        self.pos = V2(config.FIELD.center)

    def update(self, dt, focus, vel):
        target = focus + vel * 0.25
        self.pos += (target - self.pos) * (1 - math.exp(-6 * dt))
        hw, hh = config.WINDOW[0] / 2, config.WINDOW[1] / 2
        self.pos.x = clamp(self.pos.x, hw, config.FIELD.w - hw)
        self.pos.y = clamp(self.pos.y, hh, config.FIELD.h - hh)

    def tr(self, p):
        return (
            int(p.x - self.pos.x + config.WINDOW[0] / 2),
            int(p.y - self.pos.y + config.WINDOW[1] / 2),
        )


def draw_world(screen, cam, w, fonts, debug):
    screen.fill((52, 132, 64))
    off = V2(config.WINDOW[0] / 2, config.WINDOW[1] / 2) - cam.pos
    # полосы травы
    for x in range(0, config.FIELD.w, 200):
        if (x // 200) % 2 == 0:
            pygame.draw.rect(
                screen, (58, 140, 70), (x + off.x, off.y, 200, config.FIELD.h)
            )
    pygame.draw.rect(
        screen, (240, 240, 240), (off.x, off.y, config.FIELD.w, config.FIELD.h), 6
    )
    pygame.draw.line(
        screen,
        (240, 240, 240),
        cam.tr(V2(config.FIELD.w / 2, 0)),
        cam.tr(V2(config.FIELD.w / 2, config.FIELD.h)),
        3,
    )
    pygame.draw.circle(screen, (240, 240, 240), cam.tr(V2(config.FIELD.center)), 160, 3)
    for k in w.kazans:
        c = cam.tr(k.pos)
        pygame.draw.circle(screen, (40, 40, 40), c, config.KAZAN_R)
        pygame.draw.circle(screen, config.TEAM_COLORS[k.owner], c, config.KAZAN_R, 8)
        pygame.draw.circle(screen, (20, 20, 20), c, int(config.GOAL_R))

    # улак (тень + тело)
    u = w.ulak
    up = cam.tr(u.pos)
    pygame.draw.ellipse(screen, (30, 80, 40), (up[0] - 16, up[1] - 8, 32, 16))
    pygame.draw.circle(
        screen, (140, 100, 60), (up[0], up[1] - int(u.z * 0.5)), config.ULAK_R
    )
    pygame.draw.circle(
        screen, (90, 60, 30), (up[0], up[1] - int(u.z * 0.5)), config.ULAK_R, 3
    )

    # кони
    for h in w.horses:
        p = cam.tr(h.pos)
        pygame.draw.circle(screen, config.TEAM_COLORS[h.team], p, h.r)
        pygame.draw.circle(screen, (15, 15, 15), p, h.r, 3)
        tip = cam.tr(h.pos + h.forward() * (h.r + 6))
        pygame.draw.line(screen, (255, 255, 255), p, tip, 4)
        if h is w.player:
            pygame.draw.circle(screen, (255, 235, 0), p, h.r + 7, 3)
        # стамина
        bar = pygame.Rect(p[0] - 24, p[1] - h.r - 16, 48, 6)
        pygame.draw.rect(screen, (30, 30, 30), bar)
        pygame.draw.rect(
            screen,
            (90, 220, 90) if h.stamina > 30 else (230, 90, 60),
            (bar.x, bar.y, int(bar.w * h.stamina / 100), bar.h),
        )
        if h.charge > 0:
            pygame.draw.rect(
                screen, (250, 200, 40), (bar.x, bar.y - 8, int(bar.w * h.charge), 5)
            )
        if debug:
            pygame.draw.line(screen, (0, 255, 0), p, cam.tr(h.pos + h.vel * 0.5), 2)
            pygame.draw.circle(screen, (255, 0, 0), p, h.r, 1)
            screen.blit(
                fonts[0].render(f"{h.role} {int(h.speed)}", True, (255, 255, 255)),
                (p[0] - 20, p[1] + h.r + 4),
            )

    # клинч-шкалы
    for c in w.clinches:
        mid = cam.tr((c.a.pos + c.b.pos) / 2)
        r = pygame.Rect(mid[0] - 50, mid[1] - 60, 100, 10)
        pygame.draw.rect(screen, (30, 30, 30), r)
        pygame.draw.rect(
            screen,
            config.TEAM_COLORS[c.a.team],
            (r.x, r.y, 50 + int(50 * c.progress), 10),
        )
        pygame.draw.rect(screen, (255, 255, 255), r, 2)

    # HUD
    big, small = fonts[1], fonts[0]
    mm, ss = divmod(int(w.time_left), 60)
    txt = big.render(
        f"{w.score[0]} : {w.score[1]}      {mm:02d}:{ss:02d}", True, (255, 255, 255)
    )
    screen.blit(txt, (config.WINDOW[0] // 2 - txt.get_width() // 2, 10))
    if w.state == "KICKOFF":
        msg = str(max(1, math.ceil(w.timer)))
    else:
        msg = w.message
    if msg:
        t = fonts[2].render(msg, True, (255, 240, 120))
        screen.blit(
            t, (config.WINDOW[0] // 2 - t.get_width() // 2, config.WINDOW[1] // 2 - 110)
        )
    hint = small.render(
        "W/S газ-тормоз  A/D руль  Space замах-бросок  E пас/положить/клинч  F3 debug  R рестарт",
        True,
        (255, 255, 255),
    )
    screen.blit(hint, (10, config.WINDOW[1] - 24))
    if debug:
        lines = [
            f"FPS {int(fonts[3].get_fps())}",
            f"state {w.state}",
            f"ulak {u.state} z={u.z:.0f}",
        ]
        if w.player:
            p = w.player
            lines += [
                f"speed {p.speed:.0f}",
                f"R {p.turn_radius():.0f}",
                f"stamina {p.stamina:.0f}",
                f"heading {math.degrees(p.heading):.0f}",
            ]
        for i, s in enumerate(lines):
            screen.blit(small.render(s, True, (255, 255, 0)), (10, 10 + i * 18))
