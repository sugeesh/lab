"""Pedestrian population around the player."""

import math

from pygame.math import Vector2

from .. import config
from ..entities.pedestrian import Mood, Pedestrian


class CrowdSystem:
    def __init__(self, session):
        self.s = session

    def _spawn(self, rmin: float, rmax: float, offscreen: bool) -> Pedestrian | None:
        s = self.s
        city = s.city
        center = s.focus()
        for _ in range(25):
            ang = s.rng.random() * math.tau
            p = center + Vector2(math.cos(ang), math.sin(ang)) * s.rng.uniform(rmin, rmax)
            tx, ty = city.to_tile(p.x, p.y)
            if not city.is_sidewalk(tx, ty):
                continue
            if offscreen and s.in_view(p):
                continue
            ped = Pedestrian(city.tile_center(tx, ty) + Vector2(s.rng.uniform(-16, 16), s.rng.uniform(-16, 16)),
                             s.rng)
            s.peds.append(ped)
            return ped
        return None

    def spawn_initial(self) -> None:
        for _ in range(config.PED_TARGET):
            self._spawn(80, config.SPAWN_RING[1], offscreen=False)

    def populate(self) -> None:
        s = self.s
        center = s.focus()
        far2 = config.DESPAWN_DIST ** 2
        s.peds = [p for p in s.peds
                  if p.pos.distance_squared_to(center) <= far2
                  and not (p.mood is Mood.DOWN and p.down_timer >= config.DOWN_TIME)]
        alive = sum(1 for p in s.peds if p.alive)
        for _ in range(4):
            if alive >= config.PED_TARGET or len(s.peds) >= config.MAX_PEDS:
                break
            if self._spawn(*config.SPAWN_RING, offscreen=True):
                alive += 1
