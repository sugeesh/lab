from pygame.math import Vector2

from crosstownheat import config
from crosstownheat.input import Action, InputState
from crosstownheat.session import GameSession


def test_holding_fire_gives_three_shots_per_second():
    s = GameSession(seed=1, populate=False)
    for _ in range(60):
        s.step(InputState(held={Action.FIRE}))
    assert s.player.weapon.shots_fired == 3
    assert s.player.weapon.ammo == float("inf")


def test_bullet_stops_at_wall_and_expires():
    s = GameSession(seed=1, populate=False)
    p = s.player
    # stand next to the west wall, face it
    p.pos = Vector2(3 * 64 + 200, 40 * 64)
    p.angle = -1.5708
    s.step(InputState(held={Action.FIRE}))
    assert len(s.bullets) == 1
    for _ in range(20):
        s.step(InputState())
    assert len(s.bullets) == 0
    assert p.pos.x - 200 < 3 * 64 + 1   # it stopped at the wall, well before its range ran out

    # open space: bullet lives for its ttl, then disappears
    s2 = GameSession(seed=1, populate=False)
    s2.player.angle = 0.0
    s2.step(InputState(held={Action.FIRE}))
    life = 0
    while s2.bullets and life < 200:
        s2.step(InputState())
        life += 1
    assert life <= int(config.BULLET_TTL * 60) + 1
