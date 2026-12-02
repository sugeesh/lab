<!--
Sync Impact Report
==================
Version change: (unversioned template) → 1.0.0
Modified principles: all template placeholders replaced (initial ratification)
  - [PRINCIPLE_1_NAME] → I. Linux-First Playability (NON-NEGOTIABLE)
  - [PRINCIPLE_2_NAME] → II. Familiar Classic Keyboard Controls
  - [PRINCIPLE_3_NAME] → III. Human-Friendly Documentation with Screenshots
  - [PRINCIPLE_4_NAME] → IV. Original Content, Genre-Inspired
  - [PRINCIPLE_5_NAME] → V. Simplicity and Verifiable Builds
Added sections:
  - Platform & Technical Constraints (was [SECTION_2_NAME])
  - Development Workflow & Quality Gates (was [SECTION_3_NAME])
  - Governance (filled)
Removed sections: none
Templates requiring updates:
  - .specify/templates/plan-template.md ⚠ not modified by this command; its
    "Constitution Check" gate reads this file at runtime
  - .specify/templates/spec-template.md ⚠ not modified (reads at runtime)
  - .specify/templates/tasks-template.md ⚠ not modified (reads at runtime)
Follow-up TODOs: none
-->

# GTA-2 Constitution

## Core Principles

### I. Linux-First Playability (NON-NEGOTIABLE)

- The game MUST install, launch, and be fully playable on a stock desktop Linux machine
  (current Ubuntu LTS as the reference distro) without crashes, missing-library errors,
  or manual patching.
- Setup MUST be achievable with documented, copy-pasteable commands; no Windows-only
  tooling, drivers, or proprietary runtimes may be required.
- Every release candidate MUST be smoke-tested on Linux: launch, start a game, drive,
  walk, enter/exit a vehicle, pause, and quit cleanly.
- Any Linux-specific defect that blocks play is a release blocker.

Rationale: Linux is the primary target; "works on my machine" elsewhere does not count.

### II. Familiar Classic Keyboard Controls

- The default key layout MUST follow the classic top-down GTA-style PC defaults so players
  can pick it up with no learning curve:
  - Arrow keys / W A S D: move on foot; accelerate, brake/reverse, and steer in a vehicle
  - Enter / F: enter or exit a vehicle
  - Space: handbrake (in vehicle) / jump (on foot)
  - Left Ctrl: fire / attack
  - Z / X: cycle weapons
  - Esc / P: pause menu
- Controls MUST work on standard US keyboard layouts under Linux (X11 and Wayland).
- The in-game help or pause menu and the README MUST show the current key bindings.

Rationale: The user explicitly asked for the familiar default layout; matching muscle
memory matters more than novelty here.

### III. Human-Friendly Documentation with Screenshots

- The README MUST include: a short, warm introduction to the game, at least one real
  in-game screenshot, Linux install/run steps, a controls table, and a troubleshooting note
  for common Linux issues.
- README prose MUST read as if written by a person who enjoys the game: conversational,
  plain language, short paragraphs. Marketing filler, robotic lists of buzzwords, and
  boilerplate phrasing are not acceptable.
- Screenshots MUST be captured from the actual running build (not mockups) and stored in
  the repository (e.g. `docs/screenshots/`) so they render on the repo page.
- Any change that alters gameplay, controls, or setup MUST update the README in the same
  change.

Rationale: The README is the first thing a player sees; it must be accurate, inviting,
and visibly backed by the real game.

### IV. Original Content, Genre-Inspired

- The game is an original top-down open-city action/driving game in the spirit of the
  genre. It MUST NOT reuse copyrighted names, characters, art, music, maps, logos, or
  assets from any existing commercial game.
- All bundled assets MUST be original or under a license that permits redistribution,
  with attribution recorded in the repository.
- Keyboard layout conventions (Principle II) are functional and MAY match genre defaults.

Rationale: Keeps the project legally safe to share and publish.

### V. Simplicity and Verifiable Builds

- Prefer a small, well-supported, cross-platform game stack with Linux packages readily
  available; avoid dependencies that need compiling exotic native code.
- One command MUST start the game from a fresh checkout after documented setup.
- Core logic (movement, collisions, vehicle enter/exit, input mapping) SHOULD have
  automated tests that run headlessly on Linux.
- New complexity (engines, frameworks, build systems) MUST be justified in the plan.

Rationale: Fewer moving parts means fewer ways for the game to break on a player's machine.

## Platform & Technical Constraints

- Reference platform: x86_64 desktop Linux (Ubuntu LTS); other distros are best-effort.
- Target performance: a steady 60 FPS at 1280×720 on modest integrated graphics.
- The game MUST run in windowed and fullscreen modes and handle window close and Esc
  without leaving orphan processes.
- Audio failure (no sound device) MUST NOT prevent the game from starting.
- Dependencies MUST be pinned, and installation steps MUST be listed in the README.

## Development Workflow & Quality Gates

- Every feature follows the Spec Kit flow: specify → plan → tasks → implement.
- Each plan MUST include a Constitution Check confirming Principles I–V.
- Before a change is considered done:
  1. The game launches and is playable on Linux (Principle I smoke test).
  2. Default controls match Principle II.
  3. README text and screenshots are current (Principle III).
  4. No unlicensed or copyrighted third-party assets were added (Principle IV).
  5. Automated tests, where present, pass headlessly on Linux.

## Governance

- This constitution supersedes other project practices. Where a spec, plan, or task
  conflicts with it, the constitution wins until it is amended.
- Amendments are made via `/speckit-constitution`, recorded with a Sync Impact Report,
  and committed with a message describing the change.
- Versioning follows semantic versioning: MAJOR for removing or redefining principles,
  MINOR for adding principles or materially expanding guidance, PATCH for wording fixes.
- Compliance is reviewed at plan time (Constitution Check) and before each release using
  the quality gates above.

**Version**: 1.0.0 | **Ratified**: 2026-12-01 | **Last Amended**: 2026-12-01
