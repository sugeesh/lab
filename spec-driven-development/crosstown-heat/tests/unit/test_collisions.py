from pygame.math import Vector2

from crosstownheat.systems.collisions import (circle_vs_obb, collide_obb_with_tiles, line_of_sight)
from crosstownheat.world.citymap import CityMap


def small_city():
    rows = [
        "XXXXXXXX",
        "X......X",
        "X..##..X",
        "X......X",
        "XXXXXXXX",
    ]
    return CityMap(rows)


def test_obb_pushed_out_of_building():
    city = small_city()
    # building tiles cover x 192..320, y 128..192; put a car overlapping its left edge
    center = Vector2(185, 160)
    push = collide_obb_with_tiles(city, center, 0.0, 14, 24)
    assert push.x < 0 and abs(push.y) < 1e-6
    moved = center + push
    assert collide_obb_with_tiles(city, moved, 0.0, 14, 24).length() < 1e-6


def test_no_false_hits_on_open_road():
    city = small_city()
    assert collide_obb_with_tiles(city, Vector2(100, 96), 0.7, 14, 24).length() == 0


def test_line_of_sight_blocked_by_building():
    city = small_city()
    assert not line_of_sight(city, Vector2(100, 160), Vector2(400, 160))
    assert line_of_sight(city, Vector2(100, 96), Vector2(400, 96))


def test_circle_vs_obb_push():
    push = circle_vs_obb(Vector2(20, 0), 6, Vector2(0, 0), 0.0, 14, 24)
    assert push is None
    push = circle_vs_obb(Vector2(16, 0), 6, Vector2(0, 0), 0.0, 14, 24)
    assert push is not None and push.x > 0
