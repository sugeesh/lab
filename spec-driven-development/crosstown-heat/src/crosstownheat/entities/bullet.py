"""Bullets fired by the player's pistol or by police officers."""

from pygame.math import Vector2

from .. import config


class Bullet:
    __slots__ = ("pos", "vel", "owner", "owner_vehicle", "ttl", "from_player", "dead")

    def __init__(self, pos: Vector2, vel: Vector2, owner: int, owner_vehicle: int | None,
                 from_player: bool):
        self.pos = Vector2(pos)
        self.vel = Vector2(vel)
        self.owner = owner
        self.owner_vehicle = owner_vehicle
        self.ttl = config.BULLET_TTL
        self.from_player = from_player
        self.dead = False
