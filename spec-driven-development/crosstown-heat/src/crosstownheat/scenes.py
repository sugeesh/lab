"""Scripted scenes and an autopilot, used for --screenshot and --smoke-frames."""

from pygame.math import Vector2

from . import config
from .entities.vehicle import Driver, Vehicle
from .input import Action, InputState
from .session import GameSession
from .systems.traffic import LaneDriver
from .world.geometry import angle_of

SCENES = ("street", "chase")


class DemoPilot:
    """Plays the game through the normal input path: walks to a car, drives, shoots now and then."""

    def __init__(self, session: GameSession, shoot_every: float = 4.0, hop_out_every: float = 30.0):
        self.s = session
        self.shoot_every = shoot_every
        self.hop_out_every = hop_out_every
        self.lane: LaneDriver | None = None
        self.drive_time = 0.0
        self.t = 0.0
        self.enter_cooldown = 0.0

    def next_input(self) -> InputState:
        s = self.s
        p = s.player
        dt = config.DT
        self.t += dt
        self.enter_cooldown = max(0.0, self.enter_cooldown - dt)
        held: set[Action] = set()
        pressed: set[Action] = set()
        if not p.active:
            self.lane = None
            return InputState(held, pressed)

        if p.in_vehicle and p.vehicle is not None:
            v = p.vehicle
            if self.lane is None:
                a, b, _ = s.graph.nearest_edge_point(v.pos)
                self.lane = LaneDriver(s.graph, a, b, s.rng, 230.0)
                self.lane._reacquire(v)
            self.lane.control(v, s, dt)
            c = v.controls
            if c.throttle > 0.3:
                held.add(Action.UP)
            elif c.throttle < -0.3:
                held.add(Action.DOWN)
            if c.steer > 0.25:
                held.add(Action.RIGHT)
            elif c.steer < -0.25:
                held.add(Action.LEFT)
            if c.handbrake:
                held.add(Action.HANDBRAKE)
            self.drive_time += dt
            if self.hop_out_every and self.drive_time > self.hop_out_every and abs(v.speed) < 60:
                pressed.add(Action.ENTER_EXIT)
                self.drive_time = 0.0
                self.lane = None
                self.enter_cooldown = 2.0
        else:
            self.lane = None
            target = None
            best = 700.0
            for v in s.vehicles:
                if v.can_enter() and v.driver is not Driver.PLAYER and v.police_unit is None:
                    d = v.pos.distance_to(p.pos)
                    if d < best:
                        best, target = d, v
            if target is not None:
                to = target.pos - p.pos
                if to.x > 6:
                    held.add(Action.RIGHT)
                elif to.x < -6:
                    held.add(Action.LEFT)
                if to.y > 6:
                    held.add(Action.DOWN)
                elif to.y < -6:
                    held.add(Action.UP)
                if best < 40 and self.enter_cooldown <= 0:
                    pressed.add(Action.ENTER_EXIT)
                    self.enter_cooldown = 1.0

        if self.shoot_every and (self.t % self.shoot_every) < 0.25:
            held.add(Action.FIRE)
        return InputState(held, pressed)


def _place_player_in_car(session: GameSession, model: str = "sports") -> Vehicle:
    """Put the player in a car heading east, just before a busy junction near the city centre."""
    g = session.graph
    center = Vector2(session.city.px_width / 2, session.city.px_height / 2)
    best = None
    for b, node in enumerate(g.nodes):
        if len(g.adj[b]) < 3:
            continue
        for a in g.adj[b]:
            if abs(g.nodes[a].y - node.y) < 1 and g.nodes[a].x < node.x:   # street coming from the west
                d = node.distance_to(center)
                if best is None or d < best[0]:
                    best = (d, a, b)
    _, a, b = best
    pos, d = g.lane_point(a, b, 0.72)
    v = Vehicle(model, pos, angle_of(d), color=2)
    v.vel = d * 150
    session.vehicles.append(v)
    session.player.pos = Vector2(pos)
    session.player.enter(v)
    return v


def build_scene(name: str, seed: int = 7) -> GameSession:
    if name not in SCENES:
        raise ValueError(f"unknown scene {name!r}; choose from {', '.join(SCENES)}")
    s = GameSession(seed=seed, populate=False)
    car = _place_player_in_car(s)
    s.traffic.spawn_initial()
    s.crowd.spawn_initial()
    s.auto_populate = True
    s.hint_timer = 0.0
    if name == "chase":
        for _ in range(6):  # heat 6 -> 3 stars
            s.report_crime("ped_shot", s.rng.randrange(10 ** 6))
        back = -Vector2(car.vel).normalize()
        for dist in (150, 290):
            unit = s.dispatch.spawn_unit_at(car.pos + back * dist, car.angle)
            unit.vehicle.vel = Vector2(car.vel)
        # something already on fire up the road
        ahead = [v for v in s.vehicles if v is not car and v.alive and v.police_unit is None
                 and 120 < v.pos.distance_to(car.pos) < 420]
        if ahead:
            ahead[0].damage(ahead[0].type.max_hp * 0.6, "player")
    return s


SCENE_TICKS = {"street": 150, "chase": 110}
