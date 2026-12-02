from pygame.math import Vector2

from crosstownheat.entities.player import PlayerState
from crosstownheat.entities.vehicle import Driver, Vehicle
from crosstownheat.input import Action, InputState
from crosstownheat.systems.traffic import LaneDriver


def press(*actions):
    return InputState(held=set(), pressed=set(actions))


def hold(*actions):
    return InputState(held=set(actions), pressed=set())


def park_car_next_to_player(s, model="sedan"):
    pos, d = s.graph.lane_point(*s.graph.edges[5], 0.5)
    car = Vehicle(model, pos, 0.0)
    if abs(d.x) > 0.5:
        car.angle = 1.5708
    s.vehicles.append(car)
    s.player.pos = Vector2(pos) + Vector2(30, 0).rotate_rad(car.angle)
    return car


def test_enter_drive_exit(empty_session):
    s = empty_session
    car = park_car_next_to_player(s)
    s.step(press(Action.ENTER_EXIT))
    assert s.player.state is PlayerState.IN_VEHICLE and s.player.vehicle is car
    start = Vector2(car.pos)
    for _ in range(60):   # 1 second of throttle
        s.step(hold(Action.UP))
    assert car.pos.distance_to(start) > 50
    for _ in range(240):
        if car.speed <= 5:
            break
        s.step(hold(Action.DOWN))
    for _ in range(30):
        s.step(InputState())
    stopped_at = Vector2(car.pos)
    s.step(press(Action.ENTER_EXIT))
    assert s.player.state is PlayerState.ON_FOOT
    assert s.player.vehicle is None and car.driver is Driver.NONE
    assert s.player.pos.distance_to(car.pos) < 45
    for _ in range(60):
        s.step(InputState())
    assert car.pos.distance_to(stopped_at) < 5   # car stays where it stopped


def test_walking_moves_in_eight_directions(empty_session):
    s = empty_session
    p = s.player
    start = Vector2(p.pos)
    for _ in range(30):
        s.step(hold(Action.UP, Action.RIGHT))
    delta = p.pos - start
    assert delta.x > 10 and delta.y < -10


def test_carjack_ejects_ai_driver(empty_session):
    s = empty_session
    car = park_car_next_to_player(s, "compact")
    a, b = s.graph.edges[5]
    car.driver = Driver.AI
    car.ai = LaneDriver(s.graph, a, b, s.rng, 0.0)
    peds_before = len(s.peds)
    s.step(press(Action.ENTER_EXIT))
    assert s.player.vehicle is car and car.driver is Driver.PLAYER and car.ai is None
    assert len(s.peds) == peds_before + 1   # the driver is now on foot, running away


def test_cannot_enter_burning_car(empty_session):
    s = empty_session
    car = park_car_next_to_player(s)
    car.damage(car.type.max_hp * 0.8)
    s.step(press(Action.ENTER_EXIT))
    assert s.player.state is PlayerState.ON_FOOT


def test_traffic_is_busy_around_the_player(session):
    s = session
    for _ in range(60 * 10):
        s.step(InputState())
    near = [v for v in s.vehicles if v.driver is Driver.AI and v.pos.distance_to(s.player.pos) < 900]
    assert len(near) >= 8
    assert any(v.is_bike for v in s.vehicles)
