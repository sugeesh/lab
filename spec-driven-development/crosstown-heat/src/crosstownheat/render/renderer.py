"""Draws the world: chunked map, people, vehicles, effects, then scales for camera zoom."""

import math
import random
from collections import OrderedDict

import pygame
from pygame.math import Vector2

from .. import config
from ..entities.pedestrian import Mood
from ..entities.player import PlayerState
from ..entities.vehicle import DamageState
from ..world.geometry import forward
from . import sprites
from .sprites import SpriteBank


class Particle:
    __slots__ = ("pos", "vel", "age", "ttl", "size", "color")

    def __init__(self, pos, vel, ttl, size, color):
        self.pos = Vector2(pos)
        self.vel = Vector2(vel)
        self.age = 0.0
        self.ttl = ttl
        self.size = size
        self.color = color


class Renderer:
    MAX_CHUNKS = 64

    def __init__(self, city):
        self.city = city
        self.bank = SpriteBank()
        self.chunks: OrderedDict = OrderedDict()
        self.roof_color = self._building_regions()
        self.tile_keys = [[self._tile_key(x, y) for x in range(city.width)] for y in range(city.height)]
        self.world_surf: pygame.Surface | None = None
        self.particles: list[Particle] = []
        self.prng = random.Random(42)
        self.glow = {}
        g = pygame.Surface((48, 48), pygame.SRCALPHA)
        for r in range(16, 0, -2):
            pygame.draw.circle(g, (255, 150, 40, int(34 * (1 - r / 16))), (24, 24), r)
        self.glow["fire"] = g
        # soft red / blue light pooling on the road around police cars
        self.halo = {}
        for col in ((255, 40, 40), (50, 100, 255)):
            h = pygame.Surface((56, 56), pygame.SRCALPHA)
            for r in range(28, 0, -4):
                pygame.draw.circle(h, (*col, int(80 * (1 - r / 28)) + 10), (28, 28), r)
            self.halo[col] = h

    # -- map tiles ---------------------------------------------------------------------------
    def _building_regions(self) -> dict[tuple[int, int], int]:
        """Give every connected building its own roof colour."""
        c = self.city
        colors: dict[tuple[int, int], int] = {}
        region = 0
        for y in range(c.height):
            for x in range(c.width):
                if c.char(x, y) != "#" or (x, y) in colors:
                    continue
                col = (region * 5 + 3) % len(sprites.ROOF_COLORS)
                region += 1
                stack = [(x, y)]
                colors[(x, y)] = col
                while stack:
                    cx, cy = stack.pop()
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if (nx, ny) not in colors and c.char(nx, ny) == "#":
                            colors[(nx, ny)] = col
                            stack.append((nx, ny))
        return colors

    def _tile_key(self, x: int, y: int):
        c = self.city
        ch = c.char(x, y)
        if ch == "+":
            return ("road", "junction")
        if ch == ".":
            if c.is_road(x - 1, y) and c.is_road(x + 1, y) and not (c.is_road(x, y - 1) and c.is_road(x, y + 1)):
                kind = "h_top" if c.is_road(x, y + 1) else "h_bot"
                if c.char(x - 1, y) == "+" or c.char(x + 1, y) == "+":
                    kind += "_cw"
            else:
                kind = "v_left" if c.is_road(x + 1, y) else "v_right"
                if c.char(x, y - 1) == "+" or c.char(x, y + 1) == "+":
                    kind += "_cw"
            return ("road", kind)
        if ch in (",", "S"):
            mask = (1 if c.is_road(x, y - 1) else 0) | (2 if c.is_road(x + 1, y) else 0) \
                | (4 if c.is_road(x, y + 1) else 0) | (8 if c.is_road(x - 1, y) else 0)
            return ("sidewalk", mask)
        if ch == "#":
            def b(xx, yy):
                return c.char(xx, yy) == "#"
            mask = (0 if b(x, y - 1) else 1) | (0 if b(x + 1, y) else 2) \
                | (0 if b(x, y + 1) else 4) | (0 if b(x - 1, y) else 8)
            color = self.roof_color.get((x, y), 0)
            h = (x * 73856093) ^ (y * 19349663)
            deco = (h >> 3) % 4 if (h % 9 == 0 and mask == 0) else 0
            return ("roof", color, mask, deco)
        if ch == "~":
            return ("water", (x + y) % 2)
        if ch == "X":
            return ("wall",)
        if ch == "P":
            h = (x * 92821) ^ (y * 68917)
            return ("park", h % 5 == 0, h % 4)
        return ("road", "junction")

    def _chunk(self, cx: int, cy: int) -> pygame.Surface:
        key = (cx, cy)
        surf = self.chunks.get(key)
        if surf is not None:
            self.chunks.move_to_end(key)
            return surf
        size = config.CHUNK_PX
        t = self.city.tile
        per = size // t
        surf = pygame.Surface((size, size)).convert() if pygame.display.get_surface() else pygame.Surface((size, size))
        for ty in range(per):
            for tx in range(per):
                X, Y = cx * per + tx, cy * per + ty
                if 0 <= X < self.city.width and 0 <= Y < self.city.height:
                    surf.blit(self.bank.get(self.tile_keys[Y][X]), (tx * t, ty * t))
                else:
                    surf.blit(self.bank.get(("water", (X + Y) % 2)), (tx * t, ty * t))
        self.chunks[key] = surf
        if len(self.chunks) > self.MAX_CHUNKS:
            self.chunks.popitem(last=False)
        return surf

    # -- particles -----------------------------------------------------------------------------
    def _update_particles(self, session, dt: float) -> None:
        for v in session.vehicles:
            if not session.in_view(v.pos):
                continue
            rear = v.pos - forward(v.angle) * (v.half_l * 0.2)
            if v.state is DamageState.SMOKING and self.prng.random() < dt * 14:
                self.particles.append(Particle(rear, (self.prng.uniform(-10, 10), self.prng.uniform(-30, -10)),
                                               1.2, 5, (120, 120, 120)))
            elif v.state is DamageState.BURNING:
                if self.prng.random() < dt * 30:
                    self.particles.append(Particle(rear + Vector2(self.prng.uniform(-6, 6), self.prng.uniform(-6, 6)),
                                                   (self.prng.uniform(-14, 14), self.prng.uniform(-50, -20)),
                                                   0.5, 5, (255, 140, 30)))
                if self.prng.random() < dt * 18:
                    self.particles.append(Particle(rear, (self.prng.uniform(-14, 14), self.prng.uniform(-40, -15)),
                                                   1.4, 7, (60, 60, 60)))
            elif not v.alive and v.wreck_timer < 12 and self.prng.random() < dt * 6:
                self.particles.append(Particle(v.pos, (self.prng.uniform(-8, 8), self.prng.uniform(-25, -10)),
                                               1.6, 6, (50, 50, 50)))
        for e in session.effects:
            if e.kind == "explosion" and e.age < 0.05:
                for _ in range(26):
                    a = self.prng.random() * math.tau
                    sp = self.prng.uniform(40, 220)
                    col = self.prng.choice([(255, 200, 60), (255, 120, 30), (90, 80, 70)])
                    self.particles.append(Particle(e.pos, (math.cos(a) * sp, math.sin(a) * sp),
                                                   self.prng.uniform(0.4, 1.0), self.prng.randint(4, 9), col))
        for p in self.particles:
            p.age += dt
            p.pos += p.vel * dt
            p.vel *= 0.96
        self.particles = [p for p in self.particles if p.age < p.ttl][-600:]

    # -- drawing -----------------------------------------------------------------------------
    def _person_key(self, person, frame: int):
        look = person.look
        if look[0] == "player":
            return ("person", sprites.PLAYER_SHIRT, sprites.SKIN_TONES[1], frame, None)
        if look[0] == "officer":
            return ("person", sprites.POLICE_UNIFORM, sprites.SKIN_TONES[0], frame, sprites.POLICE_UNIFORM)
        return ("person", sprites.SHIRT_COLORS[look[0] % len(sprites.SHIRT_COLORS)],
                sprites.SKIN_TONES[look[1] % len(sprites.SKIN_TONES)], frame, None)

    def _down_key(self, person):
        k = self._person_key(person, 0)
        return ("down", k[1], k[2])

    def _vehicle_key(self, v, time: float):
        model = v.type.name
        if not v.alive:
            return ("wreck", "bike" if v.is_bike else model)
        if v.is_bike:
            return ("bike", v.color)
        frame = int(time * 5) % 2 if v.siren_on else 0
        return ("car", model, v.color, frame)

    def draw(self, screen: pygame.Surface, session, camera, dt: float) -> None:
        sw, sh = screen.get_size()
        camera.screen_size = (sw, sh)
        vw, vh = camera.view_size()
        vw_i, vh_i = int(math.ceil(vw)) + 1, int(math.ceil(vh)) + 1
        max_w, max_h = int(sw / config.ZOOM_MIN) + 2, int(sh / config.ZOOM_MIN) + 2
        if self.world_surf is None or self.world_surf.get_size() != (max_w, max_h):
            self.world_surf = pygame.Surface((max_w, max_h))
        surf = self.world_surf.subsurface((0, 0, min(vw_i, max_w), min(vh_i, max_h)))
        x0 = int(camera.pos.x - vw / 2)
        y0 = int(camera.pos.y - vh / 2)
        session.set_view(Vector2(camera.pos), (vw, vh))
        self._update_particles(session, dt)

        # map chunks
        cs = config.CHUNK_PX
        for cy in range(y0 // cs, (y0 + vh_i) // cs + 1):
            for cx in range(x0 // cs, (x0 + vw_i) // cs + 1):
                surf.blit(self._chunk(cx, cy), (cx * cs - x0, cy * cs - y0))

        def blit_center(img, pos):
            r = img.get_rect()
            surf.blit(img, (int(pos.x - x0 - r.width / 2), int(pos.y - y0 - r.height / 2)))

        def visible(p, m=64):
            return x0 - m <= p.x <= x0 + vw_i + m and y0 - m <= p.y <= y0 + vh_i + m

        people = list(session.peds) + list(session.dispatch.all_officers())
        # downed people with a small splat that fades out (FR-016)
        for person in people:
            if person.mood is Mood.DOWN and visible(person.pos):
                remain = config.DOWN_TIME - person.down_timer
                alpha = 255 if remain > 1.5 else max(0, int(255 * remain / 1.5))
                splat = self.bank.get(("splat", person.id % 5)).copy()
                body = self.bank.rotated(self._down_key(person), person.angle).copy()
                splat.set_alpha(alpha)
                body.set_alpha(alpha)
                blit_center(splat, person.pos)
                blit_center(body, person.pos)
        player = session.player
        if player.state is PlayerState.WASTED:
            blit_center(self.bank.get(("splat", 0)), player.pos)
            blit_center(self.bank.rotated(("down", sprites.PLAYER_SHIRT, sprites.SKIN_TONES[1]), player.angle),
                        player.pos)

        # wrecks first, then live vehicles
        vehicles = sorted((v for v in session.vehicles if visible(v.pos)), key=lambda v: v.alive)
        for person in people:
            if person.mood is not Mood.DOWN and visible(person.pos):
                frame = 0 if person.vel.length_squared() < 1 else 1 + int(person.anim) % 2
                blit_center(self.bank.rotated(self._person_key(person, frame), person.angle), person.pos)
        if player.active and not player.in_vehicle or player.state is PlayerState.BUSTED:
            frame = 0 if player.vel.length_squared() < 1 else 1 + int(player.anim) % 2
            img = self.bank.rotated(self._person_key(player, frame), player.angle)
            if player.hop_timer > 0:
                k = 1.0 + 0.35 * math.sin(math.pi * (1 - player.hop_timer / 0.35))
                img = pygame.transform.scale_by(img, k)
            blit_center(img, player.pos)

        phase = int(session.time * 5) % 2
        for v in vehicles:
            if v.siren_on and v.alive:
                side = forward(v.angle).rotate(90) * 12
                for col, off in (((255, 40, 40), side if phase == 0 else -side),
                                 ((50, 100, 255), -side if phase == 0 else side)):
                    blit_center(self.halo[col], v.pos + off)
        for v in vehicles:
            blit_center(self.bank.rotated(self._vehicle_key(v, session.time), v.angle), v.pos)
            if v.is_bike and v.alive and v.driver.value != "none":
                if v is player.vehicle:
                    rider = self._person_key(player, 0)
                else:
                    rider = ("person", sprites.SHIRT_COLORS[v.color % len(sprites.SHIRT_COLORS)],
                             sprites.SKIN_TONES[v.color % len(sprites.SKIN_TONES)], 0, None)
                blit_center(self.bank.rotated(rider, v.angle), v.pos)

        # bullets & particles
        bullet = self.bank.get(("bullet",))
        for b in session.bullets:
            blit_center(bullet, b.pos)
        for p in self.particles:
            k = 1 - p.age / p.ttl
            size = max(1, int(p.size * (0.6 + 0.6 * (1 - k))))
            pygame.draw.rect(surf, p.color, (int(p.pos.x - x0 - size / 2), int(p.pos.y - y0 - size / 2), size, size))

        for e in session.effects:
            if e.kind == "flash":
                blit_center(self.bank.rotated(("flash",), e.angle), e.pos)
            elif e.kind == "spark":
                pygame.draw.rect(surf, (255, 240, 160), (int(e.pos.x - x0 - 2), int(e.pos.y - y0 - 2), 4, 4))
            elif e.kind == "explosion":
                k = e.age / e.ttl
                r = int(20 + 70 * k)
                if k < 0.6:
                    pygame.draw.circle(surf, (255, 230, 120), (int(e.pos.x - x0), int(e.pos.y - y0)), int(r * 0.6))
                    pygame.draw.circle(surf, (255, 140, 40), (int(e.pos.x - x0), int(e.pos.y - y0)), r, 6)
                else:
                    pygame.draw.circle(surf, (90, 80, 70), (int(e.pos.x - x0), int(e.pos.y - y0)), r, 4)

        # fire glow (additive)
        for v in vehicles:
            if v.state is DamageState.BURNING:
                surf.blit(self.glow["fire"], (int(v.pos.x - x0 - 24), int(v.pos.y - y0 - 24)),
                          special_flags=pygame.BLEND_ADD)

        if surf.get_size() == (sw, sh):
            screen.blit(surf, (0, 0))
        else:
            pygame.transform.scale(surf, (sw, sh), screen)
