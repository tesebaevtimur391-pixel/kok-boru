from pygame.math import Vector2 as V2

class Kazan:
    def __init__(self, pos, owner_team):
        self.pos = V2(pos)
        self.owner = owner_team     # команда, которая этот казан защищает
