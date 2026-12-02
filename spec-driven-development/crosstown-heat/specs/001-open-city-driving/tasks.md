---

description: "Task list for Open-City Driving Game (Crosstown Heat)"
---

# Tasks: Open-City Driving Game

**Input**: Design documents from `/specs/001-open-city-driving/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/cli.md,
contracts/controls.md, quickstart.md

**Tests**: Included. Constitution Principle V requires headless automated tests on Linux for
core logic (movement, collisions, vehicle enter/exit, input mapping). Tests are written
alongside each story; strict TDD is not required.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US4)
- Package root is `src/crosstownheat/`; tests in `tests/`; all paths relative to repo root

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [X] T001 Create directory layout from plan.md: `src/crosstownheat/{world,entities,systems,render,audio,ui,data}/` (each with `__init__.py`), `tests/unit/`, `tests/integration/`, `tools/`, `docs/screenshots/`
- [X] T002 Create `pyproject.toml`: project name `crosstownheat`, `requires-python = ">=3.12,<3.14"`, dependency `pygame-ce>=2.5,<2.6`, dev group `pytest>=8,<9`, script entry `crosstownheat = "crosstownheat.__main__:main"`, src layout, package data includes `data/city.txt`; create `.python-version` containing `3.12`
- [X] T003 [P] Create `setup.sh` (executable, `set -euo pipefail`): install uv to `~/.local/bin` via the official installer if `uv` is not on PATH, then `uv sync`; on failure print a one-line reason plus "see README Troubleshooting" and exit non-zero; idempotent (contracts/cli.md)
- [X] T004 [P] Create `play.sh` (executable): `exec uv run crosstownheat "$@"` from the script's own directory
- [X] T005 [P] Create `.gitignore` (`.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`) and `tests/conftest.py` that sets `SDL_VIDEODRIVER=dummy` and `SDL_AUDIODRIVER=dummy` before importing pygame
- [X] T006 Run `./setup.sh` to generate `uv.lock` and verify `uv run python -c "import pygame"` prints the pygame-ce banner

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 [P] Implement `src/crosstownheat/config.py`: `TITLE = "Crosstown Heat"`, `WINDOW_SIZE = (1280, 720)`, `TICK_HZ = 60`, `TILE = 64`, `MAP_TILES = 160`, entity caps (40 vehicles, 60 peds, 200 bullets) and all tuning constants from data-model.md
- [X] T008 [P] Implement `src/crosstownheat/input.py`: `Action` enum (UP, DOWN, LEFT, RIGHT, ENTER_EXIT, HANDBRAKE, FIRE, PAUSE, FULLSCREEN), `KEYMAP` exactly per contracts/controls.md (Arrows+WASD, Enter/F, Space, Left Ctrl, Esc/P, F11), `InputState` with `held(action)` / `pressed(action)` per tick, and `controls_table()` returning rows for the Controls screen
- [X] T009 [P] Implement `Vec2` helpers and angle conventions ("0 = facing up / north, clockwise positive") in `src/crosstownheat/world/geometry.py`
- [X] T010 [P] Write `tools/build_city.py`: from a fixed seed and block plan, emit a 160×160 ASCII map to `src/crosstownheat/data/city.txt` with chars for `ROAD`, `SIDEWALK`, `BUILDING`, `WATER`, `WALL`, `PARK` and `S` respawn markers; outer ring `WATER` on two sides and `WALL` on the others; all roads connected; ≥ 5 respawn points; a winding arterial layout so the shortest NW→SE street route is ≈ 17,000 px
- [X] T011 Run `tools/build_city.py` and commit the generated `src/crosstownheat/data/city.txt` (depends on T010)
- [X] T012 Implement `src/crosstownheat/world/citymap.py`: `TileKind` enum, load `city.txt`, `tile_at(x, y)`, `solid_for_vehicle`/`solid_for_person` (`BUILDING`, `WATER`, `WALL`), `stops_bullet` (`BUILDING`, `WALL`), `respawn_points`, `nearest_respawn(pos)`; validate "map is exactly width×height; outer ring is WATER or WALL; all ROAD tiles form one connected region; ≥ 5 respawn points" and raise a clear error otherwise
- [X] T013 [P] Implement `src/crosstownheat/world/spatial.py`: uniform spatial hash with 128 px cells (`insert`, `remove`, `move`, `query_radius`, `query_rect`)
- [X] T014 [P] Implement `src/crosstownheat/systems/collisions.py`: oriented-rect vs tile-AABB test against solid tiles in the 3×3 tile neighbourhood with push-out and returned impact speed; circle–OBB and circle–circle helpers; DDA tile raycast `line_of_sight(a, b, map)` that is blocked by `BUILDING` tiles
- [X] T015 [P] Implement `src/crosstownheat/render/sprites.py` sprite cache with code-generated original pixel art (FR-036): road/sidewalk/building/water/wall/park 64×64 tiles with lane markings and roof variants; colour-palette helper; `export_all(dir)` used by `tools/export_sprites.py` (create that script too)
- [X] T016 [P] Implement `src/crosstownheat/render/camera.py`: follows a target position; `zoom` in [0.7, 1.0] that eases from 1.0 at rest to 0.7 at top speed (FR-003); `world_to_screen`, visible world rect
- [X] T017 Implement `src/crosstownheat/render/renderer.py`: pre-render map into 1024×1024 px chunk surfaces at load; per frame render visible chunks into an off-screen surface of size `screen / zoom`, then entity layers (decals → people → vehicles → effects), then scale to the screen; HUD drawn unscaled (depends on T012, T015, T016)
- [X] T018 [P] Implement `src/crosstownheat/audio/sfx.py`: `Audio` with `play(name)`, `loop(name)`, `stop(name)`, `set_engine_pitch(speed)`; synthesise 16-bit mono PCM with `array` (square/saw/noise + envelopes) for `gunshot`, `siren`, `engine`, `crash`, `explosion` (FR-037); `NullAudio` with the same API; `create_audio(mute)` returns `NullAudio` and prints one warning line if `pygame.mixer.init()` fails
- [X] T019 Implement `src/crosstownheat/game.py` `GameSession`: window creation (windowed 1280×720 / fullscreen, F11 toggle), fixed 60 Hz update with accumulator and render once per frame, states `PLAYING`/`PAUSED`/`MESSAGE`/`QUIT`, entity collections with caps, clean shutdown via `pygame.quit()` on window close; a `step(input_state)` method usable headless without a display loop (depends on T007, T008, T012, T017, T018)
- [X] T020 Implement `src/crosstownheat/__main__.py` CLI per contracts/cli.md: `--fullscreen`, `--windowed WxH`, `--mute`, `--smoke-frames N`, `--screenshot PATH`, `--scene {street,chase}`, `--fps`; exit codes 0 / 1 (traceback to stderr) / 2 (bad args) (depends on T019)
- [X] T021 [P] Unit tests in `tests/unit/test_input.py` (every contract key maps to the right action; arrows and WASD both work) and `tests/unit/test_citymap.py` (loads, dimensions 160×160, boundary ring, roads connected, ≥ 5 respawn points, solidity rules)
- [X] T022 [P] Unit tests in `tests/unit/test_collisions.py` (OBB push-out from building, no false hits on road, line-of-sight blocked by building) and `tests/unit/test_spatial.py`

**Checkpoint**: `./play.sh` opens a window showing the scrolling city map; foundation ready

---

## Phase 3: User Story 1 - Walk and drive around a living city (Priority: P1) 🎯 MVP

**Goal**: Walk, enter/exit cars and bikes, drive with handbrake, take vehicles from AI drivers, among lane-following traffic and sidewalk pedestrians, with a speed-zooming camera.

**Independent Test**: Launch the game, walk to a vehicle, press F, drive several blocks among traffic, press Enter to get out and walk away (quickstart V2–V6).

### Tests for User Story 1

- [X] T023 [P] [US1] Unit tests in `tests/unit/test_vehicle.py`: acceleration toward top speed per type table, brake then reverse, steering, handbrake lowers grip (drift), collision with building stops and damages proportionally to impact
- [X] T024 [P] [US1] Unit tests in `tests/unit/test_lanes.py`: lane graph covers all road tiles, junctions are road tiles with ≥ 3 road neighbours, BFS path exists between any two junctions
- [X] T025 [P] [US1] Integration test in `tests/integration/test_enter_exit.py`: headless `GameSession`, player walks to a parked car, ENTER_EXIT within 40 px → `IN_VEHICLE`; drive forward 2 s moves the car; ENTER_EXIT → `ON_FOOT` beside the car and the car stays put; entering an AI-driven car ejects the AI driver

### Implementation for User Story 1

- [X] T026 [P] [US1] Implement `src/crosstownheat/entities/vehicle.py`: `VehicleType` table exactly per data-model.md (compact 300/220/2.6/0.90/100, sedan 340/200/2.3/0.88/120, sports 420/300/2.8/0.85/90, bike 380/360/3.4/0.80/50, police 400/280/2.6/0.88/140); `Vehicle` with signed speed, arcade physics (heading, lateral grip, handbrake), `driver` in `PLAYER`/`AI`/`NONE`, colour palette id; bike rider thrown off on impact > 200 px/s
- [X] T027 [P] [US1] Implement `src/crosstownheat/entities/player.py`: `Player` with health 0–100, state `ON_FOOT`/`IN_VEHICLE`/`BUSTED`/`WASTED`, 8-direction walking at 110 px/s, `try_enter(vehicles)` (nearest within 40 px; refuse if `BURNING`/`EXPLODED`), `exit()` placing the player at a free side of the vehicle
- [X] T028 [P] [US1] Implement `src/crosstownheat/entities/pedestrian.py`: mood `CALM`/`FLEEING`/`DOWN`, wander along sidewalk tiles toward waypoints, solid-tile collision
- [X] T029 [P] [US1] Implement `src/crosstownheat/world/lanes.py`: build lane graph (right-hand traffic lane per road direction) and junction graph from `CityMap`; `next_lane_cell`, `random_turn`, `bfs_path(junction_a, junction_b)`
- [X] T030 [P] [US1] Add vehicle and person sprites to `src/crosstownheat/render/sprites.py`: compact, sedan, sports (24×40), bike (12×28), pedestrian and player (12×12) with walk frames, AI colour variants, plus smoke/fire/burnt-shell overlays for later stories
- [X] T031 [US1] Implement `src/crosstownheat/systems/traffic.py`: AI vehicles follow lane cells, random turns at junctions, brake when the cell ahead is occupied (spatial-hash lookahead), first-come junction reservation; spawn/despawn in a ring 1–1.5 screens outside the view to keep ≥ 8 vehicles near the player, cap 40; ~15 % bikes (depends on T026, T029)
- [X] T032 [US1] Implement `src/crosstownheat/systems/crowd.py`: spawn/despawn pedestrians on sidewalks around the player, cap 60 (depends on T028)
- [X] T033 [US1] Wire US1 into `src/crosstownheat/game.py`: player spawn at a respawn point, input → walking/driving, ENTER_EXIT including pulling AI drivers out (driver becomes a fleeing pedestrian), vehicle collisions with tiles/vehicles/people (hitting a pedestrian knocks them `DOWN`), camera follows the player with speed zoom, engine sound pitch follows speed
- [X] T034 [US1] Implement HUD speed readout while driving in `src/crosstownheat/render/hud.py` (FR-030, speed part)
- [X] T035 [US1] Add `street` scene to `src/crosstownheat/scenes.py` (player in a car on a busy road) and wire `--screenshot`/`--smoke-frames` to it in `src/crosstownheat/__main__.py`

**Checkpoint**: MVP — the city is playable for driving/walking; `uv run pytest` passes; `--smoke-frames 600` exits 0

---

## Phase 4: User Story 2 - Always-armed player (Priority: P2)

**Goal**: Pistol always available, Left Ctrl fires ~3 shots/s on foot and from vehicles; bullets damage people and vehicles; vehicles go through damage stages and explode.

**Independent Test**: Press and hold Left Ctrl on foot and while driving; shots travel forward and hit things (quickstart V7–V9).

### Tests for User Story 2

- [X] T036 [P] [US2] Unit tests in `tests/unit/test_weapon.py`: holding FIRE for 1.0 s produces 3 shots (never > 1 per 0.33 s); ammo never decreases; bullet removed on `BUILDING`/`WALL` tile and after `ttl` 0.8 s
- [X] T037 [P] [US2] Unit tests in `tests/unit/test_damage.py`: vehicle state FINE (> 50 %) → SMOKING (25–50 %) → BURNING (≤ 25 %) → EXPLODED 4 s after burning; exploded vehicle cannot be entered; explosion damages actors within 96 px by 50; pedestrian at health 0 becomes `DOWN` and is removed after 5 s

### Implementation for User Story 2

- [X] T038 [P] [US2] Implement `src/crosstownheat/entities/bullet.py`: `Bullet` with pos, vel (900 px/s), owner id, `ttl` 0.8 s
- [X] T039 [P] [US2] Add `Weapon` to `src/crosstownheat/entities/player.py`: kind `PISTOL`, `fire_interval` 0.33 s, cooldown, infinite ammo, damage 15 to people / 8 to vehicles; player always holds one, it can never be null
- [X] T040 [US2] Implement vehicle damage states and burn timer in `src/crosstownheat/entities/vehicle.py` (FINE/SMOKING/BURNING/EXPLODED thresholds from data-model.md; explosion event; burnt shell despawns 30 s after going off-screen)
- [X] T041 [US2] Implement shooting and bullet hits in `src/crosstownheat/systems/combat.py`: spawn bullet at player (or vehicle front when driving) in the facing direction; bullet vs people/vehicles via spatial hash; apply damage; explosions damage actors within 96 px (50) and destroy player's vehicle → player damage; pedestrians within 250 px of a gunshot/explosion switch to `FLEEING` for 6 s
- [X] T042 [US2] Implement player damage sources in `src/crosstownheat/entities/player.py`: bullet 15, run over (∝ speed, max 60), explosion 50, hard crash in vehicle (impact > 250 px/s) 10
- [X] T043 [P] [US2] Add effect sprites in `src/crosstownheat/render/sprites.py`: muzzle flash, bullet, small cartoony pixel splat decal, explosion frames
- [X] T044 [US2] Render bullets, muzzle flash, damage smoke/fire, explosions, and down pedestrians with splat that fades over 5 s then is removed (FR-016) in `src/crosstownheat/render/renderer.py`; play `gunshot`, `crash`, `explosion` sounds
- [X] T045 [US2] Add health bar to `src/crosstownheat/render/hud.py` (FR-030, health part)

**Checkpoint**: US1 + US2 work together; shooting and destruction feel right

---

## Phase 5: User Story 3 - Police chase when the player breaks the law (Priority: P3)

**Goal**: Crimes raise a 0–4 star wanted level; police cars with sirens chase, ram and block; officers arrest or shoot; escaping decays the level; Busted/Wasted respawn.

**Independent Test**: Shoot or run over a pedestrian, confirm stars and a chasing police car within 10 s, then escape out of sight and confirm the level clears (quickstart V10–V14).

### Tests for User Story 3

- [X] T046 [P] [US3] Unit tests in `tests/unit/test_wanted.py`: crime heat values (ped shot/killed +1, ped run over +1, police car shot/rammed +2, officer shot +3, vehicle destroyed +1, theft seen by officer +1); thresholds 1/3/6/10 → 1–4 stars; any crime gives ≥ 1 star; after 15 s unseen stars −1 and heat resets to that star's threshold; quota 1/2/3/4 cars
- [X] T047 [P] [US3] Integration test in `tests/integration/test_police_chase.py`: headless session, player shoots a pedestrian → ≥ 1 star and at least one police unit in `PURSUE` within 10 s of sim time; teleport player out of sight → wanted reaches 0 within 20 s; officer within 24 px of a stationary on-foot player for 1.0 s → `BUSTED` → respawn with health 100, 0 stars; player in an exploding car → `WASTED` → respawn

### Implementation for User Story 3

- [X] T048 [P] [US3] Implement `src/crosstownheat/systems/wanted.py`: `WantedLevel` with `stars` 0–4, `heat`, `unseen_timer`; `report_crime(kind)`; `update(dt, seen)`; `quota()` (1★ 1 car, 2★ 2, 3★ 3 + officers shoot, 4★ 4 + 1 roadblock)
- [X] T049 [P] [US3] Implement `src/crosstownheat/entities/police.py`: `PoliceUnit` (police vehicle, 2 `Officer`s with health 60, mode `PATROL`/`PURSUE`/`RAM`/`ROADBLOCK`/`ON_FOOT`, path refreshed every 1 s, `sees_player` = within 500 px and line of sight); `Officer` can arrest and shoots only at wanted ≥ 3
- [X] T050 [US3] Implement `src/crosstownheat/systems/dispatch.py`: spawn units off-screen up to the quota, BFS pathing via junction graph then direct pursuit within 300 px, ram when close, deploy officers on foot at 3★+ (they shoot), roadblock of 2 cars across a road ahead of the player at 4★, replace destroyed units after 5 s, return to `PATROL` and despawn off-screen at 0 stars (depends on T048, T049)
- [X] T051 [US3] Hook crime reporting into `src/crosstownheat/systems/combat.py` and `src/crosstownheat/game.py` (pedestrian shot/run over, police shot/rammed, officer shot, vehicle destroyed, vehicle stolen while an officer sees the player) (depends on T048)
- [X] T052 [US3] Implement Busted/Wasted flow in `src/crosstownheat/game.py`: arrest rule (officer within 24 px, player speed ≈ 0 for 1.0 s, wanted > 0), death rule (health 0 or inside an exploding vehicle), `MESSAGE` state for 3 s, respawn at `nearest_respawn` with health 100 and 0 stars, clear police
- [X] T053 [P] [US3] Add police car sprite with light-bar frames and officer sprite in `src/crosstownheat/render/sprites.py`; render flashing lights in `src/crosstownheat/render/renderer.py`; loop `siren` sound while any unit is pursuing
- [X] T054 [US3] Add wanted stars (shown while > 0) and "BUSTED"/"WASTED" banners to `src/crosstownheat/render/hud.py` (FR-021, FR-025)
- [X] T055 [US3] Add `chase` scene to `src/crosstownheat/scenes.py` (player driving at 3★ with police in pursuit)

**Checkpoint**: Full chase loop works; US1–US3 independently verified

---

## Phase 6: User Story 4 - Pause, help and quit (Priority: P4)

**Goal**: Pause menu with Resume, Controls and Quit; automatic pause on focus loss; clean exit.

**Independent Test**: Press Esc during play, view Controls, resume, then Quit, and confirm no process remains (quickstart V15–V16).

### Tests for User Story 4

- [X] T056 [P] [US4] Integration test in `tests/integration/test_pause.py`: PAUSE freezes simulation (entity positions unchanged over 60 ticks); `WINDOWFOCUSLOST` event → `PAUSED`; Controls screen rows equal `input.controls_table()`; Quit → `QUIT` state and `step` stops

### Implementation for User Story 4

- [X] T057 [US4] Implement `src/crosstownheat/ui/menus.py`: pause menu (Resume / Controls / Quit, ↑/↓ + Enter navigation, Esc/P closes) and Controls screen rendered from `input.controls_table()` (FR-032, contracts/controls.md)
- [X] T058 [US4] Wire menus into `src/crosstownheat/game.py`: Esc/P toggles `PAUSED`, `WINDOWFOCUSLOST` auto-pauses, Quit and window close stop audio and call `pygame.quit()` so no process is left behind

**Checkpoint**: All four user stories are functional

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Performance, Linux validation, README (Principle III / FR-035)

- [X] T059 [P] Integration smoke test in `tests/integration/test_smoke.py`: run `crosstownheat --smoke-frames 3600` headless as a subprocess and assert exit code 0; run `--screenshot` for both scenes and assert valid PNGs are written
- [X] T060 Performance pass: with `--fps` during a 4★ chase, profile with `cProfile` and optimise hot paths (chunk culling, spatial queries, sprite rotation caching in 64 pre-rotated angles) until ≥ 58 FPS at 1280×720 (SC-003)
- [X] T061 Tune city size and vehicle speeds so the NW→SE drive takes ≥ 2 min (FR-002, quickstart V6); regenerate `src/crosstownheat/data/city.txt` via `tools/build_city.py` if needed
- [X] T062 Generate real screenshots `docs/screenshots/street.png` and `docs/screenshots/chase.png` with `./play.sh --screenshot ... --scene ...`
- [X] T063 Write `README.md` in a warm, conversational voice (short paragraphs, no buzzwords): what the game is and why it's fun, both screenshots, Linux setup (`git clone`, `./setup.sh`, `./play.sh`), controls table matching contracts/controls.md, tips for losing the cops, troubleshooting (uv not on PATH → open a new terminal; no sound → check audio device / `--mute`; Wayland/X11 window issues → `SDL_VIDEODRIVER=x11 ./play.sh`), and a note that all art and sound are generated by code
- [X] T064 [P] Add `ASSETS.md` stating all sprites, sounds, names and the city layout are original and generated in this repository (Principle IV)
- [X] T065 Run every scenario in `specs/001-open-city-driving/quickstart.md` (V1–V20) on Linux, fix any failures, and record the results at the bottom of quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational; uses US1's `Vehicle`/`Player`/`Pedestrian` (T026–T028) as targets and for firing from vehicles
- **US3 (Phase 5)**: Depends on Foundational and on US1 lanes/vehicles (T026, T029); crime reports hook into US2 combat (T041)
- **US4 (Phase 6)**: Depends on Foundational only - can be built in parallel with US1–US3
- **Polish (Phase 7)**: Depends on all user stories

### User Story Dependencies

- **US1 (P1)**: Foundational only — MVP
- **US2 (P2)**: needs US1 entities (T026–T028)
- **US3 (P3)**: needs US1 (T026, T029) and US2 combat (T041)
- **US4 (P4)**: independent

### Within Each User Story

- Entity modules ([P]) before systems; systems before `game.py` wiring; HUD/scenes last
- Tests in the same phase can be written first or alongside; all must pass at the checkpoint

### Parallel Opportunities

- Setup: T003, T004, T005
- Foundational: T007, T008, T009, T010, T013, T014, T015, T016, T018, then T021, T022
- US1: T023–T030 together, then T031/T032 in parallel
- US2: T036–T039 and T043 together
- US3: T046–T049 and T053 together
- US4 can run alongside US1–US3
- Polish: T059 and T064 alongside the others

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "Unit tests for vehicle physics in tests/unit/test_vehicle.py"
Task: "Unit tests for lane graph in tests/unit/test_lanes.py"
Task: "Integration test enter/exit in tests/integration/test_enter_exit.py"

# Entities together:
Task: "Vehicle + VehicleType in src/crosstownheat/entities/vehicle.py"
Task: "Player in src/crosstownheat/entities/player.py"
Task: "Pedestrian in src/crosstownheat/entities/pedestrian.py"
Task: "Lane graph in src/crosstownheat/world/lanes.py"
Task: "Vehicle/person sprites in src/crosstownheat/render/sprites.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart V1–V6, `uv run pytest`, `--smoke-frames 600`
5. Demo the drivable city

### Incremental Delivery

1. Setup + Foundational → scrolling city
2. + US1 → walk/drive with traffic (MVP)
3. + US2 → always-armed pistol, destruction
4. + US3 → police and wanted level
5. + US4 → pause/controls/quit
6. Polish → performance, screenshots, README, full quickstart pass

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Game logic (world/entities/systems) must not import render/audio so it stays testable headless
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
