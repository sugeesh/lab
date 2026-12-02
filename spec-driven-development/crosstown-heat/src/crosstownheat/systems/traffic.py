"""AI traffic: lane-following drivers and spawning cars/bikes around the player."""

import math
import random

from pygame.math import Vector2

from .. import config
from ..entities.vehicle import VEHICLE_TYPES, Driver, Vehicle
from ..world.geometry import angle_diff, angle_of, clamp, forward, right

MODEL_WEIGHTS = (("compact", 0.30), ("sedan", 0.38), ("sports", 0.17), ("bike", 0.15))


def pick_model(rng: random.Random) -> str:
    r = rng.random()
    acc = 0.0
    for name, w in MODEL_WEIGHTS:
        acc += w
        if r <= acc:
            return name
    return MODEL_WEIGHTS[-1][0]


def steer_towards(v: Vehicle, target: Vector2, gain: float = 2.6) -> float:
    diff = angle_diff(angle_of(target - v.pos), v.angle)
    if v.speed < -5:
        diff = -diff
    return clamp(diff * gain, -1.0, 1.0)


class LaneDriver:
    """Drives a vehicle along right-hand lanes, turning randomly at junctions."""

    def __init__(self, graph, a: int, b: int, rng: random.Random, cruise: float):
        self.graph = graph
        self.rng = rng
        self.a, self.b = a, b
        self.next = graph.random_turn(a, b, rng)
        self.cruise = cruise
        self.stuck = 0.0
        self.reverse = 0.0
        self.blocked = 0.0
        self.ghost = 0.0
        self.reverse_steer = 0.6

    def _reacquire(self, v: Vehicle) -> None:
        a, b, _ = self.graph.nearest_edge_point(v.pos)
        d = (self.graph.nodes[b] - self.graph.nodes[a])
        if d.dot(forward(v.angle)) < 0:
            a, b = b, a
        self.a, self.b = a, b
        self.next = self.graph.random_turn(a, b, self.rng)

    def control(self, v: Vehicle, session, dt: float) -> None:
        g = self.graph
        c = v.controls
        if self.reverse > 0:
            self.reverse -= dt
            c.throttle, c.steer, c.handbrake = -1.0, self.reverse_steer, False
            return

        s, e, d = g.lane_points(self.a, self.b)
        if v.pos.distance_to(g.nodes[self.b]) < 46:
            self.a, self.b = self.b, self.next
            self.next = g.random_turn(self.a, self.b, self.rng)
            s, e, d = g.lane_points(self.a, self.b)

        length = (e - s).length()
        along = (v.pos - s).dot(d)
        lateral = abs((v.pos - s).dot(Vector2(-d.y, d.x)))
        if lateral > 160 or along < -160 or along > length + 160:
            self._reacquire(v)
            return

        look = along + 70
        if look <= length:
            target = s + d * look
        else:
            ns, _ne, nd = g.lane_points(self.b, self.next)
            target = ns + nd * (look - length)

        desired = self.cruise
        _ns, _ne, nd = g.lane_points(self.b, self.next)
        turning = nd.dot(d) < 0.9
        to_end = length - along
        if turning and to_end < 170:
            desired = min(desired, 95.0)

        if self.ghost > 0:
            self.ghost -= dt
        elif session is not None:
            if self._obstacle_ahead(v, session) or self._junction_busy(v, session, to_end):
                desired = 0.0

        if desired == 0.0:
            self.blocked += dt
            if self.blocked > 6.0:
                self.ghost = 1.5     # break deadlocks: push through for a moment
                self.blocked = 0.0
        else:
            self.blocked = 0.0

        c.steer = steer_towards(v, target)
        spd = v.speed
        if desired <= 0.0:
            c.throttle = -1.0 if spd > 4 else 0.0
            c.handbrake = spd <= 4
        elif spd < desired - 8:
            c.throttle, c.handbrake = 1.0, False
        elif spd > desired + 15:
            c.throttle, c.handbrake = -0.6, False
        else:
            c.throttle, c.handbrake = 0.0, False

        if desired > 0 and abs(spd) < 10:
            self.stuck += dt
            if self.stuck > 2.5:
                self.stuck = 0.0
                self.reverse = 0.8
                self.reverse_steer = -c.steer if abs(c.steer) > 0.1 else 0.6
        else:
            self.stuck = 0.0

    def _obstacle_ahead(self, v: Vehicle, session) -> bool:
        fwd = forward(v.angle)
        rgt = right(v.angle)
        reach = 60 + max(0.0, v.speed) * 0.35
        p = v.pos
        for o in session.vhash.query_radius(p.x, p.y, reach + 30):
            if o is v:
                continue
            rel = o.pos - p
            fa = rel.dot(fwd)
            if 0 < fa < reach + o.half_l and abs(rel.dot(rgt)) < 20:
                return True
        for o in session.phash.query_radius(p.x, p.y, 70):
            rel = o.pos - p
            fa = rel.dot(fwd)
            if 0 < fa < v.half_l + 40 and abs(rel.dot(rgt)) < v.half_w + 8:
                return True
        return False

    def _junction_busy(self, v: Vehicle, session, to_end: float) -> bool:
        if not (40 < to_end < 110):
            return False
        node = self.graph.nodes[self.b]
        for o in session.vhash.query_radius(node.x, node.y, 64):
            if o is v or not o.alive:
                continue
            if o.pos.distance_to(node) < 58 and abs(o.speed) > 5:
                return True
        return False


