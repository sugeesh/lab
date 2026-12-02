from pygame.math import Vector2

from crosstownheat import config
from crosstownheat.entities.pedestrian import Pedestrian
from crosstownheat.entities.player import PlayerState
from crosstownheat.entities.police import UnitMode
from crosstownheat.entities.vehicle import Vehicle
from crosstownheat.input import Action, InputState
from crosstownheat.session import GameState


def shoot_a_pedestrian(s):
    p = s.player
    p.angle = 1.5708
    ped = Pedestrian(p.pos + Vector2(60, 0))
    ped.update = lambda *a, **k: None
    s.peds.append(ped)
    s.step(InputState(held={Action.FIRE}))
    for _ in range(10):
        s.step(InputState())


def test_crime_brings_police_within_ten_seconds(session):
    s = session
    shoot_a_pedestrian(s)
    assert s.wanted.stars >= 1
    chasing = False
    for _ in range(60 * 10):
        s.step(InputState())
        units = [u for u in s.dispatch.units if u.mode in (UnitMode.PURSUE, UnitMode.RAM, UnitMode.ON_FOOT)]
        if any(u.vehicle.pos.distance_to(s.player.pos) < 600 for u in units):
            chasing = True
            break
    assert chasing
    assert all(u.vehicle.siren_on for u in s.dispatch.units)


def test_escape_clears_wanted_level(session):
    s = session
    shoot_a_pedestrian(s)
    for _ in range(60):
        s.step(InputState())
    # hide: teleport far away, behind buildings, away from any police
    s.player.pos = Vector2(s.city.respawn_points[-1])
    s.dispatch.clear()
    for _ in range(60 * 20):
        s.step(InputState())
        if s.wanted.stars == 0:
            break
    assert s.wanted.stars == 0


def test_busted_when_officer_reaches_still_player(empty_session):
    s = empty_session
    s.wanted.report_crime("ped_shot")
    unit = s.dispatch.spawn_unit_at(s.player.pos + Vector2(0, -100), 3.1416)
    officers = unit.deploy()
    officers[0].pos = s.player.pos + Vector2(10, 0)
    unit.mode = UnitMode.ON_FOOT
    for _ in range(90):
        s.step(InputState())
        if s.player.state is PlayerState.BUSTED:
            break
    assert s.player.state is PlayerState.BUSTED and s.message == "BUSTED"
    for _ in range(int(config.MESSAGE_TIME * 60) + 5):
        s.step(InputState())
    assert s.state is GameState.PLAYING
    assert s.player.health == config.PLAYER_HEALTH and s.wanted.stars == 0
    assert s.player.state is PlayerState.ON_FOOT
    assert not s.dispatch.units


def test_wasted_in_exploding_car_respawns(empty_session):
    s = empty_session
    car = Vehicle("compact", s.player.pos, 0.0)
    s.vehicles.append(car)
    s.player.enter(car)
    car.explode()
    s.step(InputState())
    assert s.player.state is PlayerState.WASTED
    for _ in range(int(config.MESSAGE_TIME * 60) + 5):
        s.step(InputState())
    assert s.player.state is PlayerState.ON_FOOT and s.player.health == 100


def test_four_stars_bring_roadblock_and_more_cars(session):
    s = session
    car = Vehicle("sports", s.player.pos, 0.0)
    s.vehicles.append(car)
    s.player.enter(car)
    for _ in range(10):
        s.report_crime("ped_shot", _ + 1000)
    assert s.wanted.stars == 4
    seen_roadblock = False
    max_chasing = 0
    for _ in range(60 * 12):
        s.step(InputState(held={Action.UP}))
        if any(u.roadblock for u in s.dispatch.units):
            seen_roadblock = True
        max_chasing = max(max_chasing, len(s.dispatch.chasing_units()))
        s.wanted.unseen_timer = 0   # keep the heat on for the test
    assert max_chasing >= 3
    assert seen_roadblock or max_chasing >= 4
