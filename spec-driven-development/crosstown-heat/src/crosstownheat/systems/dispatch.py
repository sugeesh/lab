"""Police dispatch: spawning units to match the wanted level, pursuit and roadblocks."""

from pygame.math import Vector2

from .. import config
from ..entities.pedestrian import Mood
from ..entities.police import PoliceUnit, UnitMode
from ..entities.vehicle import Driver
from ..world.geometry import angle_diff, angle_of, clamp, forward
from .collisions import line_of_sight
from .traffic import LaneDriver


class PoliceDispatch:
    def __init__(self, session):
        self.s = session
        self.units: list[PoliceUnit] = []
        self.spawn_cooldown = 0.0
        self.replace_wait = 0.0
        self.roadblock_cooldown = 0.0
        self.any_sees = False

    # -- queries ----------------------------------------------------------------------
    def chasing_units(self) -> list[PoliceUnit]:
        return [u for u in self.units if u.alive and not u.roadblock and u.mode is not UnitMode.PATROL]

    def all_officers(self):
        for u in self.units:
            yield from u.officers
        yield from self.s.stray_officers

    def can_see(self, pos: Vector2, target: Vector2) -> bool:
        if pos.distance_squared_to(target) > config.SIGHT_RANGE ** 2:
            return False
        return line_of_sight(self.s.city, pos, target)

    def player_seen(self) -> bool:
        return self.any_sees

    # -- spawning -----------------------------------------------------------------------
    def _spawn_unit(self) -> PoliceUnit | None:
        """Spawn off-screen at a junction a short drive away, so the chase starts quickly (SC-005)."""
        s = self.s
        target = s.focus()
        g = s.graph
        hops = g.hops_from(g.nearest_node(target))
        candidates = []
        for max_hops in (2, 3, 5):
            candidates = [i for i, h in hops.items()
                          if 1 <= h <= max_hops and not s.in_view(g.nodes[i])
                          and g.nodes[i].distance_squared_to(target) >= 450 ** 2]
            if candidates:
                break
        if not candidates:
            return None
        s.rng.shuffle(candidates)
        candidates.sort(key=lambda i: hops[i])
        for idx in candidates[:8]:
            p = g.nodes[idx]
            if any(v.pos.distance_squared_to(p) < 60 ** 2 for v in s.vehicles):
                continue
            unit = PoliceUnit(Vector2(p), angle_of(target - p), s.rng)
            self.units.append(unit)
            s.vehicles.append(unit.vehicle)
            return unit
        return None

    def spawn_unit_at(self, pos: Vector2, angle: float) -> PoliceUnit:
        unit = PoliceUnit(Vector2(pos), angle, self.s.rng)
        self.units.append(unit)
        self.s.vehicles.append(unit.vehicle)
        return unit

    def _make_roadblock(self) -> None:
        s = self.s
        p = s.focus()
        heading = s.focus_velocity()
        if heading.length_squared() < 40 * 40:
            return
        h = heading.normalize()
        best = None
        for n in s.graph.nodes:
            rel = n - p
            d = rel.length()
            if 500 < d < 1100 and rel.dot(h) / d > 0.8:
                if best is None or d < best.distance_to(p):
                    best = n
        if best is None:
            return
        perp = Vector2(-h.y, h.x)
        ang = angle_of(perp)
        for side in (-1, 1):
            unit = self.spawn_unit_at(best + perp * side * 24, ang)
            unit.mode = UnitMode.ROADBLOCK
            unit.roadblock = True
        self.roadblock_cooldown = config.ROADBLOCK_COOLDOWN

    def clear(self) -> None:
        s = self.s
        ids = {u.vehicle.id for u in self.units}
        s.vehicles = [v for v in s.vehicles if v.id not in ids or v.driver is Driver.PLAYER]
        for u in self.units:
            u.vehicle.police_unit = None
        self.units.clear()
        s.stray_officers.clear()
        self.spawn_cooldown = 0.0
        self.replace_wait = 0.0
        self.any_sees = False

    # -- per tick ----------------------------------------------------------------------
    def update(self, dt: float) -> None:
        s = self.s
        stars = s.wanted.stars
        self.spawn_cooldown = max(0.0, self.spawn_cooldown - dt)
        self.replace_wait = max(0.0, self.replace_wait - dt)
        self.roadblock_cooldown = max(0.0, self.roadblock_cooldown - dt)

        # units whose car blew up: officers on foot become strays, unit is gone
        for u in list(self.units):
            if not u.alive:
                s.stray_officers.extend(o for o in u.officers if o.alive)
                u.officers.clear()
                u.vehicle.police_unit = None
                self.units.remove(u)
                self.replace_wait = config.POLICE_REPLACE_DELAY

        if stars > 0:
            for u in self.units:
                if u.mode is UnitMode.PATROL:
                    u.mode = UnitMode.PURSUE
                    u.lane = None
                    u.vehicle.siren_on = True
            if (len(self.chasing_units()) < s.wanted.quota() and self.spawn_cooldown <= 0
                    and self.replace_wait <= 0):
                if self._spawn_unit():
                    self.spawn_cooldown = config.POLICE_SPAWN_GAP
            if (stars >= config.ROADBLOCK_STARS and self.roadblock_cooldown <= 0
                    and not any(u.roadblock for u in self.units) and s.player.in_vehicle):
                self._make_roadblock()
        else:
            for u in self.units:
                if u.mode is not UnitMode.PATROL:
                    u.mode = UnitMode.PATROL
                    u.roadblock = False
                    u.vehicle.siren_on = False

        target = s.focus()
        self.any_sees = False
        for u in list(self.units):
            u.sees_player = s.player.active and (
                self.can_see(u.vehicle.pos, target)
                or any(self.can_see(o.pos, target) for o in u.officers if o.alive))
            self.any_sees = self.any_sees or u.sees_player
            self._drive_unit(u, dt)
            if u.mode is UnitMode.PATROL and u.vehicle.pos.distance_to(target) > 1100 \
                    and not s.in_view(u.vehicle.pos) and not u.officers:
                self._remove_unit(u)

        for o in list(self.all_officers()):
            self._update_officer(o, dt)
            if o.alive and s.player.active and self.can_see(o.pos, target):
                self.any_sees = True
        s.stray_officers = [o for o in s.stray_officers
                            if not (o.mood is Mood.DOWN and o.down_timer >= config.DOWN_TIME)
                            and o.pos.distance_to(target) < config.DESPAWN_DIST]
        for u in self.units:
            u.officers = [o for o in u.officers
                          if not (o.mood is Mood.DOWN and o.down_timer >= config.DOWN_TIME)]

    def _remove_unit(self, u: PoliceUnit) -> None:
        if u in self.units:
            self.units.remove(u)
        u.vehicle.police_unit = None
        if u.vehicle.driver is not Driver.PLAYER:
            self.s.vehicles = [v for v in self.s.vehicles if v is not u.vehicle]

    # -- driving -----------------------------------------------------------------------
    def _drive_unit(self, u: PoliceUnit, dt: float) -> None:
        s = self.s
        v = u.vehicle
        c = v.controls
        if v.driver is Driver.PLAYER:
            # the player stole this police car: the unit is finished
            self.units.remove(u)
            v.police_unit = None
            v.siren_on = False
            return
        if not v.alive:
            return
        if v.driver is Driver.NONE:
            v.driver = Driver.AI
        target = s.focus()
        dist = v.pos.distance_to(target)

        if u.mode is UnitMode.PATROL:
            if u.officers:
                c.throttle, c.steer, c.handbrake = 0.0, 0.0, True
                return
            if u.lane is None:
                a, b, _ = s.graph.nearest_edge_point(v.pos)
                u.lane = LaneDriver(s.graph, a, b, s.rng, 150.0)
                u.lane._reacquire(v)
            u.lane.control(v, s, dt)
            return

        if u.mode is UnitMode.ROADBLOCK:
            c.throttle, c.steer, c.handbrake = 0.0, 0.0, True
            rel = v.pos - target
            vel = s.focus_velocity()
            passed = vel.length_squared() > 1 and rel.dot(vel) < 0 and dist > 400
            if dist < 250 or passed:
                u.mode = UnitMode.PURSUE
                u.roadblock = False
            return

        player = s.player
        if u.mode is UnitMode.ON_FOOT:
            c.throttle, c.steer, c.handbrake = 0.0, 0.0, True
            if not u.officers and u.officers_in_car > 0:
                u.mode = UnitMode.PURSUE
            return

        # PURSUE / RAM
        if (not player.in_vehicle and player.active and dist < config.OFFICER_DEPLOY_RANGE
                and u.officers_in_car > 0):
            c.throttle, c.steer, c.handbrake = (-1.0 if v.speed > 5 else 0.0), 0.0, abs(v.speed) <= 5
            if abs(v.speed) < 40:
                u.deploy()
                u.mode = UnitMode.ON_FOOT
            return

        if u.reverse > 0:
            u.reverse -= dt
            c.throttle, c.steer, c.handbrake = -1.0, u.reverse_steer, False
            return

        if dist < config.POLICE_DIRECT_RANGE or (u.sees_player and dist < config.SIGHT_RANGE):
            goal = target + s.focus_velocity() * 0.3
            u.mode = UnitMode.RAM if dist < 140 else UnitMode.PURSUE
        else:
            u.mode = UnitMode.PURSUE
            u.path_timer -= dt
            if u.path_timer <= 0 or not u.path:
                u.path_timer = config.POLICE_PATH_REFRESH
                u.path = self._plan_path(v, target)
            while u.path and s.graph.nodes[u.path[0]].distance_to(v.pos) < 56:
                u.path.pop(0)
            goal = s.graph.nodes[u.path[0]] if u.path else target

        diff = angle_diff(angle_of(goal - v.pos), v.angle)
        c.steer = clamp(diff * 2.8, -1.0, 1.0)
        spd = v.speed
        if abs(diff) > 1.0 and spd > 170:
            c.throttle, c.handbrake = -0.6, abs(diff) > 1.6
        else:
            c.throttle, c.handbrake = 1.0, False

        if c.throttle > 0 and abs(spd) < 12:
            u.stuck += dt
            if u.stuck > 1.2:
                u.stuck = 0.0
                u.reverse = 0.9
                u.reverse_steer = -c.steer if abs(c.steer) > 0.1 else 0.7
        else:
            u.stuck = 0.0

    def _plan_path(self, v, target: Vector2) -> list[int]:
        """Junction path that starts from either end of the street the car is on.

        Starting from the nearest junction alone makes cars that just drove through it
        turn round every refresh; instead pick the cheaper end, penalising ones behind us.
        """
        g = self.s.graph
        goal = g.nearest_node(target)
        a, b, _ = g.nearest_edge_point(v.pos)
        fwd = forward(v.angle)
        best, best_cost = [], float("inf")
        for start in (a, b):
            path = g.bfs_path(start, goal)
            if not path:
                continue
            node = g.nodes[start]
            cost = node.distance_to(v.pos) + (len(path) - 1) * 1024
            if (node - v.pos).dot(fwd) < 0:
                cost += 600   # would have to turn round
            if cost < best_cost:
                best, best_cost = path, cost
        return best

    # -- officers on foot ---------------------------------------------------------------------
    def _update_officer(self, o, dt: float) -> None:
        s = self.s
        if o.mood is Mood.DOWN:
            o.down_timer += dt
            return
        o.fire_cooldown = max(0.0, o.fire_cooldown - dt)
        player = s.player
        target = s.focus()
        unit = o.unit if o.unit in self.units else None
        stars = s.wanted.stars

        if player.active and stars > 0 and not player.in_vehicle:
            to = target - o.pos
            d = to.length()
            if d > 14:
                o.move(to, config.OFFICER_SPEED, dt)
            else:
                o.move(Vector2(), 0, dt)
                o.angle = angle_of(to) if d > 0.1 else o.angle
        elif unit is not None and unit.vehicle.alive:
            to = unit.vehicle.pos - o.pos
            if to.length() < 26:
                unit.board(o)
                return
            o.move(to, config.OFFICER_SPEED, dt)
        else:
            o.move(Vector2(), 0, dt)

        if (stars >= config.OFFICER_SHOOT_STARS and player.active and o.fire_cooldown <= 0):
            d = o.pos.distance_to(target)
            if 40 < d < config.OFFICER_FIRE_RANGE and line_of_sight(s.city, o.pos, target):
                o.angle = angle_of(target - o.pos)
                o.fire_cooldown = config.OFFICER_FIRE_INTERVAL
                spread = s.rng.uniform(-0.12, 0.12)
                s.combat.fire(o.pos + forward(o.angle) * 10, o.angle + spread, owner=o.id,
                              owner_vehicle=None, from_player=False, base_vel=Vector2())

