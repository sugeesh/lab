#!/usr/bin/env python3
"""Generate the fixed city map at src/crosstownheat/data/city.txt.

Run once, review the output, commit it. Every game then uses exactly this map.

Layout: a 10x10 grid of junctions joined by two-lane roads. A random spanning tree
(fixed seed) keeps the streets connected but winding, a share of the remaining
streets is added back for loops, and the rest are built over. A few blocks become
parks. Water runs along the north and south edges, walls along east and west.

Legend:
    .  road            +  junction (road)     ,  sidewalk     S  sidewalk + respawn point
    #  building        P  park                ~  water        X  wall
"""

import random
import sys
from collections import deque
from pathlib import Path

SIZE = 160
GRID = 10
PITCH = 16
OFFSET = 4
SEED = 1128
EXTRA_EDGE_SHARE = 0.15
MIN_ROUTE_EDGES = 45  # shortest NW->SE street route in segments; ~2.7 s each flat out (FR-002)
PARK_BLOCKS = 7
TILE_PX = 64

OUT = Path(__file__).resolve().parent.parent / "src" / "crosstownheat" / "data" / "city.txt"


def r(g: int) -> int:
    return OFFSET + PITCH * g


def build(seed: int = SEED) -> tuple[list[list[str]], int]:
    rng = random.Random(seed)
    grid = [["#"] * SIZE for _ in range(SIZE)]

    # --- choose which street segments exist -------------------------------------
    nodes = [(x, y) for y in range(GRID) for x in range(GRID)]
    all_edges = set()
    for x, y in nodes:
        if x + 1 < GRID:
            all_edges.add(((x, y), (x + 1, y)))
        if y + 1 < GRID:
            all_edges.add(((x, y), (x, y + 1)))

    edges = set()
    seen = {(0, 0)}
    stack = [(0, 0)]
    while stack:
        cur = stack[-1]
        x, y = cur
        options = [(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        options = [n for n in options if 0 <= n[0] < GRID and 0 <= n[1] < GRID and n not in seen]
        if not options:
            stack.pop()
            continue
        nxt = rng.choice(options)
        edges.add(tuple(sorted((cur, nxt))))
        seen.add(nxt)
        stack.append(nxt)

    rest = sorted(all_edges - edges)
    rng.shuffle(rest)
    edges.update(rest[: int(len(rest) * EXTRA_EDGE_SHARE)])

    # --- carve roads --------------------------------------------------------------
    for gx, gy in nodes:
        for dx in range(2):
            for dy in range(2):
                grid[r(gy) + dy][r(gx) + dx] = "+"
    for (ax, ay), (bx, by) in edges:
        if ay == by:  # horizontal
            for x in range(r(ax) + 2, r(bx)):
                grid[r(ay)][x] = "."
                grid[r(ay) + 1][x] = "."
        else:
            for y in range(r(ay) + 2, r(by)):
                grid[y][r(ax)] = "."
                grid[y][r(ax) + 1] = "."

    # --- sidewalks around every road tile ----------------------------------------------
    road = {".", "+"}
    for y in range(SIZE):
        for x in range(SIZE):
            if grid[y][x] in road:
                continue
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < SIZE and 0 <= ny < SIZE and grid[ny][nx] in road:
                        grid[y][x] = ","
                        break
                else:
                    continue
                break

    # --- parks: turn some whole block interiors green ------------------------------------
    blocks = [(gx, gy) for gx in range(GRID - 1) for gy in range(GRID - 1)]
    rng.shuffle(blocks)
    for gx, gy in blocks[:PARK_BLOCKS]:
        for y in range(r(gy) + 2, r(gy + 1)):
            for x in range(r(gx) + 2, r(gx + 1)):
                if grid[y][x] == "#":
                    grid[y][x] = "P"

    # --- boundary -----------------------------------------------------------------------
    for y in range(SIZE):
        for x in range(SIZE):
            if y < 3 or y >= SIZE - 3:
                grid[y][x] = "~"
            elif x < 3 or x >= SIZE - 3:
                grid[y][x] = "X"

    # --- respawn points: sidewalk corner north-west of chosen junctions --------------------
    for gx, gy in ((1, 1), (8, 1), (4, 4), (5, 5), (1, 8), (8, 8), (4, 1), (1, 4), (8, 5)):
        x, y = r(gx) - 1, r(gy) - 1
        assert grid[y][x] == ",", (gx, gy, grid[y][x])
        grid[y][x] = "S"

    # --- measure shortest street route NW -> SE --------------------------------------------
    adj = {n: [] for n in nodes}
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)
    dist = {(0, 0): 0}
    q = deque([(0, 0)])
    while q:
        n = q.popleft()
        for m in adj[n]:
            if m not in dist:
                dist[m] = dist[n] + 1
                q.append(m)
    assert len(dist) == len(nodes), "road network must be connected"
    route_px = dist[(GRID - 1, GRID - 1)] * PITCH * TILE_PX
    return grid, route_px


def main() -> int:
    # Deterministic: take the first seed (from SEED upward) whose street layout is
    # winding enough that crossing the city takes at least ~2 minutes.
    seed = SEED
    while True:
        grid, route_px = build(seed)
        if route_px >= MIN_ROUTE_EDGES * PITCH * TILE_PX:
            break
        seed += 1
    print(f"seed {seed}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join("".join(row) for row in grid) + "\n")
    print(f"wrote {OUT} ({SIZE}x{SIZE}); shortest NW->SE street route = {route_px} px")
    return 0


if __name__ == "__main__":
    sys.exit(main())
