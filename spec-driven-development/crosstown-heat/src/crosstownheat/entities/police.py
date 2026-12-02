"""Police units (a patrol car with two officers) and officers on foot."""

import random
from enum import Enum

from pygame.math import Vector2

from .. import config
from .pedestrian import Person
from .vehicle import Driver, Vehicle, next_id


class UnitMode(Enum):
    PATROL = "patrol"
    PURSUE = "pursue"
    RAM = "ram"
    ROADBLOCK = "roadblock"
    ON_FOOT = "on_foot"


class Officer(Person):
    def __init__(self, pos: Vector2, unit: "PoliceUnit", rng: random.Random | None = None):
        super().__init__(pos, config.OFFICER_HEALTH, rng)
        self.unit = unit
        self.fire_cooldown = 0.5
        self.look = ("officer", 0)


class PoliceUnit:
    def __init__(self, pos: Vector2, angle: float, rng: random.Random):
        self.id = next_id()
        self.vehicle = Vehicle("police", pos, angle, color=4)
        self.vehicle.driver = Driver.AI
        self.vehicle.police_unit = self
        self.vehicle.siren_on = True
        self.rng = rng
        self.mode = UnitMode.PURSUE
        self.officers_in_car = 2
        self.officers: list[Officer] = []   # officers currently on foot
        self.path: list[int] = []
        self.path_timer = 0.0
        self.sees_player = False
        self.stuck = 0.0
        self.reverse = 0.0
        self.reverse_steer = 0.0
        self.roadblock = False
        self.lane = None    # LaneDriver while patrolling

    @property
    def alive(self) -> bool:
        return self.vehicle.alive

    def deploy(self) -> list[Officer]:
        """Officers get out on both sides of the car."""
        from ..world.geometry import right

        out = []
        sides = (-1, 1)
        for i in range(self.officers_in_car):
            side = sides[i % 2]
            p = self.vehicle.pos + right(self.vehicle.angle) * side * (self.vehicle.half_w + 9)
            o = Officer(p, self, self.rng)
            o.angle = self.vehicle.angle
            out.append(o)
        self.officers.extend(out)
        self.officers_in_car = 0
        return out

    def board(self, officer: Officer) -> None:
        if officer in self.officers:
            self.officers.remove(officer)
            self.officers_in_car += 1
