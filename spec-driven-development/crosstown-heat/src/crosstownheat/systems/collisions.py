"""Collision helpers: oriented rectangles vs tiles, circles, and line of sight."""

import math

from pygame.math import Vector2

from ..world.geometry import forward, right


def obb_corners(center: Vector2, angle: float, half_w: float, half_l: float) -> list[Vector2]:
    f = forward(angle) * half_l
    r = right(angle) * half_w
    return [center + f + r, center + f - r, center - f - r, center - f + r]


def _project(points: list[Vector2], axis: Vector2) -> tuple[float, float]:
    lo = hi = points[0].dot(axis)
    for p in points[1:]:
        d = p.dot(axis)
        if d < lo:
            lo = d
        elif d > hi:
            hi = d
    return lo, hi


def sat_mtv(a: list[Vector2], b: list[Vector2], axes: list[Vector2]) -> Vector2 | None:
    """Minimum translation vector to push convex polygon `a` out of `b`, or None."""
    best = None
    best_depth = math.inf
    for axis in axes:
        a_lo, a_hi = _project(a, axis)
        b_lo, b_hi = _project(b, axis)
        overlap = min(a_hi, b_hi) - max(a_lo, b_lo)
        if overlap <= 0:
            return None
        if overlap < best_depth:
            best_depth = overlap
            # push a away from b along this axis
            a_mid = (a_lo + a_hi) * 0.5
            b_mid = (b_lo + b_hi) * 0.5
            best = axis * (overlap if a_mid >= b_mid else -overlap)
    return best


_AXIS_X = Vector2(1, 0)
_AXIS_Y = Vector2(0, 1)


def obb_vs_rect(corners: list[Vector2], angle: float, rect: tuple[float, float, float, float]) -> Vector2 | None:
    x0, y0, x1, y1 = rect
    box = [Vector2(x0, y0), Vector2(x1, y0), Vector2(x1, y1), Vector2(x0, y1)]
    return sat_mtv(corners, box, [forward(angle), right(angle), _AXIS_X, _AXIS_Y])


def obb_vs_obb(a: list[Vector2], a_angle: float, b: list[Vector2], b_angle: float) -> Vector2 | None:
    return sat_mtv(a, b, [forward(a_angle), right(a_angle), forward(b_angle), right(b_angle)])


def collide_obb_with_tiles(city, center: Vector2, angle: float, half_w: float, half_l: float,
                           solid=None) -> Vector2:
    """Total push-out vector moving the box out of solid tiles (zero vector if none)."""
    solid = solid or city.solid_for_vehicle
    t = city.tile
    reach = math.hypot(half_w, half_l)
    tx0 = int((center.x - reach) // t)
    tx1 = int((center.x + reach) // t)
    ty0 = int((center.y - reach) // t)
    ty1 = int((center.y + reach) // t)
    push = Vector2()
    pos = Vector2(center)
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            if not solid(tx, ty):
                continue
            corners = obb_corners(pos, angle, half_w, half_l)
            mtv = obb_vs_rect(corners, angle, city.tile_rect(tx, ty))
            if mtv is not None:
                pos += mtv
                push += mtv
    return push


def circle_vs_rect(c: Vector2, radius: float, rect: tuple[float, float, float, float]) -> Vector2 | None:
    x0, y0, x1, y1 = rect
    nx = min(max(c.x, x0), x1)
    ny = min(max(c.y, y0), y1)
    dx, dy = c.x - nx, c.y - ny
    d2 = dx * dx + dy * dy
    if d2 >= radius * radius:
        return None
    if d2 > 1e-9:
        d = math.sqrt(d2)
        return Vector2(dx / d * (radius - d), dy / d * (radius - d))
    # centre inside the rect: push out along the shortest side
    options = [(c.x - x0 + radius, Vector2(-1, 0)), (x1 - c.x + radius, Vector2(1, 0)),
               (c.y - y0 + radius, Vector2(0, -1)), (y1 - c.y + radius, Vector2(0, 1))]
    depth, n = min(options, key=lambda o: o[0])
    return n * depth


def collide_circle_with_tiles(city, center: Vector2, radius: float, solid=None) -> Vector2:
    solid = solid or city.solid_for_person
    t = city.tile
    pos = Vector2(center)
    push = Vector2()
    tx, ty = int(center.x // t), int(center.y // t)
    for yy in range(ty - 1, ty + 2):
        for xx in range(tx - 1, tx + 2):
            if not solid(xx, yy):
                continue
            mtv = circle_vs_rect(pos, radius, city.tile_rect(xx, yy))
            if mtv is not None:
                pos += mtv
                push += mtv
    return push


def point_in_obb(p: Vector2, center: Vector2, angle: float, half_w: float, half_l: float,
                 margin: float = 0.0) -> bool:
    d = p - center
    return (abs(d.dot(forward(angle))) <= half_l + margin
            and abs(d.dot(right(angle))) <= half_w + margin)


def circle_vs_obb(c: Vector2, radius: float, center: Vector2, angle: float,
                  half_w: float, half_l: float) -> Vector2 | None:
    """Push vector for the circle out of the oriented box, or None."""
    f = forward(angle)
    r = right(angle)
    d = c - center
    lf = d.dot(f)
    lr = d.dot(r)
    cf = max(-half_l, min(half_l, lf))
    cr = max(-half_w, min(half_w, lr))
    df, dr = lf - cf, lr - cr
    dist2 = df * df + dr * dr
    if dist2 >= radius * radius:
        return None
    if dist2 > 1e-9:
        dist = math.sqrt(dist2)
        n = f * (df / dist) + r * (dr / dist)
        return n * (radius - dist)
    # centre inside: push out the nearest side
    pf = half_l - abs(lf) + radius
    pr = half_w - abs(lr) + radius
    if pf < pr:
        return f * (pf if lf >= 0 else -pf)
    return r * (pr if lr >= 0 else -pr)


def line_of_sight(city, a: Vector2, b: Vector2) -> bool:
    """True if no building or wall tile lies on the segment a->b (DDA tile walk)."""
    t = city.tile
    x, y = a.x / t, a.y / t
    ex, ey = b.x / t, b.y / t
    tx, ty = int(math.floor(x)), int(math.floor(y))
    etx, ety = int(math.floor(ex)), int(math.floor(ey))
    dx, dy = ex - x, ey - y
    step_x = 1 if dx > 0 else -1
    step_y = 1 if dy > 0 else -1
    t_delta_x = abs(1 / dx) if dx else math.inf
    t_delta_y = abs(1 / dy) if dy else math.inf
    t_max_x = ((tx + 1 - x) if dx > 0 else (x - tx)) * t_delta_x if dx else math.inf
    t_max_y = ((ty + 1 - y) if dy > 0 else (y - ty)) * t_delta_y if dy else math.inf
    for _ in range(512):
        if city.stops_bullet(tx, ty):
            return False
        if tx == etx and ty == ety:
            return True
        if min(t_max_x, t_max_y) > 1.0:
            # the segment ends inside this tile (float rounding near a tile edge)
            return True
        if t_max_x < t_max_y:
            t_max_x += t_delta_x
            tx += step_x
        else:
            t_max_y += t_delta_y
            ty += step_y
    return True
