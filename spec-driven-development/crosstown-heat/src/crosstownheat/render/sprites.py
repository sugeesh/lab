"""Original pixel art, drawn by code at startup (FR-036).

Everything is drawn on a small "art pixel" canvas and then scaled up 2x with
nearest-neighbour so it keeps a chunky retro look. Sprites face up (north).
"""

import math
import random

import pygame

ART_SCALE = 2

# --- palettes -----------------------------------------------------------------------------
ASPHALT = (58, 58, 66)
ASPHALT_SPECK = (70, 70, 78)
LANE_PAINT = (226, 206, 96)
CROSSWALK = (205, 205, 205)
CONCRETE = (156, 154, 148)
CONCRETE_SEAM = (134, 132, 126)
CURB = (110, 108, 104)
GRASS = (62, 128, 58)
GRASS_LIGHT = (84, 150, 72)
TREE_DARK = (30, 86, 38)
TREE_LIGHT = (52, 120, 52)
WATER = (36, 86, 156)
WATER_LIGHT = (72, 128, 196)
WALL = (88, 70, 66)
WALL_MORTAR = (60, 50, 48)

ROOF_COLORS = [
    (128, 92, 78), (96, 104, 118), (150, 134, 104), (92, 112, 92),
    (138, 110, 128), (110, 98, 88), (160, 120, 86), (84, 96, 110),
]

CAR_COLORS = [
    (196, 44, 44), (40, 92, 186), (226, 186, 52), (54, 150, 80),
    (226, 226, 226), (40, 40, 44), (150, 72, 170), (230, 124, 40),
    (90, 170, 190), (140, 140, 150),
]

SHIRT_COLORS = [
    (200, 60, 60), (60, 110, 200), (90, 160, 90), (220, 180, 60),
    (160, 90, 170), (230, 230, 230), (60, 60, 60), (230, 120, 60),
]
SKIN_TONES = [(240, 200, 160), (200, 150, 110), (150, 100, 70), (100, 66, 46)]

PLAYER_SHIRT = (250, 214, 40)
POLICE_UNIFORM = (34, 52, 120)


def _canvas(w: int, h: int) -> pygame.Surface:
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    return s


def _up(surf: pygame.Surface) -> pygame.Surface:
    w, h = surf.get_size()
    return pygame.transform.scale(surf, (w * ART_SCALE, h * ART_SCALE))


def _shade(c, k: float):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


# --- tiles (32x32 art -> 64x64) --------------------------------------------------------------
def _asphalt(seed: int) -> pygame.Surface:
    s = _canvas(32, 32)
    s.fill(ASPHALT)
    rng = random.Random(seed)
    for _ in range(26):
        s.set_at((rng.randrange(32), rng.randrange(32)), ASPHALT_SPECK)
    return s


def road_tile(kind: str) -> pygame.Surface:
    """kind: 'junction', 'h_top', 'h_bot', 'v_left', 'v_right' (+ '_cw' for crosswalk)."""
    cw = kind.endswith("_cw")
    base = kind.replace("_cw", "")
    s = _asphalt(sum(map(ord, base)))
    if cw:
        if base.startswith("h"):
            for x in range(1, 32, 6):
                pygame.draw.rect(s, CROSSWALK, (x, 2, 3, 28))
        else:
            for y in range(1, 32, 6):
                pygame.draw.rect(s, CROSSWALK, (2, y, 28, 3))
    else:
        if base == "h_top":
            for x in range(2, 32, 12):
                pygame.draw.rect(s, LANE_PAINT, (x, 31, 7, 1))
        elif base == "h_bot":
            for x in range(2, 32, 12):
                pygame.draw.rect(s, LANE_PAINT, (x, 0, 7, 1))
        elif base == "v_left":
            for y in range(2, 32, 12):
                pygame.draw.rect(s, LANE_PAINT, (31, y, 1, 7))
        elif base == "v_right":
            for y in range(2, 32, 12):
                pygame.draw.rect(s, LANE_PAINT, (0, y, 1, 7))
    return _up(s)


def sidewalk_tile(road_mask: int) -> pygame.Surface:
    """road_mask bits: 1=N, 2=E, 4=S, 8=W neighbour is road (draw a curb there)."""
    s = _canvas(32, 32)
    s.fill(CONCRETE)
    for i in (0, 16):
        pygame.draw.line(s, CONCRETE_SEAM, (i, 0), (i, 31))
        pygame.draw.line(s, CONCRETE_SEAM, (0, i), (31, i))
    if road_mask & 1:
        pygame.draw.rect(s, CURB, (0, 0, 32, 2))
    if road_mask & 2:
        pygame.draw.rect(s, CURB, (30, 0, 2, 32))
    if road_mask & 4:
        pygame.draw.rect(s, CURB, (0, 30, 32, 2))
    if road_mask & 8:
        pygame.draw.rect(s, CURB, (0, 0, 2, 32))
    return _up(s)


