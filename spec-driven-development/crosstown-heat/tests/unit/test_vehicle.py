import math

from pygame.math import Vector2

from crosstownheat import config
from crosstownheat.entities.vehicle import VEHICLE_TYPES, DamageState, Driver, Vehicle


def run(v, ticks, throttle=0.0, steer=0.0, handbrake=False):
    v.controls.throttle = throttle
    v.controls.steer = steer
    v.controls.handbrake = handbrake
    for _ in range(ticks):
        v.update(config.DT)


def make(model="sedan"):
    v = Vehicle(model, Vector2(0, 0), 0.0)
    v.driver = Driver.PLAYER
    return v


def test_type_table_matches_data_model():
    t = VEHICLE_TYPES
    assert (t["compact"].top_speed, t["compact"].accel, t["compact"].max_hp) == (300, 220, 100)
    assert (t["sports"].top_speed, t["sports"].turn_rate) == (420, 2.8)
    assert t["bike"].kind == "motorbike" and t["bike"].max_hp == 50
    assert t["police"].max_hp == 140


def test_accelerates_to_top_speed_and_moves_forward():
    v = make("sports")
    run(v, 60 * 5, throttle=1.0)
    assert math.isclose(v.speed, 420, abs_tol=1)
    assert v.pos.y < -500   # angle 0 faces north (negative y)


def test_brake_then_reverse():
    v = make()
    run(v, 60, throttle=1.0)
    run(v, 30, throttle=-1.0)
    assert v.speed <= 0.5
    run(v, 120, throttle=-1.0)
    assert v.speed < -50
    assert v.speed >= -VEHICLE_TYPES["sedan"].top_speed * 0.4 - 1


def test_steering_turns_only_when_moving():
    v = make()
    run(v, 30, steer=1.0)
    assert v.angle == 0.0
    run(v, 60, throttle=1.0)
    run(v, 30, throttle=1.0, steer=1.0)
    assert v.angle > 0.3


def test_handbrake_drifts():
    normal, drift = make(), make()
    for v, hb in ((normal, False), (drift, True)):
        run(v, 90, throttle=1.0)
        run(v, 25, throttle=1.0, steer=1.0, handbrake=hb)
    lateral = lambda v: abs(v.vel.dot(Vector2(math.cos(v.angle), math.sin(v.angle))))  # noqa: E731
    assert lateral(drift) > lateral(normal) * 2


def test_wall_impact_damages_proportionally():
    slow, fast = make(), make()
    slow.vel = Vector2(0, -120)
    fast.vel = Vector2(0, -400)
    slow.apply_impact(Vector2(0, 1), 120)
    fast.apply_impact(Vector2(0, 1), 400)
    assert fast.health < slow.health < slow.type.max_hp
    assert fast.vel.y >= 0 or abs(fast.vel.y) < 400
