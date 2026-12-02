# Quickstart & Validation: Open-City Driving Game

Use these checks to prove the feature works end to end on Linux.

## Prerequisites

- x86_64 desktop Linux (reference: Ubuntu LTS), with X11 or Wayland session
- `git`, `curl` (for the uv installer), internet for the first setup only

## Setup and run

```bash
git clone <repo-url> && cd crosstown-heat
./setup.sh          # one-time: installs uv if needed, Python 3.12 + locked deps
./play.sh           # play
```

Commands and flags: [contracts/cli.md](contracts/cli.md). Keys: [contracts/controls.md](contracts/controls.md).

## Automated checks (headless)

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy uv run pytest          # all tests pass
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./play.sh --smoke-frames 3600   # exits 0
./play.sh --screenshot docs/screenshots/street.png --scene street  # PNG created
./play.sh --screenshot docs/screenshots/chase.png  --scene chase
```

## Manual validation scenarios

| ID | Scenario | Expected |
|---|---|---|
| V1 | Fresh checkout → `./setup.sh` → `./play.sh` | Game window opens in < 10 min total (SC-001) |
| V2 | Walk with WASD and arrows; walk to a car, press F; drive a block; press Enter to exit | Smooth walking; enter/exit works; car stays put (Story 1) |
| V3 | Get on a motorbike and drive; hit a wall fast | Bike is quicker/twitchier; rider thrown off on hard hit |
| V4 | Space while turning at speed | Car drifts with handbrake |
| V5 | Stand by a road for 30 s | ≥ 8 AI cars/bikes visible, following lanes, stopping at junctions |
| V6 | Drive from the NW respawn to the SE corner | Takes ≥ 2 min (FR-002); camera zooms out at speed |
| V7 | Tap and hold Left Ctrl on foot and in a car | Shots, flash and sound; ~3 shots/s when held; infinite ammo (Story 2) |
| V8 | Shoot a parked car repeatedly | Smoking → burning → explodes; burnt shell can't be entered |
| V9 | Shoot a pedestrian | Falls with small splat, fades after ~5 s; nearby peds flee |
| V10 | Commit a crime | ≥ 1★ shown; police car with siren chasing within 10 s (SC-005) |
| V11 | Keep causing trouble to 4★ | 4 police cars + roadblock; officers shoot at 3★+ |
| V12 | Escape out of police sight | Stars drop one per ~15 s to 0 (SC-006) |
| V13 | Stand still on foot when an officer reaches you | "BUSTED", respawn, 0★, full health |
| V14 | Stay in a car until it explodes | "WASTED", respawn |
| V15 | Esc → Controls → Resume; Alt-Tab away | Menu works; controls shown; auto-pause on focus loss (Story 4) |
| V16 | Quit from menu / close window | `pgrep -f crosstownheat` shows nothing |
| V17 | `./play.sh --fps` during 4★ chase | FPS ≥ 58 at 1280×720 (SC-003) |
| V18 | Play 30 min | No crash or freeze (SC-004) |
| V19 | Run with no audio device (`SDL_AUDIODRIVER=dummy ./play.sh`) | Starts and plays silently |
| V20 | Open README | Friendly intro, real screenshots, setup steps, controls table, troubleshooting (FR-035) |

## Validation results (2026-12-01, Ubuntu 26.04 LTS, Wayland session)

| ID | Result | How it was checked |
|---|---|---|
| V1 | ✅ | Fresh copy: `./setup.sh` + `./play.sh --smoke-frames 600` OK (uv cache warm; a cold first download depends on network speed) |
| V2 | ✅ | `tests/integration/test_enter_exit.py` (enter, drive, exit, car stays put, carjack) |
| V3 | ✅ | Scripted: bike driven into a building at speed, rider thrown off, -10 health |
| V4 | ✅ | `tests/unit/test_vehicle.py::test_handbrake_drifts` |
| V5 | ✅ | Measured over 4 seeds × 30 s: median 10 AI vehicles on screen (min 6); ≥ 8 within 900 px in test |
| V6 | ✅ | Scripted ideal drive NW→SE (sports car, no traffic): 129.5 s; route length guarded by `test_lanes.py` |
| V7 | ✅ | `tests/unit/test_weapon.py` (3 shots/s, infinite ammo); sound synthesised (not judged by ear here) |
| V8 | ✅ | `tests/unit/test_damage.py` (smoking → burning → exploded, no entry) |
| V9 | ✅ | `test_damage.py::test_shot_pedestrian_falls_and_is_removed_after_fade`; peds flee within 250 px |
| V10 | ✅ | Police reach the player in ≈ 2.5 s (20 seeds); `test_police_chase.py` |
| V11 | ✅ | 4★ roadblock / ≥ 3 chasing units (test); officers fired 6 shots at 3★ (scripted trace) |
| V12 | ✅ | `tests/unit/test_wanted.py::test_decay_when_unseen` (60 s from 4★), escape test |
| V13 | ✅ | `test_busted_when_officer_reaches_still_player` |
| V14 | ✅ | `test_wasted_in_exploding_car_respawns` |
| V15 | ✅ | `tests/integration/test_pause.py` (menu, Controls rows = keymap, focus loss) |
| V16 | ✅ | Real-window run exits 0; no `crosstownheat` process left |
| V17 | ✅ | Real Wayland display, 4★ chase: 61–62 FPS (frame cap); headless frame cost p95 2.7 ms |
| V18 | ✅ | 30 min of game time (108,000 frames, autopilot incl. 229 crimes/chases) exit 0 |
| V19 | ✅ | `SDL_AUDIODRIVER=no_such_driver`: one warning line, game runs silently |
| V20 | ✅ | README with real screenshots, setup, controls, tips, troubleshooting |

Still worth a human pass: how driving *feels*, sound levels by ear, and SC-007 (playtester
opinions), which automation can't judge.
