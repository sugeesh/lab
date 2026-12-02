"""Vehicles: type table, arcade top-down physics and damage states."""

import itertools
import math
from dataclasses import dataclass
from enum import Enum

from pygame.math import Vector2

from .. import config
from ..world.geometry import forward, right

_ids = itertools.count(1)


def next_id() -> int:
    return next(_ids)


@dataclass(frozen=True)
class VehicleType:
    name: str
    kind: str          # "car" or "motorbike"
    top_speed: float   # px/s
    accel: float       # px/s^2
    turn_rate: float   # rad/s at full lock
    grip: float        # 0..1, higher = less sliding
    max_hp: int
    half_w: float
    half_l: float


# Values from data-model.md
VEHICLE_TYPES: dict[str, VehicleType] = {
    "compact": VehicleType("compact", "car", 300, 220, 2.6, 0.90, 100, 14, 24),
    "sedan": VehicleType("sedan", "car", 340, 200, 2.3, 0.88, 120, 14, 24),
    "sports": VehicleType("sports", "car", 420, 300, 2.8, 0.85, 90, 14, 24),
    "bike": VehicleType("bike", "motorbike", 380, 360, 3.4, 0.80, 50, 6, 14),
    "police": VehicleType("police", "car", 400, 280, 2.6, 0.88, 140, 14, 24),
}

BRAKE_DECEL = 620.0
COAST_DECEL = 140.0
HANDBRAKE_DECEL = 260.0
REVERSE_FACTOR = 0.4


class DamageState(Enum):
    FINE = "fine"
    SMOKING = "smoking"
    BURNING = "burning"
    EXPLODED = "exploded"


class Driver(Enum):
    NONE = "none"
    PLAYER = "player"
    AI = "ai"


@dataclass
class Controls:
    throttle: float = 0.0   # -1 (brake/reverse) .. 1
    steer: float = 0.0      # -1 left .. 1 right
    handbrake: bool = False


class Vehicle:
    def __init__(self, vtype: VehicleType | str, pos: Vector2, angle: float = 0.0, color: int = 0):
        self.id = next_id()
        self.type = VEHICLE_TYPES[vtype] if isinstance(vtype, str) else vtype
        self.pos = Vector2(pos)
        self.angle = angle
        self.vel = Vector2()
        self.color = color
        self.health = float(self.type.max_hp)
        self.state = DamageState.FINE
        self.driver = Driver.NONE
        self.controls = Controls()
        self.burn_timer = 0.0
        self.wreck_timer = 0.0
        self.siren_on = False
        self.last_damager: str | None = None   # "player" if the player hurt it last
        self.parked = False
        self.ai = None          # controller object for AI-driven vehicles
        self.police_unit = None
        self.last_impact = 0.0
        self.exploded_now = False

    # -- geometry ----------------------------------------------------------------------
    @property
    def half_w(self) -> float:
        return self.type.half_w

    @property
    def half_l(self) -> float:
        return self.type.half_l

    @property
    def is_bike(self) -> bool:
        return self.type.kind == "motorbike"

    @property
    def speed(self) -> float:
        """Signed speed along the heading (negative when reversing)."""
        return self.vel.dot(forward(self.angle))

    @property
    def alive(self) -> bool:
        return self.state is not DamageState.EXPLODED

    def can_enter(self) -> bool:
        return self.state in (DamageState.FINE, DamageState.SMOKING)

    # -- physics -----------------------------------------------------------------------
    def update(self, dt: float) -> None:
        t = self.type
        c = self.controls
        if self.state is DamageState.EXPLODED or self.driver is Driver.NONE:
            c = Controls(throttle=0.0, steer=0.0, handbrake=True if self.driver is Driver.NONE else False)
        fwd = forward(self.angle)
        rgt = right(self.angle)
        f_speed = self.vel.dot(fwd)
        l_speed = self.vel.dot(rgt)

        # engine / brakes
        if c.throttle > 0:
            if f_speed < 0:
                f_speed = min(0.0, f_speed + BRAKE_DECEL * dt)
            elif f_speed < t.top_speed:
                f_speed = min(t.top_speed, f_speed + t.accel * c.throttle * dt)
        elif c.throttle < 0:
            if f_speed > 5:
                f_speed = max(0.0, f_speed - BRAKE_DECEL * dt)
            else:
                f_speed = max(-t.top_speed * REVERSE_FACTOR, f_speed - t.accel * 0.6 * dt)
        else:
            drag = COAST_DECEL * dt
            f_speed = 0.0 if abs(f_speed) <= drag else f_speed - math.copysign(drag, f_speed)

        if c.handbrake:
            drag = HANDBRAKE_DECEL * dt
            f_speed = 0.0 if abs(f_speed) <= drag else f_speed - math.copysign(drag, f_speed)

        # steering scales with speed so cars can't spin on the spot
        if abs(f_speed) > 1:
            steer_k = min(1.0, abs(f_speed) / 120.0)
            turn = t.turn_rate * c.steer * steer_k * (1.6 if c.handbrake else 1.0)
            self.angle += turn * dt * (1 if f_speed > 0 else -1)

        # lateral grip: handbrake lets the back slide out (drift)
        grip_rate = (t.grip * 14.0) if not c.handbrake else 1.6
        l_speed *= math.exp(-grip_rate * dt)

        fwd = forward(self.angle)
        rgt = right(self.angle)
        self.vel = fwd * f_speed + rgt * l_speed
        self.pos += self.vel * dt

        # damage progression
        if self.state is DamageState.BURNING:
            self.burn_timer += dt
            if self.burn_timer >= config.BURN_TIME:
                self.explode()
        elif self.state is DamageState.EXPLODED:
            self.wreck_timer += dt

    # -- damage --------------------------------------------------------------------------
    def damage(self, amount: float, source: str | None = None) -> None:
        if self.state is DamageState.EXPLODED or amount <= 0:
            return
        self.health = max(0.0, self.health - amount)
        if source:
            self.last_damager = source
        frac = self.health / self.type.max_hp
        if frac <= 0.25:
            if self.state is not DamageState.BURNING:
                self.state = DamageState.BURNING
                self.burn_timer = 0.0
        elif frac <= 0.5:
            self.state = DamageState.SMOKING
        else:
            self.state = DamageState.FINE

    def explode(self) -> None:
        self.state = DamageState.EXPLODED
        self.health = 0.0
        self.vel *= 0.2
        self.siren_on = False
        self.exploded_now = True
        self.wreck_timer = 0.0

    def apply_impact(self, normal: Vector2, impact_speed: float) -> None:
        """Remove velocity going into a surface and take crash damage."""
        into = self.vel.dot(normal)
        if into < 0:
            self.vel -= normal * into * 1.3   # small bounce
        self.vel *= 0.92
        self.last_impact = max(self.last_impact, impact_speed)
        if impact_speed > 90:
            self.damage((impact_speed - 90) * 0.12)
