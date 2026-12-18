import time
import pygame
from pygame.math import Vector2 as V2
from game import config


class App:
    def __init__(self, target_fps: int = config.FPS) -> None:
        pygame.init()
        self.target_fps = target_fps
        self.screen = pygame.display.set_mode(config.WINDOW)
        pygame.display.set_caption(f"Kok-Boru | FPS={self.target_fps}")
        self.clock = pygame.time.Clock()
        self.acc = 0.0
        self.running = True

        # Тестовый объект для проверки DoD задачи [1.3]
        self.start_x = 100.0
        self.target_dist = 1000.0
        self.speed = 200.0
        self.prev_pos = V2(self.start_x, 340.0)
        self.pos = V2(self.start_x, 340.0)
        self.t0 = time.perf_counter()
        self.measured = False

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_r:
                    # Сброс теста
                    self.prev_pos = V2(self.start_x, 340.0)
                    self.pos = V2(self.start_x, 340.0)
                    self.t0 = time.perf_counter()
                    self.measured = False

    def fixed_update(self, dt: float) -> None:
        self.prev_pos = self.pos.copy()
        self.pos.x += self.speed * dt

        if not self.measured and (self.pos.x - self.start_x) >= self.target_dist:
            elapsed = time.perf_counter() - self.t0
            self.measured = True
            print(f"[FPS={self.target_fps}] Пройдено 1000 px за {elapsed:.4f} с (ожидалось 5.0000 с)")

    def draw(self, alpha: float) -> None:
        self.screen.fill((20, 24, 28))

        # Линии старта (x=100) и финиша (x=1100, дистанция 1000 px)
        pygame.draw.line(self.screen, (80, 200, 120), (100, 250), (100, 450), 2)
        pygame.draw.line(self.screen, (230, 80, 80), (1100, 250), (1100, 450), 2)

        # Плавная интерполяция позиции между шагами физики
        render_pos = self.prev_pos.lerp(self.pos, alpha)
        rect = pygame.Rect(0, 0, 40, 40)
        rect.center = (round(render_pos.x), round(render_pos.y))
        pygame.draw.rect(self.screen, (240, 200, 60), rect)

        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            frame_dt = min(self.clock.tick(self.target_fps) / 1000.0, 0.05)
            self.handle_events()

            self.acc += frame_dt
            while self.acc >= config.STEP:
                self.fixed_update(config.STEP)
                self.acc -= config.STEP

            alpha = self.acc / config.STEP
            self.draw(alpha)

        pygame.quit()