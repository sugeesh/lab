"""GameSession: the whole simulation, steppable headless (no window or audio needed)."""

import random
from enum import Enum

from pygame.math import Vector2

from . import config
from .entities.pedestrian import Mood, Pedestrian
from .entities.player import Player, PlayerState
from .entities.police import Officer
from .entities.vehicle import Driver
from .input import Action, InputState
from .systems.collisions import (circle_vs_obb, collide_circle_with_tiles, collide_obb_with_tiles,
                                 obb_corners, obb_vs_obb)
from .systems.combat import Combat
from .systems.crowd import CrowdSystem
from .systems.dispatch import PoliceDispatch
from .systems.traffic import TrafficSystem
from .systems.wanted import WantedLevel
from .world.citymap import CityMap
from .world.geometry import right
from .world.lanes import RoadGraph
from .world.spatial import SpatialHash


class GameState(Enum):
    PLAYING = "playing"
    PAUSED = "paused"
    MESSAGE = "message"
    QUIT = "quit"


class GameSession:
    def __init__(self, seed: int | None = None, city: CityMap | None = None, populate: bool = True):
        self.rng = random.Random(seed)
        self.city = city or CityMap.load_default()
        self.graph = RoadGraph(self.city)
        self.player = Player(self.city.center_respawn())
        self.vehicles = []
        self.peds: list[Pedestrian] = []
        self.stray_officers = []
        self.bullets = []
        self.effects = []
        self.sound_events: list[tuple[str, Vector2 | None]] = []
        self.wanted = WantedLevel()
        self.combat = Combat(self)
        self.traffic = TrafficSystem(self)
        self.crowd = CrowdSystem(self)
        self.dispatch = PoliceDispatch(self)
        self.vhash = SpatialHash(128)
        self.phash = SpatialHash(128)
        self.state = GameState.PLAYING
        self._resume_state = GameState.PLAYING
        self.message: str | None = None
        self.message_timer = 0.0
        self.time = 0.0
        self.tick = 0
        self.population_timer = 0.0
        self.crime_cooldowns: dict[tuple[str, int], float] = {}
        self.crime_log: list[str] = []
        self.arrest_timer = 0.0
        self.hint_timer = 12.0
        self.just_respawned = True
        self.last_car_id: int | None = None
        self.auto_populate = populate
        view_w = config.WINDOW_SIZE[0] / config.ZOOM_MIN
        view_h = config.WINDOW_SIZE[1] / config.ZOOM_MIN
        self.view_size = (view_w, view_h)
        self.view_center = Vector2(self.player.pos)
        if populate:
            self.spawn_parked_near_player()
            self.traffic.spawn_initial()
            self.crowd.spawn_initial()
        self._rebuild_hashes()

    # -- helpers ------------------------------------------------------------------------
    def focus(self) -> Vector2:
        p = self.player
        if p.in_vehicle and p.vehicle is not None:
            return p.vehicle.pos
        return p.pos

    def focus_velocity(self) -> Vector2:
        p = self.player
        if p.in_vehicle and p.vehicle is not None:
            return p.vehicle.vel
        return p.vel

    def set_view(self, center: Vector2, size: tuple[float, float]) -> None:
        self.view_center = Vector2(center)
        self.view_size = size

    def in_view(self, p: Vector2, margin: float = 64.0) -> bool:
        w, h = self.view_size
        c = self.view_center
        return abs(p.x - c.x) <= w / 2 + margin and abs(p.y - c.y) <= h / 2 + margin

    def emit_sound(self, name: str, pos: Vector2 | None = None) -> None:
        self.sound_events.append((name, Vector2(pos) if pos is not None else None))

    def report_crime(self, kind: str, target_id: int = 0) -> None:
        key = (kind, target_id)
        if self.crime_cooldowns.get(key, -1.0) > self.time:
            return
        self.crime_cooldowns[key] = self.time + 1.0
        self.wanted.report_crime(kind)
        self.crime_log.append(kind)

    def spawn_parked_near_player(self) -> None:
        for rmin, rmax in ((60, 200), (120, 320), (200, 420)):
            if self.traffic.spawn_parked(self.player.pos, rmin, rmax):
                return

    def all_people(self):
        yield from self.peds
        yield from self.dispatch.all_officers()

    # -- state control -------------------------------------------------------------------
    def pause(self) -> None:
        if self.state in (GameState.PLAYING, GameState.MESSAGE):
            self._resume_state = self.state
            self.state = GameState.PAUSED

    def resume(self) -> None:
        if self.state is GameState.PAUSED:
            self.state = self._resume_state

    def quit(self) -> None:
        self.state = GameState.QUIT

    def on_player_killed(self) -> None:
        if self.player.state in (PlayerState.WASTED, PlayerState.BUSTED):
            return
        self._end_life(PlayerState.WASTED, "WASTED")

    def _end_life(self, state: PlayerState, text: str) -> None:
        p = self.player
        if p.in_vehicle and p.vehicle is not None:
            p.exit(self.city)
        p.state = state
        p.vel = Vector2()
        self.state = GameState.MESSAGE
        self.message = text
        self.message_timer = config.MESSAGE_TIME

    def respawn(self) -> None:
        pos = self.city.nearest_respawn(self.player.pos)
        self.player.reset(pos)
        self.wanted.clear()
        self.dispatch.clear()
        self.bullets.clear()
        self.message = None
        self.state = GameState.PLAYING
        self.arrest_timer = 0.0
        self.just_respawned = True
        self.spawn_parked_near_player()

    # -- simulation step ---------------------------------------------------------------------
    def step(self, inp: InputState | None = None) -> None:
        if self.state in (GameState.PAUSED, GameState.QUIT):
            return
        inp = inp or InputState()
        dt = config.DT
        self.time += dt
        self.tick += 1
        self.hint_timer = max(0.0, self.hint_timer - dt)

        if self.state is GameState.PLAYING and self.player.active:
            self._player_input(inp, dt)
        else:
            self.player.weapon.update(dt)

        self.traffic.drive(dt)
        self.dispatch.update(dt)
        for v in self.vehicles:
            v.update(dt)
        self._vehicle_tiles()
        self._rebuild_hashes()
        self._vehicle_vehicle()
        self._vehicle_people()
        for ped in self.peds:
            ped.update(self.city, self.rng, dt)
        # bodies fade out and are removed after a few seconds (FR-016)
        self.peds = [x for x in self.peds
                     if not (x.mood is Mood.DOWN and x.down_timer >= config.DOWN_TIME)]
        self._people_tiles()
        self._rebuild_hashes()
        self.combat.update_bullets(dt)
        self.combat.process_vehicle_events()
        self._crash_checks()
        self.wanted.update(dt, self.dispatch.player_seen())
        self._arrest_check(dt)
        self.combat.update_effects(dt)
        if self.player.in_vehicle and self.player.vehicle is not None:
            self.player.pos = Vector2(self.player.vehicle.pos)
            self.player.angle = self.player.vehicle.angle

        self.population_timer -= dt
        if self.population_timer <= 0 and self.auto_populate:
            self.population_timer = config.POPULATION_INTERVAL
            self.traffic.populate()
            self.crowd.populate()

        if self.state is GameState.MESSAGE:
            self.message_timer -= dt
            if self.message_timer <= 0:
                self.respawn()

    # -- player ----------------------------------------------------------------------------
    def _player_input(self, inp: InputState, dt: float) -> None:
        p = self.player
        p.weapon.update(dt)
        p.hop_timer = max(0.0, p.hop_timer - dt)

        if inp.was_pressed(Action.ENTER_EXIT):
            if p.in_vehicle:
                self.last_car_id = p.vehicle.id if p.vehicle else None
                p.exit(self.city)
            else:
                v = p.nearest_enterable(self.vehicles)
                if v is not None:
                    self._take_vehicle(v)

        up = inp.is_held(Action.UP)
        down = inp.is_held(Action.DOWN)
        left = inp.is_held(Action.LEFT)
        rgt = inp.is_held(Action.RIGHT)

        if p.in_vehicle and p.vehicle is not None:
            c = p.vehicle.controls
            c.throttle = (1.0 if up else 0.0) - (1.0 if down else 0.0)
            c.steer = (1.0 if rgt else 0.0) - (1.0 if left else 0.0)
            c.handbrake = inp.is_held(Action.HANDBRAKE)
            p.moving = False
        else:
            d = Vector2((1 if rgt else 0) - (1 if left else 0), (1 if down else 0) - (1 if up else 0))
            p.moving = d.length_squared() > 0
            p.move(d, config.WALK_SPEED, dt)
            if inp.was_pressed(Action.HANDBRAKE) and p.hop_timer <= 0:
                p.hop_timer = 0.35

        if inp.is_held(Action.FIRE) and p.weapon.try_fire():
            self.combat.fire_player()

    def _take_vehicle(self, v) -> None:
        p = self.player
        seen = self.dispatch.player_seen()
        if v.driver is Driver.AI:
            # pull the driver out; they run off
            driver = Pedestrian(v.pos - right(v.angle) * (v.half_w + 12), self.rng)
            driver.scare(p.pos)
            self.peds.append(driver)
            v.vel *= 0.3
        if seen and v.id != self.last_car_id:
            self.report_crime("theft_seen", v.id)
        if v.police_unit is not None:
            unit = v.police_unit
            if unit in self.dispatch.units:
                self.dispatch.units.remove(unit)
            v.police_unit = None
            v.siren_on = False
        p.enter(v)
        self.last_car_id = v.id

    # -- collisions ------------------------------------------------------------------------
    def _rebuild_hashes(self) -> None:
        self.vhash.clear()
        for v in self.vehicles:
            self.vhash.insert(v, v.pos.x, v.pos.y)
        self.phash.clear()
        for person in self.all_people():
            if person.alive:
                self.phash.insert(person, person.pos.x, person.pos.y)
        p = self.player
        if p.active and not p.in_vehicle:
            self.phash.insert(p, p.pos.x, p.pos.y)

    def _vehicle_tiles(self) -> None:
        for v in self.vehicles:
            if not v.alive and v.vel.length_squared() < 1:
                continue
            push = collide_obb_with_tiles(self.city, v.pos, v.angle, v.half_w, v.half_l)
            if push.length_squared() > 1e-6:
                n = push.normalize()
                impact = max(0.0, -v.vel.dot(n))
                v.pos += push
                v.apply_impact(n, impact)
                if impact > 120:
                    self.emit_sound("crash", v.pos)

    def _vehicle_vehicle(self) -> None:
        done = set()
        for a in self.vehicles:
            for b in self.vhash.query_radius(a.pos.x, a.pos.y, 48):
                if a is b:
                    continue
                key = (a.id, b.id) if a.id < b.id else (b.id, a.id)
                if key in done:
                    continue
                done.add(key)
                if a.pos.distance_squared_to(b.pos) > (a.half_l + b.half_l) ** 2:
                    continue
                mtv = obb_vs_obb(obb_corners(a.pos, a.angle, a.half_w, a.half_l), a.angle,
                                 obb_corners(b.pos, b.angle, b.half_w, b.half_l), b.angle)
                if mtv is None:
                    continue
                a.pos += mtv * 0.5
                b.pos -= mtv * 0.5
                if mtv.length_squared() < 1e-9:
                    continue
                n = mtv.normalize()
                rel = (a.vel - b.vel).dot(n)
                if rel < 0:
                    j = -rel * 0.6
                    a.vel += n * j
                    b.vel -= n * j
                    impact = -rel
                    a.last_impact = max(a.last_impact, impact)
                    b.last_impact = max(b.last_impact, impact)
                    if impact > 90:
                        a.damage((impact - 90) * 0.1, "player" if b.driver is Driver.PLAYER else None)
                        b.damage((impact - 90) * 0.1, "player" if a.driver is Driver.PLAYER else None)
                    if impact > 120:
                        self.emit_sound("crash", (a.pos + b.pos) / 2)
                    if impact > 60:
                        for mine, other in ((a, b), (b, a)):
                            if (mine.driver is Driver.PLAYER and other.police_unit is not None
                                    and abs(mine.speed) >= abs(other.speed)):
                                self.report_crime("police_hit", other.id)

    def _vehicle_people(self) -> None:
        p = self.player
        for v in self.vehicles:
            speed = v.vel.length()
            for person in self.phash.query_radius(v.pos.x, v.pos.y, v.half_l + 10):
                if not person.alive:
                    continue
                push = circle_vs_obb(person.pos, person.radius, v.pos, v.angle, v.half_w, v.half_l)
                if push is None:
                    continue
                person.pos += push
                if speed < config.RUNOVER_MIN_SPEED:
                    continue
                dmg = min(config.RUNOVER_MAX, speed * config.RUNOVER_FACTOR)
                v.vel *= 0.97
                if person is p:
                    if p.take_damage(dmg):
                        self.on_player_killed()
                    continue
                downed = person.hurt(dmg)
                if v.driver is Driver.PLAYER:
                    kind = "officer_shot" if isinstance(person, Officer) else "ped_runover"
                    self.report_crime(kind, person.id)
                if not downed and isinstance(person, Pedestrian):
                    person.scare(v.pos)

    def _people_tiles(self) -> None:
        people = [x for x in self.all_people() if x.alive]
        if self.player.active and not self.player.in_vehicle:
            people.append(self.player)
        for person in people:
            push = collide_circle_with_tiles(self.city, person.pos, person.radius)
            if push.length_squared() > 0:
                person.pos += push
            # never leave the map
            person.pos.x = min(max(person.pos.x, 8), self.city.px_width - 8)
            person.pos.y = min(max(person.pos.y, 8), self.city.px_height - 8)

    def _crash_checks(self) -> None:
        p = self.player
        if p.in_vehicle and p.vehicle is not None:
            v = p.vehicle
            if v.is_bike and v.last_impact > config.BIKE_THROW_SPEED:
                p.exit(self.city)
                if p.take_damage(config.HARD_CRASH_DAMAGE):
                    self.on_player_killed()
            elif v.last_impact > config.HARD_CRASH_SPEED:
                if p.take_damage(config.HARD_CRASH_DAMAGE):
                    self.on_player_killed()
        for v in self.vehicles:
            v.last_impact = 0.0

    def _arrest_check(self, dt: float) -> None:
        p = self.player
        if (self.state is not GameState.PLAYING or not p.active or p.in_vehicle
                or self.wanted.stars == 0 or p.moving):
            self.arrest_timer = 0.0
            return
        near = any(o.alive and o.pos.distance_to(p.pos) <= config.ARREST_RANGE
                   for o in self.dispatch.all_officers())
        if near:
            self.arrest_timer += dt
            if self.arrest_timer >= config.ARREST_TIME:
                self._end_life(PlayerState.BUSTED, "BUSTED")
        else:
            self.arrest_timer = 0.0
