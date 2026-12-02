"""People on foot: pedestrians (and the base class for officers)."""

import random
from enum import Enum

from pygame.math import Vector2

from .. import config
from ..world.geometry import angle_of
from .vehicle import next_id


class Mood(Enum):
    CALM = "calm"
    FLEEING = "fleeing"
    DOWN = "down"


class Person:
    radius = config.PERSON_RADIUS

    def __init__(self, pos: Vector2, health: float, rng: random.Random | None = None):
        self.id = next_id()
        self.pos = Vector2(pos)
        self.angle = 0.0
        self.vel = Vector2()
        self.health = float(health)
        self.mood = Mood.CALM
        self.down_timer = 0.0
        self.anim = 0.0
        rng = rng or random.Random()
        # (shirt palette index, skin palette index) - resolved to colours by the renderer
        self.look = (rng.randrange(8), rng.randrange(4))

    @property
    def alive(self) -> bool:
        return self.mood is not Mood.DOWN

    def hurt(self, amount: float) -> bool:
        """Apply damage. Returns True if this knocked the person down."""
        if self.mood is Mood.DOWN:
            return False
        self.health -= amount
        if self.health <= 0:
            self.health = 0
            self.mood = Mood.DOWN
            self.down_timer = 0.0
            self.vel = Vector2()
            return True
        return False

    def move(self, direction: Vector2, speed: float, dt: float) -> None:
        if direction.length_squared() > 1e-6:
            d = direction.normalize()
            self.vel = d * speed
            self.angle = angle_of(d)
            self.anim += dt * speed / 14.0
        else:
            self.vel = Vector2()
        self.pos += self.vel * dt


class Pedestrian(Person):
    def __init__(self, pos: Vector2, rng: random.Random | None = None):
        super().__init__(pos, config.PED_HEALTH, rng)
        self.target: Vector2 | None = None
        self.heading: tuple[int, int] = (0, 0)
        self.flee_from = Vector2()
        self.flee_timer = 0.0

    def scare(self, source: Vector2) -> None:
        if self.mood is Mood.DOWN:
            return
        self.mood = Mood.FLEEING
        self.flee_from = Vector2(source)
        self.flee_timer = config.FLEE_TIME
        self.target = None

    def update(self, city, rng: random.Random, dt: float) -> None:
        if self.mood is Mood.DOWN:
            self.down_timer += dt
            return
        if self.mood is Mood.FLEEING:
            self.flee_timer -= dt
            away = self.pos - self.flee_from
            if away.length_squared() < 1:
                away = Vector2(rng.uniform(-1, 1), rng.uniform(-1, 1))
            self.move(away, config.PED_FLEE_SPEED, dt)
            if self.flee_timer <= 0:
                self.mood = Mood.CALM
                self.target = None
            return
        # calm: wander along sidewalk tiles
        if self.target is None or self.pos.distance_squared_to(self.target) < 9:
            self.target = self._next_target(city, rng)
        self.move(self.target - self.pos, config.PED_WALK_SPEED, dt)

    def _next_target(self, city, rng: random.Random) -> Vector2:
        tx, ty = city.to_tile(self.pos.x, self.pos.y)
        if not city.is_sidewalk(tx, ty):
            # wandered off (e.g. after fleeing): head for the nearest sidewalk tile
            best = None
            for r in range(1, 6):
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        if city.is_sidewalk(tx + dx, ty + dy):
                            c = city.tile_center(tx + dx, ty + dy)
                            if best is None or c.distance_squared_to(self.pos) < best.distance_squared_to(self.pos):
                                best = c
                if best is not None:
                    return best
            return Vector2(self.pos)
        options = [(dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                   if city.is_sidewalk(tx + dx, ty + dy)]
        if not options:
            return city.tile_center(tx, ty)
        back = (-self.heading[0], -self.heading[1])
        forward_opts = [o for o in options if o != back] or options
        if self.heading in forward_opts and rng.random() < 0.75:
            choice = self.heading
        else:
            choice = rng.choice(forward_opts)
        self.heading = choice
        c = city.tile_center(tx + choice[0], ty + choice[1])
        # small sideways jitter so people don't walk in perfect lines
        c += Vector2(rng.uniform(-14, 14), rng.uniform(-14, 14))
        return c
