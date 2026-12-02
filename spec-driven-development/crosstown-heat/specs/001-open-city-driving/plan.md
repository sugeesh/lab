# Implementation Plan: Open-City Driving Game

**Branch**: `001-open-city-driving` | **Date**: 2026-12-01 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-open-city-driving/spec.md`

## Summary

Build "Crosstown Heat", an original top-down retro pixel-art open-city game for
Linux. The player walks or drives cars and motorbikes through a fixed city full of AI traffic
and pedestrians, always carries a pistol fired with Left Ctrl, and gets chased by police
according to a 0–4 star wanted level. Technical approach: Python 3.12 + pygame-ce managed by
uv (run from source with `./setup.sh` then `./play.sh`). Sprites and sound effects are generated
by code at startup. The fixed city is an ASCII tile map in the repo. Simulation runs on a fixed
60 Hz timestep, with chunked map rendering, arcade vehicle physics and simple
lane/junction-graph AI. A headless mode supports pytest, smoke runs and real-renderer
screenshots for the README. Details: [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.12 (pinned via uv; system Python not required)

**Primary Dependencies**: pygame-ce 2.5.x (runtime); pytest 8.x (dev). No others.

**Storage**: Files only. Read-only `crosstownheat/data/city.txt` map; no save data.

**Testing**: pytest, headless via `SDL_VIDEODRIVER=dummy` / `SDL_AUDIODRIVER=dummy`

**Target Platform**: x86_64 desktop Linux, Ubuntu LTS reference (X11 and Wayland)

**Project Type**: Desktop game (single project, run from source)

**Performance Goals**: steady 60 FPS at 1280×720 on integrated graphics during a 4★ chase

**Constraints**: offline after setup; no sudo; starts without audio device; caps of 40 vehicles,
60 pedestrians, 200 bullets; clean exit with no orphan processes

**Scale/Scope**: 1 city (160×160 tiles, 10,240 px square), 5 vehicle types, ~4 screens/menus,
~25 source modules

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Pre-research | Post-design |
|---|---|---|---|
| I. Linux-First Playability | Runs on stock Ubuntu with documented copy-paste commands; smoke test on Linux | ✅ uv + pygame-ce wheels, no sudo | ✅ `setup.sh`/`play.sh` contract, `--smoke-frames`, quickstart V1–V19 |
| II. Classic Controls | Default layout matches constitution; shown in-game and README | ✅ | ✅ [contracts/controls.md](contracts/controls.md); Controls screen built from the same keymap |
| III. Human-Friendly README | README with real screenshots, setup, controls, troubleshooting | ✅ planned | ✅ `--screenshot` renders real scenes to `docs/screenshots/` (V20) |
| IV. Original Content | No copyrighted names/art/maps/audio | ✅ code-generated art/sfx, original title | ✅ No asset files shipped; city authored in repo |
| V. Simplicity & Verifiable Builds | Small stack, one-command start, headless tests | ✅ 1 runtime dependency | ✅ pytest headless; no extra engines |
| Platform constraints | 60 FPS @720p, windowed+fullscreen, no-audio OK, pinned deps | ✅ | ✅ chunked rendering, NullAudio, `uv.lock` |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-open-city-driving/
├── plan.md              # This file
├── research.md          # Phase 0 decisions
├── data-model.md        # Entities, rules, state transitions
├── quickstart.md        # Setup + validation scenarios
├── contracts/
│   ├── cli.md           # setup.sh / play.sh contract
│   └── controls.md      # keyboard contract
└── tasks.md             # Phase 2 (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
pyproject.toml            # package "crosstownheat", script entry point, pinned deps
uv.lock
.python-version           # 3.12
setup.sh                  # install uv if missing + uv sync
play.sh                   # uv run crosstownheat "$@"
README.md                 # friendly guide + screenshots (Principle III)
docs/screenshots/         # PNGs rendered by --screenshot
tools/
├── build_city.py         # generates data/city.txt once (fixed seed), then committed
└── export_sprites.py     # dump generated sprites to PNG for review

src/crosstownheat/
├── __main__.py           # CLI parsing (contracts/cli.md) → Game
├── config.py             # title, window size, tuning constants
├── session.py            # GameSession: headless simulation, fixed 60 Hz step, states
├── game.py               # Game app: window, frame loop, rendering, audio, menus
├── input.py              # KEYMAP + action state (contracts/controls.md)
├── world/
│   ├── citymap.py        # load city.txt, tiles, solidity, respawn points
│   ├── lanes.py          # lane graph + junction graph, BFS paths
│   └── spatial.py        # spatial hash
├── entities/
│   ├── player.py
│   ├── vehicle.py        # VehicleType table, arcade physics, damage states
│   ├── pedestrian.py
│   ├── police.py         # PoliceUnit, Officer
│   └── bullet.py
├── systems/
│   ├── collisions.py     # OBB vs tiles, actor/actor, bullets
│   ├── traffic.py        # AI driving + spawn/despawn ring
│   ├── crowd.py          # pedestrian spawning/fleeing
│   ├── wanted.py         # heat, stars, decay, police quota
│   └── dispatch.py       # police spawning, pursuit, roadblocks
├── render/
│   ├── sprites.py        # code-generated pixel art + cache
│   ├── camera.py         # follow + speed zoom
│   ├── renderer.py       # chunked map, layers, effects, decals
│   └── hud.py            # health, stars, speed, Busted/Wasted
├── audio/
│   └── sfx.py            # synthesised effects, Audio / NullAudio
├── ui/
│   └── menus.py          # pause menu, controls screen
├── scenes.py             # scripted scenes for --screenshot / --smoke-frames
└── data/
    └── city.txt

tests/
├── unit/                 # keymap, citymap, lanes, vehicle physics, wanted, weapon cooldown
└── integration/          # headless Game: enter/exit, shoot→wanted→police→escape, busted/wasted, smoke
```

**Structure Decision**: Single Python package under `src/crosstownheat/` with logic split into
world, entities, systems, render, audio and ui layers. Game logic (world/entities/systems) does
not import the render or audio modules, so it can be tested headlessly. Tests live in `tests/`,
split into unit and integration.

## Complexity Tracking

No constitution violations to justify.
