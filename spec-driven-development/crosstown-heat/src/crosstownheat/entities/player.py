"""The player character and the pistol they always carry."""

from enum import Enum

from pygame.math import Vector2

from .. import config
from ..world.geometry import forward, right
from .pedestrian import Person
from .vehicle import Driver, Vehicle


class PlayerState(Enum):
    ON_FOOT = "on_foot"
    IN_VEHICLE = "in_vehicle"
    BUSTED = "busted"
    WASTED = "wasted"


class Weapon:
    """The pistol: always there, never runs out (FR-013)."""

    kind = "PISTOL"
    fire_interval = config.FIRE_INTERVAL
    damage_person = config.BULLET_DAMAGE_PERSON
    damage_vehicle = config.BULLET_DAMAGE_VEHICLE
    ammo = float("inf")

    def __init__(self):
        self.cooldown = 0.0
        self.shots_fired = 0

    def update(self, dt: float) -> None:
        if self.cooldown > 0:
            self.cooldown = max(0.0, self.cooldown - dt)

    def try_fire(self) -> bool:
        if self.cooldown > 1e-9:
            return False
        self.cooldown = self.fire_interval
        self.shots_fired += 1
        return True


def _distance_to_vehicle(p: Vector2, v: Vehicle) -> float:
    d = p - v.pos
    lf = abs(d.dot(forward(v.angle))) - v.half_l
    lr = abs(d.dot(right(v.angle))) - v.half_w
    ox, oy = max(lf, 0.0), max(lr, 0.0)
    return (ox * ox + oy * oy) ** 0.5


class Player(Person):
    def __init__(self, pos: Vector2):
        super().__init__(pos, config.PLAYER_HEALTH)
        self.state = PlayerState.ON_FOOT
        self.vehicle: Vehicle | None = None
        self.weapon = Weapon()
        self.hop_timer = 0.0
        self.still_timer = 0.0
        self.moving = False
        self.look = ("player", 1)

    @property
    def in_vehicle(self) -> bool:
        return self.state is PlayerState.IN_VEHICLE

    @property
    def active(self) -> bool:
        return self.state in (PlayerState.ON_FOOT, PlayerState.IN_VEHICLE)

    def nearest_enterable(self, vehicles) -> Vehicle | None:
        best, best_d = None, config.ENTER_RANGE
        for v in vehicles:
            if not v.can_enter():
                continue
            if v.driver is Driver.AI and abs(v.speed) > config.CARJACK_MAX_SPEED:
                continue
            d = _distance_to_vehicle(self.pos, v)
            if d <= best_d:
                best, best_d = v, d
        return best

    def enter(self, v: Vehicle) -> None:
        v.driver = Driver.PLAYER
        v.parked = False
        v.ai = None
        self.vehicle = v
        self.state = PlayerState.IN_VEHICLE
        self.pos = Vector2(v.pos)
        self.vel = Vector2()

    def exit(self, city) -> None:
        v = self.vehicle
        if v is None:
            return
        candidates = [
            v.pos - right(v.angle) * (v.half_w + 10),
            v.pos + right(v.angle) * (v.half_w + 10),
            v.pos + forward(v.angle) * (v.half_l + 10),
            v.pos - forward(v.angle) * (v.half_l + 10),
        ]
        spot = candidates[0]
        for c in candidates:
            tx, ty = city.to_tile(c.x, c.y)
            if not city.solid_for_person(tx, ty):
                spot = c
                break
        v.driver = Driver.NONE
        v.controls.throttle = 0.0
        v.controls.steer = 0.0
        self.vehicle = None
        self.state = PlayerState.ON_FOOT
        self.pos = Vector2(spot)
        self.angle = v.angle

    def take_damage(self, amount: float) -> bool:
        """Returns True when this kills the player."""
        if not self.active or amount <= 0:
            return False
        self.health = max(0.0, self.health - amount)
        return self.health <= 0

    def reset(self, pos: Vector2) -> None:
        self.pos = Vector2(pos)
        self.vel = Vector2()
        self.health = float(config.PLAYER_HEALTH)
        self.state = PlayerState.ON_FOOT
        self.vehicle = None
        self.still_timer = 0.0
        self.weapon.cooldown = 0.0

