# Contract: Keyboard Controls

Default bindings (Constitution Principle II, FR-031). Arrows and WASD are both active at once.
Bindings use key positions, so they work under X11 and Wayland on a US layout.

| Action | Keys | On foot | In vehicle |
|---|---|---|---|
| Up | ↑ / W | walk up the screen | accelerate |
| Down | ↓ / S | walk down the screen | brake, then reverse |
| Left | ← / A | walk left | steer left |
| Right | → / D | walk right | steer right |
| Enter/exit vehicle | Enter / F | enter nearest vehicle ≤ 40 px | get out |
| Handbrake / jump | Space | short hop (cosmetic) | handbrake (drift) |
| Fire | Left Ctrl | fire pistol forward | fire pistol forward from vehicle |
| Pause | Esc / P | open/close pause menu | open/close pause menu |
| Pause menu navigate | ↑ / ↓, Enter | — | — |
| Fullscreen toggle | F11 | — | — |

Reserved (not in this feature): Z / X weapon cycling.

On foot, movement is screen-relative in 8 directions (diagonals by holding two keys) and the
character faces the way they walk; that facing is the direction the pistol fires.

**Guarantees**

- Holding Fire shoots repeatedly at ~3 shots/s; never more than one shot per 0.33 s.
- The pause menu's Controls screen shows this exact table, generated from the same keymap
  the game uses, so it can't get out of date.
- Losing window focus pauses the game.
