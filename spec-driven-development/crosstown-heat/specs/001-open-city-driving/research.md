# Research: Open-City Driving Game

**Feature**: `001-open-city-driving` | **Date**: 2026-12-01

Every Technical Context unknown is resolved below as Decision / Rationale / Alternatives.

## 1. Language and game library

- **Decision**: Python 3.12 with **pygame-ce 2.5.x** (community edition of pygame, SDL2-based).
- **Rationale**: Prebuilt Linux wheels (x86_64, manylinux) install with no compiler or system
  packages; SDL2 handles X11 and Wayland, windowed/fullscreen, keyboard and audio. 2D sprite
  blitting easily reaches 60 FPS at 1280×720 for a tile game. Small dependency surface fits
  Constitution Principle V.
- **Alternatives considered**:
  - Godot 4: great engine, but needs a separate editor/runtime download and binary scene files;
    heavier than "clone + one command".
  - Rust + macroquad/bevy: fast, but compile times and a Rust toolchain install are a bigger
    setup burden for players running from source.
  - Original `pygame` 2.6: viable, but pygame-ce releases wheels for new Python versions sooner
    and has a faster blitter.

## 2. Python version and environment management

- **Decision**: Use **uv** with `requires-python = ">=3.12,<3.14"` and a `.python-version` of
  `3.12`. Setup command `./setup.sh` installs uv if missing, then runs `uv sync`. Play command
  `./play.sh` (wraps `uv run crosstownheat`).
- **Rationale**: The reference machine runs Ubuntu 26.04 with system Python 3.14, for which
  binary wheels of game libraries may lag. uv downloads a pinned 3.12 interpreter in user
  space, needs no sudo, and produces a locked `uv.lock` (pinned dependencies, constitution
  Platform Constraints).
- **Alternatives considered**: system `python3 -m venv` + pip (depends on distro Python version
  and `python3-venv` being installed); Poetry (slower, extra install); conda (heavy).

## 3. Art: code-generated original sprites

- **Decision**: All sprites are drawn at startup by `crosstownheat/render/sprites.py` using
  `pygame.draw` primitives and per-pixel palettes onto small surfaces (cars 24×40 px,
  bike 12×28 px, people 12×12 px, tiles 64×64 px), then cached. A `tools/export_sprites.py`
  script can dump them to PNG for inspection. No image files are shipped.
- **Rationale**: Satisfies FR-036 and Principle IV (no third-party art), keeps setup offline,
  and gives a consistent chunky retro top-down look. Colour variants come free by palette swap.
- **Alternatives considered**: CC0 packs (rejected in clarification); hand-drawn PNGs (needs an
  artist; can replace generated ones later without code changes behind the sprite cache).

## 4. Sound: code-generated original effects

- **Decision**: `crosstownheat/audio/sfx.py` synthesises 16-bit mono PCM with the standard-library
  `array` module (square/saw/noise oscillators + envelopes) and wraps them in
  `pygame.mixer.Sound(buffer=...)`: gunshot (noise burst), siren (two-tone sweep loop), engine
  (pitch follows speed), crash (filtered noise), explosion (long noise + low rumble).
- **Rationale**: FR-037 with no extra dependency (no numpy). If `pygame.mixer.init()` fails (no
  audio device), a `NullAudio` object is used so the game still runs silently (Platform
  Constraints, edge case).
- **Alternatives considered**: numpy synthesis (extra dep for little gain); shipped WAVs (would
  need licensing records).

## 5. City map: fixed layout, size and storage

- **Decision**: The city is a fixed **160×160 tile grid at 64 px per tile** (10,240 px square),
  defined in `crosstownheat/data/city.txt` as ASCII (one char per tile: road, junction `+`,
  sidewalk, building, water, wall, park). The file is produced once by `tools/build_city.py`
  (10×10 junction grid, random spanning tree plus 15 % extra streets for loops, seed 1128) and
  then committed, so every game uses exactly the same map. Lanes are derived from the junction
  graph at load time. Respawn points are marked with `S`.
- **Rationale**: FR-001a (fixed), FR-002 (crossing ≥ 2 min). The first layout (shortest
  corner-to-corner route ≈ 18,000 px) measured only ~45 s flat out, so the generator now
  requires a shortest street route of ≥ 45 segments. The committed map's route is 47,104 px,
  and a scripted ideal drive (sports car, no traffic, braking only for corners) takes
  **129.5 s**, so real play with traffic is comfortably over 2 minutes. `tests/unit/test_lanes.py`
  guards the route length. Water edges north/south and walls east/west enforce the boundary.
- **Alternatives considered**: Tiled (.tmx) editor maps (extra tool + loader dependency);
  generate on every start with a fixed seed (fixed in effect, but harder to hand-tweak and
  review in diffs).

## 6. Rendering and performance

