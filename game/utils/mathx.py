import math

def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x

def lerp(a, b, t):
    return a + (b - a) * t

def wrap_pi(a):
    return (a + math.pi) % (2 * math.pi) - math.pi