def find_parking_spot(city, near: Vector2, rng: random.Random, rmin: float, rmax: float,
                      vehicles=(), tries: int = 40):
    """A sidewalk tile beside a straight road where a car can sit parallel to the kerb."""
    t = city.tile
    for _ in range(tries):
        ang = rng.random() * math.tau
        dist = rng.uniform(rmin, rmax)
        p = near + Vector2(math.cos(ang), math.sin(ang)) * dist
        tx, ty = city.to_tile(p.x, p.y)
        if city.char(tx, ty) != ",":
            continue
        ew = city.is_road(tx + 1, ty) or city.is_road(tx - 1, ty)
        ns = city.is_road(tx, ty + 1) or city.is_road(tx, ty - 1)
        if ew == ns:
            continue  # corner or not next to a road
        angle = 0.0 if ew else math.pi / 2
        if rng.random() < 0.5:
            angle += math.pi
        pos = Vector2((tx + 0.5) * t, (ty + 0.5) * t)
        if any(v.pos.distance_squared_to(pos) < 60 * 60 for v in vehicles):
            continue
        return pos, angle
    return None


class TrafficSystem:
    def __init__(self, session):
        self.s = session

    @staticmethod
    def cruise_for(model: str) -> float:
        return min(VEHICLE_TYPES[model].top_speed * 0.48, 175.0)

    def nearby_edges(self, radius: float) -> list[tuple[int, int]]:
        """Streets with at least part of them within `radius` of the player."""
        g = self.s.graph
        c = self.s.focus()
        out = []
        for a, b in g.edges:
            pa, pb = g.nodes[a], g.nodes[b]
            ab = pb - pa
            t = max(0.0, min(1.0, (c - pa).dot(ab) / ab.length_squared()))
            if (pa + ab * t).distance_squared_to(c) <= radius * radius:
                out.append((a, b))
        return out

    def spawn_moving(self, pos_filter, model: str | None = None, radius: float | None = None) -> Vehicle | None:
        s = self.s
        g = s.graph
        rng = s.rng
        edges = self.nearby_edges(radius or config.SPAWN_RING[1])
        if not edges:
            return None
        for _ in range(20):
            a, b = rng.choice(edges)
            if rng.random() < 0.5:
                a, b = b, a
            p, d = g.lane_point(a, b, rng.uniform(0.15, 0.8))
            if not pos_filter(p):
                continue
            if any(v.pos.distance_squared_to(p) < 70 * 70 for v in s.vehicles):
                continue
            m = model or pick_model(rng)
            v = Vehicle(m, p, angle_of(d), color=rng.randrange(10))
            v.driver = Driver.AI
            v.ai = LaneDriver(g, a, b, rng, self.cruise_for(m))
            v.vel = d * v.ai.cruise * 0.8
            s.vehicles.append(v)
            return v
        return None

    def spawn_parked(self, near: Vector2, rmin: float, rmax: float, pos_filter=None) -> Vehicle | None:
        s = self.s
        spot = find_parking_spot(s.city, near, s.rng, rmin, rmax, s.vehicles)
        if spot is None:
            return None
        pos, angle = spot
        if pos_filter is not None and not pos_filter(pos):
            return None
        model = pick_model(s.rng)
        v = Vehicle(model, pos, angle, color=s.rng.randrange(10))
        v.parked = True
        s.vehicles.append(v)
        return v

    def _in_ring(self, rmin: float, rmax: float):
        center = self.s.focus()

        def ok(p: Vector2) -> bool:
            d2 = p.distance_squared_to(center)
            return rmin * rmin <= d2 <= rmax * rmax and not self.s.in_view(p)
        return ok

    def _in_radius(self, rmin: float, rmax: float):
        center = self.s.focus()

        def ok(p: Vector2) -> bool:
            d2 = p.distance_squared_to(center)
            return rmin * rmin <= d2 <= rmax * rmax
        return ok

    def spawn_initial(self) -> None:
        for _ in range(config.TRAFFIC_TARGET):
            self.spawn_moving(self._in_radius(160, config.SPAWN_RING[1]))
        for _ in range(config.PARKED_TARGET):
            self.spawn_parked(self.s.focus(), 150, config.SPAWN_RING[1])

    def drive(self, dt: float) -> None:
        for v in self.s.vehicles:
            if v.ai is not None and v.driver is Driver.AI and v.alive:
                v.ai.control(v, self.s, dt)

    def populate(self) -> None:
        s = self.s
        center = s.focus()
        far2 = config.DESPAWN_DIST ** 2
        keep = []
        for v in s.vehicles:
            d2 = v.pos.distance_squared_to(center)
            if v.driver is Driver.PLAYER or v.police_unit is not None:
                keep.append(v)
            elif not v.alive and v.wreck_timer > config.WRECK_DESPAWN_TIME and not s.in_view(v.pos):
                continue
            elif d2 > far2:
                continue
            else:
                keep.append(v)
        s.vehicles = keep

        moving = sum(1 for v in s.vehicles if v.driver is Driver.AI and v.police_unit is None)
        parked = sum(1 for v in s.vehicles if v.parked)
        ring = self._in_ring(*config.SPAWN_RING)
        for _ in range(4):
            if moving >= config.TRAFFIC_TARGET or len(s.vehicles) >= config.MAX_VEHICLES:
                break
            if self.spawn_moving(ring):
                moving += 1
        if parked < config.PARKED_TARGET and len(s.vehicles) < config.MAX_VEHICLES:
            self.spawn_parked(center, *config.SPAWN_RING, pos_filter=lambda p: not s.in_view(p))
