"""Keyboard bindings (specs/001-open-city-driving/contracts/controls.md)."""

from dataclasses import dataclass, field
from enum import Enum, auto

import pygame


class Action(Enum):
    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()
    ENTER_EXIT = auto()
    HANDBRAKE = auto()
    FIRE = auto()
    PAUSE = auto()
    FULLSCREEN = auto()


KEYMAP: dict[Action, tuple[int, ...]] = {
    Action.UP: (pygame.K_UP, pygame.K_w),
    Action.DOWN: (pygame.K_DOWN, pygame.K_s),
    Action.LEFT: (pygame.K_LEFT, pygame.K_a),
    Action.RIGHT: (pygame.K_RIGHT, pygame.K_d),
    Action.ENTER_EXIT: (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_f),
    Action.HANDBRAKE: (pygame.K_SPACE,),
    Action.FIRE: (pygame.K_LCTRL,),
    Action.PAUSE: (pygame.K_ESCAPE, pygame.K_p),
    Action.FULLSCREEN: (pygame.K_F11,),
}

# Human-readable rows for the in-game Controls screen and README.
_LABELS: list[tuple[Action, str, str]] = [
    (Action.UP, "Up / W", "Walk up / accelerate"),
    (Action.DOWN, "Down / S", "Walk down / brake & reverse"),
    (Action.LEFT, "Left / A", "Walk left / steer left"),
    (Action.RIGHT, "Right / D", "Walk right / steer right"),
    (Action.ENTER_EXIT, "Enter / F", "Get in or out of a vehicle"),
    (Action.HANDBRAKE, "Space", "Handbrake (in vehicle) / hop (on foot)"),
    (Action.FIRE, "Left Ctrl", "Fire your pistol"),
    (Action.PAUSE, "Esc / P", "Pause menu"),
    (Action.FULLSCREEN, "F11", "Toggle fullscreen"),
]

_KEY_TO_ACTIONS: dict[int, list[Action]] = {}
for _action, _keys in KEYMAP.items():
    for _k in _keys:
        _KEY_TO_ACTIONS.setdefault(_k, []).append(_action)


def actions_for_key(key: int) -> list[Action]:
    return _KEY_TO_ACTIONS.get(key, [])


def controls_table() -> list[tuple[str, str]]:
    """(keys, what it does) rows - built from the same keymap the game uses."""
    rows = []
    for action, keys_label, what in _LABELS:
        assert action in KEYMAP
        rows.append((keys_label, what))
    return rows


@dataclass
class InputState:
    """Actions held this tick plus actions newly pressed this tick."""

    held: set[Action] = field(default_factory=set)
    pressed: set[Action] = field(default_factory=set)

    def is_held(self, action: Action) -> bool:
        return action in self.held

    def was_pressed(self, action: Action) -> bool:
        return action in self.pressed

    @classmethod
    def from_keys(cls, key_state, pressed: set[Action] | None = None) -> "InputState":
        held = set()
        for action, keys in KEYMAP.items():
            for k in keys:
                if key_state[k]:
                    held.add(action)
                    break
        return cls(held=held, pressed=set(pressed or ()))
