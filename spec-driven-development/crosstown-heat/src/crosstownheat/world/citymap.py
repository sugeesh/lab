"""The fixed city map: tiles, solidity rules and respawn points."""

from collections import deque
from enum import Enum
from importlib import resources

from pygame.math import Vector2

from .. import config


class TileKind(Enum):
    ROAD = "road"
    SIDEWALK = "sidewalk"
    BUILDING = "building"
    WATER = "water"
    WALL = "wall"
    PARK = "park"


CHAR_TO_KIND = {
    ".": TileKind.ROAD,
    "+": TileKind.ROAD,
    ",": TileKind.SIDEWALK,
    "S": TileKind.SIDEWALK,
    "#": TileKind.BUILDING,
    "~": TileKind.WATER,
    "X": TileKind.WALL,
    "P": TileKind.PARK,
}

SOLID_FOR_VEHICLE = frozenset({TileKind.BUILDING, TileKind.WATER, TileKind.WALL})
SOLID_FOR_PERSON = frozenset({TileKind.BUILDING, TileKind.WATER, TileKind.WALL})
STOPS_BULLET = frozenset({TileKind.BUILDING, TileKind.WALL})


class MapError(ValueError):
    pass


class CityMap:
    def __init__(self, rows: list[str], tile_size: int = config.TILE):
        self.tile = tile_size
        self.height = len(rows)
        self.width = len(rows[0]) if rows else 0
        self.chars = rows
        self.kinds: list[list[TileKind]] = []
        for y, row in enumerate(rows):
            if len(row) != self.width:
                raise MapError(f"row {y} has {len(row)} tiles, expected {self.width}")
            try:
                self.kinds.append([CHAR_TO_KIND[c] for c in row])
            except KeyError as e:
                raise MapError(f"unknown tile char {e} on row {y}") from None
        self.respawn_points = [
            Vector2((x + 0.5) * tile_size, (y + 0.5) * tile_size)
            for y, row in enumerate(rows)
            for x, c in enumerate(row)
            if c == "S"
        ]
        self.px_width = self.width * tile_size
        self.px_height = self.height * tile_size

    # -- loading ---------------------------------------------------------------------
    @classmethod
    def load_default(cls) -> "CityMap":
        text = resources.files("crosstownheat.data").joinpath("city.txt").read_text()
        city = cls([line for line in text.splitlines() if line])
        city.validate(expected=config.MAP_TILES)
        return city

    def validate(self, expected: int | None = None) -> None:
        if expected is not None and (self.width != expected or self.height != expected):
            raise MapError(f"map is {self.width}x{self.height}, expected {expected}x{expected}")
        for x in range(self.width):
            for y in (0, self.height - 1):
                if self.kinds[y][x] not in (TileKind.WATER, TileKind.WALL):
                    raise MapError(f"boundary tile ({x},{y}) is not water or wall")
        for y in range(self.height):
            for x in (0, self.width - 1):
                if self.kinds[y][x] not in (TileKind.WATER, TileKind.WALL):
                    raise MapError(f"boundary tile ({x},{y}) is not water or wall")
        roads = [(x, y) for y in range(self.height) for x in range(self.width)
                 if self.kinds[y][x] is TileKind.ROAD]
        if not roads:
            raise MapError("map has no roads")
        seen = {roads[0]}
        q = deque([roads[0]])
        while q:
            x, y = q.popleft()
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if (nx, ny) not in seen and self.kind(nx, ny) is TileKind.ROAD:
                    seen.add((nx, ny))
                    q.append((nx, ny))
        if len(seen) != len(roads):
            raise MapError("road tiles are not all connected")
        if len(self.respawn_points) < 5:
            raise MapError("map needs at least 5 respawn points")

    # -- queries ---------------------------------------------------------------------
    def kind(self, tx: int, ty: int) -> TileKind:
        if 0 <= tx < self.width and 0 <= ty < self.height:
            return self.kinds[ty][tx]
        return TileKind.WATER

    def char(self, tx: int, ty: int) -> str:
        if 0 <= tx < self.width and 0 <= ty < self.height:
            return self.chars[ty][tx]
        return "~"

    def tile_at(self, x: float, y: float) -> TileKind:
        return self.kind(int(x // self.tile), int(y // self.tile))

    def to_tile(self, x: float, y: float) -> tuple[int, int]:
        return int(x // self.tile), int(y // self.tile)

    def tile_center(self, tx: int, ty: int) -> Vector2:
        return Vector2((tx + 0.5) * self.tile, (ty + 0.5) * self.tile)

    def tile_rect(self, tx: int, ty: int) -> tuple[float, float, float, float]:
        t = self.tile
        return tx * t, ty * t, (tx + 1) * t, (ty + 1) * t

    def solid_for_vehicle(self, tx: int, ty: int) -> bool:
        return self.kind(tx, ty) in SOLID_FOR_VEHICLE

    def solid_for_person(self, tx: int, ty: int) -> bool:
        return self.kind(tx, ty) in SOLID_FOR_PERSON

    def stops_bullet(self, tx: int, ty: int) -> bool:
        return self.kind(tx, ty) in STOPS_BULLET

    def is_road(self, tx: int, ty: int) -> bool:
        return self.kind(tx, ty) is TileKind.ROAD

    def is_sidewalk(self, tx: int, ty: int) -> bool:
        return self.kind(tx, ty) is TileKind.SIDEWALK

    def nearest_respawn(self, pos: Vector2) -> Vector2:
        return min(self.respawn_points, key=lambda p: p.distance_squared_to(pos)).copy()

    def center_respawn(self) -> Vector2:
        mid = Vector2(self.px_width / 2, self.px_height / 2)
        return self.nearest_respawn(mid)