- **Decision**: Pre-render the map into 1024×1024 px chunk surfaces at load; each frame blit only
  the chunks overlapping the camera, then sprites sorted by layer (ground decals → people →
  vehicles → effects → HUD). Camera zoom (FR-003) renders the world to an off-screen surface of
  size `screen / zoom` and scales with `pygame.transform.scale` (zoom 1.0 at rest → 0.7 at top
  speed). Fixed-timestep simulation at 60 Hz, render once per frame.
- **Rationale**: Chunking keeps blit count ~4–9 per frame; scaling one surface is cheap. Meets
  SC-003 on integrated graphics.
- **Alternatives considered**: OpenGL via moderngl (faster, but more code and driver risk);
  per-tile blitting each frame (~600 blits/frame, borderline).

## 7. Vehicle physics and collisions

- **Decision**: Arcade top-down model per vehicle: heading angle, speed scalar, lateral grip
  (lower grip with handbrake → drift). Collision uses oriented-rectangle vs tile-AABB tests
  against solid tiles in a 3×3 neighbourhood plus a uniform spatial hash (128 px cells) for
  vehicle–vehicle, vehicle–person and bullet hits. Collisions resolve with push-out and speed
  loss; damage ∝ impact speed.
- **Rationale**: Deterministic, testable without a display, no physics-engine dependency.
- **Alternatives considered**: pymunk (Chipmunk2D) — realistic but extra native dependency
  and tuning effort for a retro feel.

## 8. AI: traffic, pedestrians, police

- **Decision**:
  - **Traffic**: lane graph built from road tiles; AI vehicles follow lane cells, choose random
    turns at junctions, brake when the cell ahead is occupied (spatial hash lookahead), and yield
    at junctions using a simple first-come reservation. Spawn off-screen on streets 600–1000 px
    from the player and despawn beyond 1200 px, targeting 28 moving + 5 parked vehicles (cap 40
    including police). Measured: median 10 AI vehicles on screen, minimum 6 (FR-012).
  - **Pedestrians**: wander along sidewalk tiles, switch to `fleeing` (run away from source)
    within 250 px of gunfire/explosions. Cap 60 active.
  - **Police**: on wanted level > 0, spawn units off-screen at junctions 1–2 streets away by
    road (not straight-line distance, which in a winding city can mean a long drive), up to the
    per-level quota (FR-022). Measured arrival ≈ 2.5 s (SC-005). Pathfinding via BFS on the
    junction graph, starting from whichever end of the current street is cheaper, then direct
    pursuit within 300 px; ram when close. 3★: officers leave cars and shoot. 4★: roadblock of
    2 cars across a road ahead of the player. Line-of-sight = within 500 px and no building tile
    on the ray (DDA over tiles).
- **Rationale**: Cheap, predictable and unit-testable; adequate for genre feel.
- **Alternatives considered**: A* per frame for every unit (unnecessary at this scale); flow
  fields (more complex).

## 9. Input and controls

- **Decision**: A single `KEYMAP` in `crosstownheat/input.py` maps actions → key codes per the
  constitution (see `contracts/controls.md`). Both arrows and WASD active simultaneously; Left
  Ctrl fire with 0.33 s cooldown. Use key codes (positions) so the layout works with SDL on
  X11 and Wayland. Window focus loss (`WINDOWFOCUSLOST`) auto-pauses.
- **Rationale**: FR-031/FR-032 and Principle II.
- **Alternatives considered**: User rebinding UI — out of scope this feature.

## 10. Testing and headless runs

- **Decision**: pytest with `SDL_VIDEODRIVER=dummy` and `SDL_AUDIODRIVER=dummy`. Unit tests on
  pure-logic modules (physics, wanted level, keymap, map loading, lane graph). Integration tests
  drive the `Game` object with scripted input for N ticks (enter/exit vehicle, shoot → wanted →
  police spawn → escape → cleared). A `--smoke-frames N` CLI flag runs N frames then exits 0 for
  CI-style smoke tests.
- **Rationale**: Principle V (headless tests on Linux) and Principle I smoke test automation.
- **Alternatives considered**: Manual-only testing (not repeatable).

## 11. README screenshots

- **Decision**: `--screenshot PATH --scene {street,chase}` CLI option loads a scripted scene,
  advances a few seconds of simulation and saves a PNG from the real renderer to
  `docs/screenshots/`. Screenshots are regenerated whenever visuals change.
- **Rationale**: Constitution Principle III requires real in-game screenshots; scripting keeps
  them reproducible.
- **Alternatives considered**: Manual screen grabs (fine as a supplement, not reproducible).

## 12. Game name

- **Decision**: Title **"Crosstown Heat"** (renamed from the working title "Pixel Heat"), package `crosstownheat`. Repository folder name is
  unchanged.
- **Rationale**: Principle IV forbids reusing names from existing commercial games in the game
  itself. The title can be changed later in one place (`crosstownheat/config.py` + README).
