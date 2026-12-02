"""Road network: junction graph and right-hand lanes derived from the city map.

Junctions are the 2x2 '+' tile clusters. Two junctions are linked when a straight
run of road tiles joins them. Traffic drives on the right: each street has one lane
per direction, half a tile to the right of the street's centre line.
"""

import random
from collections import deque

from pygame.math import Vector2

LANE_OFFSET = 32.0


class RoadGraph:
    def __init__(self, city):
        self.city = city
        t = city.tile
        self.nodes: list[Vector2] = []
        self.node_tiles: list[tuple[int, int]] = []
        tile_to_node: dict[tuple[int, int], int] = {}
        for y in range(city.height):
            for x in range(city.width):
                if city.char(x, y) == "+" and (x, y) not in tile_to_node:
                    idx = len(self.nodes)
                    for dy in range(2):
                        for dx in range(2):
                            tile_to_node[(x + dx, y + dy)] = idx
                    self.nodes.append(Vector2((x + 1) * t, (y + 1) * t))
                    self.node_tiles.append((x, y))
        self.adj: list[list[int]] = [[] for _ in self.nodes]
        for idx, (x, y) in enumerate(self.node_tiles):
            # east
            xx = x + 2
            while city.char(xx, y) == "." and city.char(xx, y + 1) == ".":
                xx += 1
            if xx > x + 2 and city.char(xx, y) == "+":
                self._link(idx, tile_to_node[(xx, y)])
            # south
            yy = y + 2
            while city.char(x, yy) == "." and city.char(x + 1, yy) == ".":
                yy += 1
            if yy > y + 2 and city.char(x, yy) == "+":
                self._link(idx, tile_to_node[(x, yy)])
        self.edges = [(a, b) for a in range(len(self.nodes)) for b in self.adj[a] if a < b]

    def _link(self, a: int, b: int) -> None:
        if b not in self.adj[a]:
            self.adj[a].append(b)
            self.adj[b].append(a)

    # -- lanes ---------------------------------------------------------------------------
    def lane_points(self, a: int, b: int) -> tuple[Vector2, Vector2, Vector2]:
        """Start, end and unit direction of the lane driving from node a to node b."""
        pa, pb = self.nodes[a], self.nodes[b]
        d = (pb - pa).normalize()
        rgt = Vector2(-d.y, d.x)
        return pa + rgt * LANE_OFFSET, pb + rgt * LANE_OFFSET, d

    def lane_point(self, a: int, b: int, t: float) -> tuple[Vector2, Vector2]:
        s, e, d = self.lane_points(a, b)
        return s + (e - s) * t, d

    def random_turn(self, prev: int, at: int, rng: random.Random) -> int:
        options = [n for n in self.adj[at] if n != prev]
        if not options:
            return prev  # dead end: turn around
        return rng.choice(options)

    # -- search --------------------------------------------------------------------------
    def nearest_node(self, pos: Vector2) -> int:
        best, best_d = 0, float("inf")
        for i, p in enumerate(self.nodes):
            d = p.distance_squared_to(pos)
            if d < best_d:
                best, best_d = i, d
        return best

    def bfs_path(self, start: int, goal: int) -> list[int]:
        """Junction path from start to goal (inclusive). Empty if unreachable."""
        if start == goal:
            return [start]
        prev = {start: None}
        q = deque([start])
        while q:
            n = q.popleft()
            for m in self.adj[n]:
                if m not in prev:
                    prev[m] = n
                    if m == goal:
                        path = [m]
                        while prev[path[-1]] is not None:
                            path.append(prev[path[-1]])
                        return path[::-1]
                    q.append(m)
        return []

    def hops_from(self, start: int) -> dict[int, int]:
        """Number of streets between `start` and every reachable junction."""
        dist = {start: 0}
        q = deque([start])
        while q:
            n = q.popleft()
            for m in self.adj[n]:
                if m not in dist:
                    dist[m] = dist[n] + 1
                    q.append(m)
        return dist

    def nearest_edge_point(self, pos: Vector2) -> tuple[int, int, float]:
        """(a, b, t) of the street segment closest to pos."""
        best = (0, self.adj[0][0] if self.adj[0] else 0, 0.0)
        best_d = float("inf")
        for a, b in self.edges:
            pa, pb = self.nodes[a], self.nodes[b]
            ab = pb - pa
            t = max(0.0, min(1.0, (pos - pa).dot(ab) / ab.length_squared()))
            d = (pa + ab * t).distance_squared_to(pos)
            if d < best_d:
                best_d = d
                best = (a, b, t)
        return best
