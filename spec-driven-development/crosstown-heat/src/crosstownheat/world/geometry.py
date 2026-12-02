"""Vector helpers.

Angle convention: 0 = facing up (north), clockwise positive, radians.
Screen/world y grows downwards.
"""

import math

from pygame.math import Vector2

Vec2 = Vector2

TAU = math.tau


def forward(angle: float) -> Vector2:
    """Unit vector pointing where `angle` faces."""
    return Vector2(math.sin(angle), -math.cos(angle))


def right(angle: float) -> Vector2:
    """Unit vector pointing to the right-hand side of `angle`."""
    return Vector2(math.cos(angle), math.sin(angle))


def angle_of(v: Vector2) -> float:
    """Angle (our convention) of a direction vector."""
    return math.atan2(v.x, -v.y)


def wrap_angle(a: float) -> float:
    """Wrap to (-pi, pi]."""
    a = (a + math.pi) % TAU - math.pi
    return a


def angle_diff(target: float, current: float) -> float:
    return wrap_angle(target - current)


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


def approach(value: float, target: float, step: float) -> float:
    if value < target:
        return min(value + step, target)
    return max(value - step, target)
