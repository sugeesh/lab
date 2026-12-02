from pygame.math import Vector2

from crosstownheat import config
from crosstownheat.entities.pedestrian import Mood, Pedestrian
from crosstownheat.entities.player import PlayerState
from crosstownheat.entities.vehicle import DamageState, Vehicle
from crosstownheat.input import Action, InputState
from crosstownheat.session import GameSession


def test_damage_states_progress_and_explode():
    v = Vehicle("sedan", Vector2(), 0.0)
    v.damage(v.type.max_hp * 0.4)
    assert v.state is DamageState.FINE
    v.damage(v.type.max_hp * 0.2)
    assert v.state is DamageState.SMOKING
    v.damage(v.type.max_hp * 0.2)
    assert v.state is DamageState.BURNING
    assert not v.can_enter()
    for _ in range(int(config.BURN_TIME * 60) + 1):
        v.update(config.DT)
    assert v.state is DamageState.EXPLODED and not v.can_enter()


def test_explosion_hurts_nearby_and_wastes_player_inside():
    s = GameSession(seed=2, populate=False)
    car = Vehicle("sedan", s.player.pos + Vector2(0, 0), 0.0)
    s.vehicles.append(car)
    s.player.enter(car)
    ped = Pedestrian(car.pos + Vector2(60, 0))
    far = Pedestrian(car.pos + Vector2(400, 0))
    for person in (ped, far):
        person.update = lambda *a, **k: None   # stand still for the test
    s.peds += [ped, far]
    car.damage(car.type.max_hp)   # burning
    for _ in range(int(config.BURN_TIME * 60) + 2):
        s.step(InputState())
    assert car.state is DamageState.EXPLODED
    assert ped.mood is Mood.DOWN
    assert far.mood is not Mood.DOWN
    assert s.player.state is PlayerState.WASTED and s.message == "WASTED"


def test_shot_pedestrian_falls_and_is_removed_after_fade():
    s = GameSession(seed=2, populate=False)
    p = s.player
    p.angle = 1.5708     # face east
    ped = Pedestrian(p.pos + Vector2(80, 0))
    ped.update = lambda *a, **k: None   # stand still for the test
    s.peds.append(ped)
    s.step(InputState(held={Action.FIRE}))
    for _ in range(20):
        s.step(InputState())
    assert ped.mood is Mood.DOWN
    assert s.wanted.stars >= 1
    # the body (with its little splat) fades and is removed after ~5 s
    ped.down_timer = config.DOWN_TIME
    s.population_timer = 0
    s.step(InputState())
    assert ped not in s.peds
