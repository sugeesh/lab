# Data Model: Open-City Driving Game

**Feature**: `001-open-city-driving` | **Date**: 2026-12-01

All state lives in memory for one play session; nothing is saved to disk (no save games in
scope). Units: positions/sizes in world pixels, angles in radians (0 = facing up / north,
clockwise positive), time in seconds.

## CityMap

| Field | Type | Notes |
|---|---|---|
| width, height | int | 160 × 160 tiles |
| tile_size | int | 64 px |
| tiles | 2D grid of `TileKind` | loaded from `data/city.txt` |
| lane_graph | graph of lane cells | derived from road tiles at load |
| junctions | list of tile coords | 2×2 clusters of `+` tiles in `city.txt` |
| respawn_points | list of positions | tiles marked `S`; on sidewalks away from water |

**TileKind**: `ROAD`, `SIDEWALK`, `BUILDING`, `WATER`, `WALL`, `PARK`.
Solid for vehicles: `BUILDING`, `WATER`, `WALL`. Solid for people: `BUILDING`, `WATER`, `WALL`.
Bullets stop at: `BUILDING`, `WALL`.

**Validation**: map is exactly width×height; outer ring is `WATER` or `WALL` (boundary);
all `ROAD` tiles form one connected region; ≥ 5 respawn points.

## Actor (shared base)

| Field | Type | Notes |
|---|---|---|
| id | int | unique per session |
| pos | Vec2 | world px |
| angle | float | facing |
| health | int | 0–100 |
| alive | bool | false when health = 0 |

## Player (Actor)

| Field | Type | Notes |
|---|---|---|
| state | `ON_FOOT` / `IN_VEHICLE` / `BUSTED` / `WASTED` | see transitions |
| vehicle | Vehicle? | set when `IN_VEHICLE` |
| weapon | Weapon | always the pistol; never null |
| walk_speed | float | 110 px/s |

**Rules**: health starts at 100; damage sources: bullet 15, run over by vehicle (∝ speed,
max 60), explosion within 96 px 50, hard crash in vehicle (impact > 250 px/s) 10.

**State transitions**:

```text
ON_FOOT --enter (near vehicle ≤ 40 px, vehicle not BURNING/EXPLODED)--> IN_VEHICLE
IN_VEHICLE --exit--> ON_FOOT (placed at free side of vehicle)
ON_FOOT --officer within 24 px & player speed ≈ 0 for 1.0 s & wanted > 0--> BUSTED
any --health = 0 or vehicle EXPLODED while inside--> WASTED
BUSTED / WASTED --after 3 s message--> ON_FOOT at nearest respawn point (health 100, wanted 0)
```

## Weapon

| Field | Type | Notes |
|---|---|---|
| kind | `PISTOL` | only kind this feature |
| fire_interval | float | 0.33 s (~3 shots/s) |
| cooldown | float | time until next shot allowed |
| ammo | infinite | never decremented |
| damage | int | 15 to people; 8 to vehicles |

## Bullet

| Field | Type | Notes |
|---|---|---|
| pos, vel | Vec2 | speed 900 px/s |
| owner | Actor id | player or officer |
| ttl | float | 0.8 s |

Removed on hit (person, vehicle) or on `BUILDING`/`WALL` tile.

## VehicleType

| Name | Kind | Top speed | Accel | Turn rate | Grip | Max HP |
|---|---|---|---|---|---|---|
| compact | car | 300 | 220 | 2.6 | 0.90 | 100 |
| sedan | car | 340 | 200 | 2.3 | 0.88 | 120 |
| sports | car | 420 | 300 | 2.8 | 0.85 | 90 |
| bike | motorbike | 380 | 360 | 3.4 | 0.80 | 50 |
| police | car | 400 | 280 | 2.6 | 0.88 | 140 |

Cars (incl. police) are 28×48 px; the bike is 12×28 px.
Bike: rider is thrown off (becomes `ON_FOOT`, takes crash damage) on impact > 200 px/s.

## Vehicle (Actor-like)

| Field | Type | Notes |
|---|---|---|
| type | VehicleType | |
| speed | float | signed, along heading |
| damage_state | `FINE` / `SMOKING` / `BURNING` / `EXPLODED` | derived from health |
| driver | `PLAYER` / `AI` / `NONE` | |
| color | palette id | for sprite variant |
| siren_on | bool | police only |
| burn_timer | float | explodes 4 s after entering `BURNING` |

**Damage state**: FINE (> 50 %) → SMOKING (25–50 %) → BURNING (≤ 25 %, 4 s timer) → EXPLODED
(burnt shell, cannot be entered; explosion damages actors within 96 px; despawned after 30 s
off-screen).

## Pedestrian (Actor)

| Field | Type | Notes |
|---|---|---|
| health | int | 15, so one pistol shot puts a pedestrian down (spec Story 2, scenario 4) |
| mood | `CALM` / `FLEEING` / `DOWN` | |
| target | Vec2 | next sidewalk waypoint |
| down_timer | float | fades after 5 s, then removed (FR-016) |

`CALM → FLEEING` on gunshot/explosion within 250 px; `FLEEING → CALM` after 6 s.
Any → `DOWN` at health 0 (pixel splat decal shown, fades with body).

## PoliceUnit

| Field | Type | Notes |
|---|---|---|
| vehicle | Vehicle (type police) | |
| officers | list of Officer (2) | inside car until deployed |
| mode | `PATROL` / `PURSUE` / `RAM` / `ROADBLOCK` / `ON_FOOT` | |
| path | list of junction nodes | refreshed every 1 s |
| sees_player | bool | line-of-sight check, 500 px |

**Officer** (Actor): can arrest; shoots only at wanted ≥ 3; health 60.

## WantedLevel

| Field | Type | Notes |
|---|---|---|
| stars | int | 0–4 |
| heat | float | accumulates per crime; stars = thresholds 1/3/6/10 |
| unseen_timer | float | seconds since any unit saw the player |

**Crime heat** (FR-020): ped shot/killed +1, ped run over +1, police car hit by bullet or
rammed +2, officer shot +3, vehicle destroyed +1, vehicle stolen while seen by officer +1.
Any crime sets stars to at least 1.

**Decay** (FR-024): when `unseen_timer ≥ 15 s`, stars −1, heat set to that star's threshold,
timer resets. At 0 stars all police units return to `PATROL` and despawn off-screen.

**Police quota** (FR-022): 1★ 1 car, 2★ 2 cars, 3★ 3 cars + officers shoot, 4★ 4 cars + 1
roadblock. Destroyed units are replaced after 5 s while the level holds.

## GameSession

| Field | Type | Notes |
|---|---|---|
| state | `PLAYING` / `PAUSED` / `MESSAGE` (Busted/Wasted) / `QUIT` | |
| player, map, wanted | | |
| vehicles, pedestrians, police, bullets, decals | collections | caps: 40 vehicles, 60 peds, 200 bullets |
| camera | Camera(pos, zoom 0.7–1.0) | zoom follows player speed |
| audio | Audio or NullAudio | |
