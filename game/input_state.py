from dataclasses import dataclass

@dataclass
class InputState:
    steer: float = 0.0      # -1..1 (влево..вправо)
    throttle: float = 0.0   # 0..1
    brake: float = 0.0      # 0..1
    action_a: bool = False  # удержание = замах, отпускание = бросок
    action_b: bool = False  # пас / клинч-спам