def roof_tile(color_idx: int, edge_mask: int, deco: int) -> pygame.Surface:
    """edge_mask bits: 1=N, 2=E, 4=S, 8=W side is exposed (not building)."""
    base = ROOF_COLORS[color_idx % len(ROOF_COLORS)]
    dark = _shade(base, 0.62)
    light = _shade(base, 1.22)
    s = _canvas(32, 32)
    s.fill(base)
    # subtle roof texture
    rng = random.Random(color_idx * 31 + deco)
    for _ in range(18):
        s.set_at((rng.randrange(32), rng.randrange(32)), _shade(base, 0.92))
    if edge_mask & 1:
        pygame.draw.rect(s, dark, (0, 0, 32, 2))
        pygame.draw.rect(s, light, (0, 2, 32, 1))
    if edge_mask & 8:
        pygame.draw.rect(s, dark, (0, 0, 2, 32))
        pygame.draw.rect(s, light, (2, 0, 1, 32))
    if edge_mask & 4:
        pygame.draw.rect(s, dark, (0, 29, 32, 3))
    if edge_mask & 2:
        pygame.draw.rect(s, dark, (29, 0, 3, 32))
    if deco == 1:  # air-con unit
        pygame.draw.rect(s, (150, 150, 156), (11, 11, 9, 7))
        pygame.draw.rect(s, (110, 110, 116), (11, 11, 9, 7), 1)
        pygame.draw.circle(s, (90, 90, 96), (15, 14), 2)
    elif deco == 2:  # skylight
        pygame.draw.rect(s, (120, 170, 200), (9, 9, 12, 12))
        pygame.draw.rect(s, (70, 100, 130), (9, 9, 12, 12), 1)
        pygame.draw.line(s, (70, 100, 130), (15, 9), (15, 20))
    elif deco == 3:  # vents
        for x in (8, 14, 20):
            pygame.draw.rect(s, _shade(base, 0.7), (x, 12, 3, 3))
    return _up(s)


def water_tile(frame: int) -> pygame.Surface:
    s = _canvas(32, 32)
    s.fill(WATER)
    rng = random.Random(7 + frame)
    for _ in range(9):
        x, y = rng.randrange(30), rng.randrange(32)
        pygame.draw.line(s, WATER_LIGHT, (x, y), (x + 2, y))
    return _up(s)


def wall_tile() -> pygame.Surface:
    s = _canvas(32, 32)
    s.fill(WALL_MORTAR)
    for row in range(8):
        off = 0 if row % 2 == 0 else 4
        for col in range(-1, 4):
            pygame.draw.rect(s, WALL, (col * 8 + off + 1, row * 4 + 1, 7, 3))
    return _up(s)


def park_tile(tree: bool, seed: int) -> pygame.Surface:
    s = _canvas(32, 32)
    s.fill(GRASS)
    rng = random.Random(seed)
    for _ in range(30):
        s.set_at((rng.randrange(32), rng.randrange(32)), GRASS_LIGHT)
    if tree:
        cx, cy = 10 + rng.randrange(12), 10 + rng.randrange(12)
        pygame.draw.circle(s, (20, 60, 26), (cx + 2, cy + 2), 9)
        pygame.draw.circle(s, TREE_DARK, (cx, cy), 9)
        pygame.draw.circle(s, TREE_LIGHT, (cx - 2, cy - 2), 5)
    return _up(s)


