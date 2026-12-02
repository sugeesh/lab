import pygame

from crosstownheat.input import KEYMAP, Action, InputState, actions_for_key, controls_table


class FakeKeys(dict):
    def __getitem__(self, k):
        return self.get(k, False)


def test_contract_bindings():
    expected = {
        Action.UP: {pygame.K_UP, pygame.K_w},
        Action.DOWN: {pygame.K_DOWN, pygame.K_s},
        Action.LEFT: {pygame.K_LEFT, pygame.K_a},
        Action.RIGHT: {pygame.K_RIGHT, pygame.K_d},
        Action.HANDBRAKE: {pygame.K_SPACE},
        Action.FIRE: {pygame.K_LCTRL},
        Action.FULLSCREEN: {pygame.K_F11},
    }
    for action, keys in expected.items():
        assert set(KEYMAP[action]) == keys
    assert {pygame.K_RETURN, pygame.K_f} <= set(KEYMAP[Action.ENTER_EXIT])
    assert {pygame.K_ESCAPE, pygame.K_p} <= set(KEYMAP[Action.PAUSE])


def test_arrows_and_wasd_both_work():
    for key in (pygame.K_UP, pygame.K_w):
        state = InputState.from_keys(FakeKeys({key: True}))
        assert state.is_held(Action.UP)
    assert actions_for_key(pygame.K_LCTRL) == [Action.FIRE]


def test_controls_table_covers_every_action():
    rows = controls_table()
    assert len(rows) == len(KEYMAP)
    text = " ".join(k for k, _ in rows)
    for label in ("W", "Enter", "Space", "Left Ctrl", "Esc"):
        assert label in text
