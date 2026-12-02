"""Uniform-grid spatial hash for quick neighbour queries."""

from collections import defaultdict


class SpatialHash:
    def __init__(self, cell: float = 128.0):
        self.cell = cell
        self.cells: dict[tuple[int, int], list] = defaultdict(list)
        self.where: dict[int, tuple[int, int]] = {}

    def _key(self, x: float, y: float) -> tuple[int, int]:
        return int(x // self.cell), int(y // self.cell)

    def clear(self) -> None:
        self.cells.clear()
        self.where.clear()

    def insert(self, obj, x: float, y: float) -> None:
        k = self._key(x, y)
        self.cells[k].append(obj)
        self.where[id(obj)] = k

    def remove(self, obj) -> None:
        k = self.where.pop(id(obj), None)
        if k is not None:
            bucket = self.cells.get(k)
            if bucket and obj in bucket:
                bucket.remove(obj)

    def move(self, obj, x: float, y: float) -> None:
        k = self._key(x, y)
        if self.where.get(id(obj)) == k:
            return
        self.remove(obj)
        self.cells[k].append(obj)
        self.where[id(obj)] = k

    def query_rect(self, x0: float, y0: float, x1: float, y1: float) -> list:
        kx0, ky0 = self._key(x0, y0)
        kx1, ky1 = self._key(x1, y1)
        out = []
        for ky in range(ky0, ky1 + 1):
            for kx in range(kx0, kx1 + 1):
                bucket = self.cells.get((kx, ky))
                if bucket:
                    out.extend(bucket)
        return out

    def query_radius(self, x: float, y: float, radius: float) -> list:
        return self.query_rect(x - radius, y - radius, x + radius, y + radius)