# --- vehicles (cars 14x24 art -> 28x48, bike 6x14 -> 12x28) -------------------------------------
def car_sprite(model: str, color, lights_frame: int = 0) -> pygame.Surface:
    s = _canvas(14, 24)
    body = color
    dark = _shade(body, 0.6)
    roof = _shade(body, 1.12)
    glass = (60, 80, 100)
    glass_light = (120, 150, 170)
    if model == "police":
        body = (236, 236, 236)
        dark = (30, 30, 36)
        roof = body
    # body with a dark outline and wheel arches
    pygame.draw.rect(s, (20, 20, 20), (0, 3, 14, 5))
    pygame.draw.rect(s, (20, 20, 20), (0, 16, 14, 5))
    pygame.draw.rect(s, dark, (1, 0, 12, 24), border_radius=3)
    pygame.draw.rect(s, body, (2, 1, 10, 22), border_radius=3)
    if model == "compact":
        pygame.draw.rect(s, glass, (3, 5, 8, 4))           # windscreen
        pygame.draw.rect(s, roof, (3, 9, 8, 8))            # roof
        pygame.draw.rect(s, glass, (3, 17, 8, 3))          # rear window
    elif model == "sedan":
        pygame.draw.rect(s, glass, (3, 6, 8, 3))
        pygame.draw.rect(s, roof, (3, 9, 8, 7))
        pygame.draw.rect(s, glass, (3, 16, 8, 3))
        pygame.draw.line(s, dark, (2, 21), (11, 21))       # boot lid
    elif model == "sports":
        pygame.draw.rect(s, glass, (3, 8, 8, 4))
        pygame.draw.rect(s, roof, (3, 12, 8, 4))
        pygame.draw.rect(s, glass, (4, 16, 6, 2))
        pygame.draw.rect(s, (245, 245, 245), (6, 1, 2, 7))  # racing stripe
        pygame.draw.rect(s, (245, 245, 245), (6, 18, 2, 5))
        pygame.draw.rect(s, dark, (2, 22, 10, 1))           # spoiler
    elif model == "police":
        pygame.draw.rect(s, dark, (2, 1, 10, 5), border_top_left_radius=3, border_top_right_radius=3)
        pygame.draw.rect(s, dark, (2, 19, 10, 4), border_bottom_left_radius=3,
                         border_bottom_right_radius=3)
        pygame.draw.rect(s, glass, (3, 6, 8, 3))
        pygame.draw.rect(s, glass, (3, 16, 8, 3))
        red, blue = (235, 40, 40), (40, 90, 245)
        a, b = (red, blue) if lights_frame == 0 else (blue, red)
        pygame.draw.rect(s, a, (3, 11, 4, 2))
        pygame.draw.rect(s, b, (7, 11, 4, 2))
    s.set_at((4, 6), glass_light)
    # head- and tail-lights
    s.set_at((3, 1), (255, 250, 200))
    s.set_at((10, 1), (255, 250, 200))
    s.set_at((3, 22), (220, 30, 30))
    s.set_at((10, 22), (220, 30, 30))
    return _up(s)


def bike_sprite(color) -> pygame.Surface:
    s = _canvas(6, 14)
    pygame.draw.rect(s, (24, 24, 24), (2, 0, 2, 4))     # front wheel
    pygame.draw.rect(s, (24, 24, 24), (2, 10, 2, 4))    # rear wheel
    pygame.draw.rect(s, color, (1, 4, 4, 6))            # tank / seat
    pygame.draw.rect(s, _shade(color, 0.6), (1, 7, 4, 2))
    pygame.draw.line(s, (180, 180, 180), (0, 3), (5, 3))  # handlebar
    s.set_at((2, 0), (255, 250, 200))
    return _up(s)


def wreck_sprite(model: str) -> pygame.Surface:
    if model == "bike":
        s = _canvas(6, 14)
        pygame.draw.rect(s, (30, 28, 26), (1, 0, 4, 14))
        pygame.draw.rect(s, (60, 50, 44), (2, 5, 2, 4))
        return _up(s)
    s = _canvas(14, 24)
    pygame.draw.rect(s, (20, 20, 20), (0, 3, 14, 5))
    pygame.draw.rect(s, (20, 20, 20), (0, 16, 14, 5))
    pygame.draw.rect(s, (26, 24, 22), (1, 0, 12, 24), border_radius=3)
    pygame.draw.rect(s, (52, 46, 42), (3, 5, 8, 14))
    rng = random.Random(3)
    for _ in range(18):
        s.set_at((2 + rng.randrange(10), 2 + rng.randrange(20)), (90, 60, 40))
    return _up(s)


# --- people (8x8 art -> 16x16) ---------------------------------------------------------------
def person_sprite(shirt, skin, frame: int, cap=None) -> pygame.Surface:
    s = _canvas(8, 8)
    legs = (50, 50, 70)
    # feet/legs peek out in front/behind depending on walk frame
    if frame == 1:
        s.set_at((2, 1), legs)
        s.set_at((5, 6), legs)
    elif frame == 2:
        s.set_at((5, 1), legs)
        s.set_at((2, 6), legs)
    pygame.draw.rect(s, shirt, (1, 2, 6, 4))                 # shoulders
    s.set_at((0, 3), skin)
    s.set_at((7, 3), skin)                                     # hands
    pygame.draw.rect(s, skin, (2, 2, 4, 4))                    # head
    hair = cap or (50, 34, 24)
    pygame.draw.rect(s, hair, (2, 3, 4, 3))
    if cap:
        pygame.draw.rect(s, _shade(cap, 0.7), (2, 2, 4, 1))    # peak of the cap
    return _up(s)


def down_sprite(shirt, skin) -> pygame.Surface:
    s = _canvas(10, 10)
    pygame.draw.rect(s, shirt, (3, 3, 4, 5))
    pygame.draw.rect(s, skin, (4, 1, 3, 2))
    pygame.draw.line(s, skin, (1, 3), (3, 4))
    pygame.draw.line(s, skin, (7, 4), (9, 2))
    pygame.draw.line(s, (50, 50, 70), (4, 8), (3, 9))
    pygame.draw.line(s, (50, 50, 70), (6, 8), (8, 9))
    return _up(s)


