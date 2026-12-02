"""Shooting, bullet hits and explosions."""

from pygame.math import Vector2

from .. import config
from ..entities.bullet import Bullet
from ..entities.pedestrian import Pedestrian
from ..entities.police import Officer
from ..entities.vehicle import Driver
from ..world.geometry import forward
from .collisions import point_in_obb


class Effect:
    __slots__ = ("kind", "pos", "angle", "ttl", "age")

    def __init__(self, kind: str, pos: Vector2, angle: float, ttl: float):
        self.kind = kind
        self.pos = Vector2(pos)
        self.angle = angle
        self.ttl = ttl
        self.age = 0.0


class Combat:
    SUBSTEPS = 2

    def __init__(self, session):
        self.s = session

    # -- firing -------------------------------------------------------------------------
    def fire(self, origin: Vector2, angle: float, owner: int, owner_vehicle: int | None,
             from_player: bool, base_vel: Vector2) -> Bullet | None:
        s = self.s
        if len(s.bullets) >= config.MAX_BULLETS:
            return None
        vel = forward(angle) * config.BULLET_SPEED + base_vel
        b = Bullet(origin, vel, owner, owner_vehicle, from_player)
        s.bullets.append(b)
        s.effects.append(Effect("flash", origin, angle, 0.06))
        s.emit_sound("gunshot", origin)
        self.scare(origin, config.FLEE_RADIUS)
        return b

    def fire_player(self) -> Bullet | None:
        p = self.s.player
        if p.in_vehicle and p.vehicle is not None:
            v = p.vehicle
            origin = v.pos + forward(v.angle) * (v.half_l + 6)
            return self.fire(origin, v.angle, p.id, v.id, True, forward(v.angle) * max(0.0, v.speed))
        origin = p.pos + forward(p.angle) * 10
        return self.fire(origin, p.angle, p.id, None, True, Vector2())

    def scare(self, source: Vector2, radius: float) -> None:
        r2 = radius * radius
        for ped in self.s.peds:
            if ped.alive and ped.pos.distance_squared_to(source) <= r2:
                ped.scare(source)

    # -- bullets ------------------------------------------------------------------------
    def update_bullets(self, dt: float) -> None:
        s = self.s
        city = s.city
        sub = dt / self.SUBSTEPS
        for b in s.bullets:
            b.ttl -= dt
            if b.ttl <= 0:
                b.dead = True
                continue
            for _ in range(self.SUBSTEPS):
                b.pos += b.vel * sub
                tx, ty = city.to_tile(b.pos.x, b.pos.y)
                if city.stops_bullet(tx, ty):
                    b.dead = True
                    s.effects.append(Effect("spark", b.pos, 0.0, 0.12))
                    break
                if self._hit_person(b) or self._hit_vehicle(b):
                    b.dead = True
                    break
        s.bullets = [b for b in s.bullets if not b.dead]

    def _hit_person(self, b: Bullet) -> bool:
        s = self.s
        for person in s.phash.query_radius(b.pos.x, b.pos.y, 16):
            if person.id == b.owner or not person.alive:
                continue
            if person.pos.distance_squared_to(b.pos) > (person.radius + 2) ** 2:
                continue
            if person is s.player:
                if s.player.take_damage(config.BULLET_DAMAGE_PERSON):
                    s.on_player_killed()
                return True
            downed = person.hurt(config.BULLET_DAMAGE_PERSON)
            if isinstance(person, Officer):
                if b.from_player:
                    s.report_crime("officer_shot", person.id)
            elif isinstance(person, Pedestrian):
                person.scare(b.pos)
                if b.from_player:
                    s.report_crime("ped_shot", person.id)
            if downed:
                person.vel = Vector2()
            return True
        return False

    def _hit_vehicle(self, b: Bullet) -> bool:
        s = self.s
        for v in s.vhash.query_radius(b.pos.x, b.pos.y, 28):
            if v.id == b.owner_vehicle or not v.alive:
                continue
            if not point_in_obb(b.pos, v.pos, v.angle, v.half_w, v.half_l):
                continue
            v.damage(config.BULLET_DAMAGE_VEHICLE, "player" if b.from_player else "police")
            s.effects.append(Effect("spark", b.pos, 0.0, 0.1))
            if b.from_player and v.police_unit is not None:
                s.report_crime("police_hit", v.id)
            return True
        return False

    # -- explosions ---------------------------------------------------------------------------
    def explode(self, v) -> None:
        s = self.s
        pos = Vector2(v.pos)
        s.effects.append(Effect("explosion", pos, 0.0, 0.8))
        s.emit_sound("explosion", pos)
        self.scare(pos, config.FLEE_RADIUS)
        if v.last_damager == "player":
            s.report_crime("vehicle_destroyed", v.id)
        if v.driver is Driver.AI:
            v.driver = Driver.NONE
            v.ai = None
        r2 = config.EXPLOSION_RADIUS ** 2
        player = s.player
        if player.in_vehicle and player.vehicle is v:
            player.health = 0
            s.on_player_killed()
        elif player.active and not player.in_vehicle and player.pos.distance_squared_to(pos) <= r2:
            if player.take_damage(config.EXPLOSION_DAMAGE):
                s.on_player_killed()
        for person in list(s.peds) + list(s.dispatch.all_officers()):
            if person.alive and person.pos.distance_squared_to(pos) <= r2:
                person.hurt(config.EXPLOSION_DAMAGE)
        for other in s.vehicles:
            if other is not v and other.alive and other.pos.distance_squared_to(pos) <= r2:
                other.damage(config.EXPLOSION_VEHICLE_DAMAGE, v.last_damager)

    def process_vehicle_events(self) -> None:
        for v in list(self.s.vehicles):
            if v.exploded_now:
                v.exploded_now = False
                self.explode(v)

    def update_effects(self, dt: float) -> None:
        s = self.s
        for e in s.effects:
            e.age += dt
        s.effects = [e for e in s.effects if e.age < e.ttl]

