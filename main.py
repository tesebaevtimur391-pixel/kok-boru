import asyncio
import math
import sys
import pygame

from game.config import FPS, STEP, WINDOW
from game.controllers.player import read_player
from game.scenes.match import World
from game.systems.camera import Camera, draw_world


class TouchControls:
    def __init__(self, size):
        self.width, self.height = size
        self.radius = int(min(self.width, self.height) * 0.14)
        self.stick_center = (int(self.width * 0.12), int(self.height * 0.80))
        button_width = int(self.width * 0.13)
        button_height = int(self.height * 0.13)
        margin = int(min(self.width, self.height) * 0.04)
        gap = int(button_width * 0.10)
        buttons_x = self.width - margin - button_width
        buttons_y = self.height - margin - button_height
        self.buttons = {
            "action_a": pygame.Rect(buttons_x - button_width - gap, buttons_y, button_width, button_height),
            "action_b": pygame.Rect(buttons_x, buttons_y, button_width, button_height),
        }
        self.active = {}
        self.pulses = {"action_a": False, "action_b": False}

    def handle_event(self, event):
        if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            pointer = ("touch", event.finger_id)
            pos = (int(event.x * self.width), int(event.y * self.height))
            if event.type == pygame.FINGERDOWN:
                self._press(pointer, pos)
            elif event.type == pygame.FINGERMOTION:
                self._move(pointer, pos)
            else:
                self.active.pop(pointer, None)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._press(("mouse", 0), event.pos)
        elif event.type == pygame.MOUSEMOTION and ("mouse", 0) in self.active:
            self._move(("mouse", 0), event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.active.pop(("mouse", 0), None)

    def _press(self, pointer, pos):
        dx = pos[0] - self.stick_center[0]
        dy = pos[1] - self.stick_center[1]
        if dx * dx + dy * dy <= self.radius * self.radius:
            self.active[pointer] = ("stick", pos)
            return
        for action, rect in self.buttons.items():
            if rect.collidepoint(pos):
                self.active[pointer] = (action, pos)
                self.pulses[action] = True
                return

    def _move(self, pointer, pos):
        control = self.active.get(pointer)
        if control and control[0] == "stick":
            self.active[pointer] = ("stick", pos)

    def get_input(self):
        state = {"steer": 0.0, "throttle": 0.0, "brake": 0.0,
                 "action_a": False, "action_b": False}
        for control, pos in self.active.values():
            if control == "stick":
                dx = max(-self.radius, min(self.radius, pos[0] - self.stick_center[0]))
                dy = max(-self.radius, min(self.radius, pos[1] - self.stick_center[1]))
                state["steer"] = dx / self.radius
                state["throttle"] = max(0.0, -dy / self.radius)
                state["brake"] = max(0.0, dy / self.radius)
            else:
                state[control] = True
        for action, pressed in self.pulses.items():
            state[action] = state[action] or pressed
            self.pulses[action] = False
        return state

    def draw(self, screen, font):
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        center = self.stick_center
        pygame.draw.circle(overlay, (20, 25, 30, 105), center, self.radius)
        pygame.draw.circle(overlay, (235, 240, 245, 180), center, self.radius, 3)
        hint = font.render("РУЛЬ / ГАЗ / ТОРМОЗ", True, (255, 255, 255))
        overlay.blit(hint, hint.get_rect(center=(center[0], center[1] - self.radius - 16)))
        knob = center
        for control, pos in self.active.values():
            if control == "stick":
                dx = pos[0] - center[0]
                dy = pos[1] - center[1]
                length = math.hypot(dx, dy)
                if length > self.radius:
                    dx *= self.radius / length
                    dy *= self.radius / length
                knob = (int(center[0] + dx), int(center[1] + dy))
        pygame.draw.circle(overlay, (225, 235, 245, 180), knob, int(self.radius * 0.42))

        for action, rect in self.buttons.items():
            pressed = any(control == action for control, _ in self.active.values())
            color = (40, 135, 220, 220) if action == "action_a" else (210, 105, 45, 220)
            if not pressed:
                color = (*color[:3], 155)
            pygame.draw.rect(overlay, color, rect, border_radius=18)
            pygame.draw.rect(overlay, (255, 255, 255, 220), rect, 3, border_radius=18)
            label = "БРОСОК" if action == "action_a" else "ПАС / КЛИНЧ"
            text = font.render(label, True, (255, 255, 255))
            overlay.blit(text, text.get_rect(center=rect.center))
        screen.blit(overlay, (0, 0))


async def main():
    args = sys.argv[1:]
    demo = "--demo" in args
    fast = "--fast" in args
    max_frames = int(args[args.index("--frames") + 1]) if "--frames" in args else None

    pygame.init()
    screen = pygame.display.set_mode(WINDOW)
    pygame.display.set_caption("Көк-бөрү (prototype)")
    clock = pygame.time.Clock()
    fonts = [pygame.font.SysFont("arial,segoeui,dejavusans", 16),
             pygame.font.SysFont("arial,segoeui,dejavusans", 40, bold=True),
             pygame.font.SysFont("arial,segoeui,dejavusans", 64, bold=True),
             clock]

    n = 3
    world = World(n, demo)
    cam = Camera()
    touch_controls = TouchControls(screen.get_size())
    smooth_steer = 0.0
    debug = False
    acc = 0.0
    frame = 0
    running = True

    while running:
        frame_dt = min(clock.tick(FPS) / 1000.0, 0.05)
        if fast:
            frame_dt = 0.05
        for e in pygame.event.get():
            touch_controls.handle_event(e)
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False
                elif e.key == pygame.K_F3:
                    debug = not debug
                elif e.key in (pygame.K_r, pygame.K_3, pygame.K_4):
                    if e.key == pygame.K_3:
                        n = 3
                    elif e.key == pygame.K_4:
                        n = 4
                    world = World(n, demo)

        # плавный руль: steer догоняет цель
        raw = read_player(pygame.key.get_pressed())
        touch = touch_controls.get_input()
        raw.steer = max(-1.0, min(1.0, raw.steer + touch["steer"]))
        raw.throttle = max(raw.throttle, touch["throttle"])
        raw.brake = max(raw.brake, touch["brake"])
        raw.action_a = raw.action_a or touch["action_a"]
        raw.action_b = raw.action_b or touch["action_b"]
        smooth_steer += (raw.steer - smooth_steer) * (1 - math.exp(-12 * frame_dt))
        raw.steer = smooth_steer

        acc += frame_dt
        while acc >= STEP:
            world.update(STEP, raw)
            acc -= STEP

        focus = world.player if world.player else None
        if focus:
            cam.update(frame_dt, focus.pos, focus.vel)
        else:
            cam.update(frame_dt, world.ulak.pos, world.ulak.vel)

        draw_world(screen, cam, world, fonts, debug)
        touch_controls.draw(screen, fonts[0])
        pygame.display.flip()

        frame += 1
        if max_frames is not None and frame >= max_frames:
            print(f"OK: {frame} frames, score={world.score}, state={world.state}, "
                  f"time_left={world.time_left:.1f}")
            running = False
        await asyncio.sleep(0)      # нужно для pygbag; на десктопе безвредно

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