def splat_sprite(seed: int) -> pygame.Surface:
    """Small cartoony splat (FR-016): a few chunky blobs, nothing graphic."""
    s = _canvas(12, 12)
    rng = random.Random(seed)
    col = (168, 26, 34)
    pygame.draw.circle(s, col, (6, 6), 3)
    for _ in range(5):
        a = rng.random() * math.tau
        d = 3 + rng.random() * 2.5
        pygame.draw.circle(s, col, (int(6 + math.cos(a) * d), int(6 + math.sin(a) * d)), 1)
    return _up(s)


def muzzle_flash_sprite() -> pygame.Surface:
    s = _canvas(6, 6)
    pygame.draw.polygon(s, (255, 220, 90), [(3, 0), (4, 2), (6, 3), (4, 4), (3, 6), (2, 4), (0, 3), (2, 2)])
    pygame.draw.rect(s, (255, 255, 220), (2, 2, 2, 2))
    return _up(s)


def bullet_sprite() -> pygame.Surface:
    s = _canvas(3, 3)
    s.fill((255, 236, 140))
    return s


# --- cache -------------------------------------------------------------------------------
class SpriteBank:
    """Lazily builds and caches sprites, including pre-rotated copies."""

    ROT_STEPS = 64

    def __init__(self):
        self._cache: dict = {}
        self._rot: dict = {}

    def get(self, key):
        surf = self._cache.get(key)
        if surf is None:
            surf = self._build(key)
            self._cache[key] = surf
        return surf

    def rotated(self, key, angle: float) -> pygame.Surface:
        step = int(round(angle / math.tau * self.ROT_STEPS)) % self.ROT_STEPS
        rk = (key, step)
        surf = self._rot.get(rk)
        if surf is None:
            base = self.get(key)
            surf = pygame.transform.rotate(base, -step * 360.0 / self.ROT_STEPS)
            self._rot[rk] = surf
        return surf

    @staticmethod
    def _build(key):
        kind = key[0]
        if kind == "road":
            return road_tile(key[1])
        if kind == "sidewalk":
            return sidewalk_tile(key[1])
        if kind == "roof":
            return roof_tile(key[1], key[2], key[3])
        if kind == "water":
            return water_tile(key[1])
        if kind == "wall":
            return wall_tile()
        if kind == "park":
            return park_tile(key[1], key[2])
        if kind == "car":
            return car_sprite(key[1], CAR_COLORS[key[2] % len(CAR_COLORS)], key[3] if len(key) > 3 else 0)
        if kind == "bike":
            return bike_sprite(CAR_COLORS[key[1] % len(CAR_COLORS)])
        if kind == "wreck":
            return wreck_sprite(key[1])
        if kind == "person":
            _, shirt, skin, frame, cap = key
            return person_sprite(shirt, skin, frame, cap)
        if kind == "down":
            return down_sprite(key[1], key[2])
        if kind == "splat":
            return splat_sprite(key[1])
        if kind == "flash":
            return muzzle_flash_sprite()
        if kind == "bullet":
            return bullet_sprite()
        raise KeyError(key)


def export_all(out_dir) -> list[str]:
    """Write a sample of every generated sprite to PNGs (used by tools/export_sprites.py)."""
    from pathlib import Path

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    samples = {
        "road_h_top": road_tile("h_top"), "road_junction": road_tile("junction"),
        "road_crosswalk": road_tile("h_top_cw"), "sidewalk": sidewalk_tile(4),
        "roof": roof_tile(0, 15, 1), "water": water_tile(0), "wall": wall_tile(),
        "park_tree": park_tile(True, 1),
        "car_compact": car_sprite("compact", CAR_COLORS[0]),
        "car_sedan": car_sprite("sedan", CAR_COLORS[1]),
        "car_sports": car_sprite("sports", CAR_COLORS[2]),
        "car_police": car_sprite("police", CAR_COLORS[4]),
        "bike": bike_sprite(CAR_COLORS[3]), "wreck": wreck_sprite("sedan"),
        "player": person_sprite(PLAYER_SHIRT, SKIN_TONES[1], 0),
        "officer": person_sprite(POLICE_UNIFORM, SKIN_TONES[0], 0, cap=POLICE_UNIFORM),
        "pedestrian": person_sprite(SHIRT_COLORS[1], SKIN_TONES[2], 1),
        "down": down_sprite(SHIRT_COLORS[0], SKIN_TONES[0]), "splat": splat_sprite(1),
        "flash": muzzle_flash_sprite(),
    }
    written = []
    for name, surf in samples.items():
        path = out / f"{name}.png"
        pygame.image.save(pygame.transform.scale_by(surf, 4), str(path))
        written.append(str(path))
    return written
