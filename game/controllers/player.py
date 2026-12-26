import pygame 
from game.input_state import InputState

def read_player(keys):
    return InputState(
        steer=(1.0 if keys[pygame.K_d] else 0.0) - (1.0 if keys[pygame.K_a] else 0.0),
        throttle=1.0 if keys[pygame.K_w] else 0.0,
        brake=1.0 if keys[pygame.K_s] else 0.0,
        action_a=bool(keys[pygame.K_SPACE]),
        action_b=bool(keys[pygame.K_e]),
    )