import pygame
from pygame.math import Vector2

from crosstownheat.input import Action, InputState, controls_table
from crosstownheat.session import GameState
from crosstownheat.ui.menus import PauseMenu


def test_pause_freezes_simulation(session):
    s = session
    for _ in range(10):
        s.step(InputState())
    s.pause()
    assert s.state is GameState.PAUSED
    snapshot = [Vector2(v.pos) for v in s.vehicles]
    t = s.time
    for _ in range(60):
        s.step(InputState(held={Action.UP, Action.FIRE}))
    assert s.time == t
    assert [Vector2(v.pos) for v in s.vehicles] == snapshot
    s.resume()
    assert s.state is GameState.PLAYING


def test_menu_navigation_and_controls_screen():
    pygame.init()
    m = PauseMenu()
    m.open()
    assert m.handle_key(pygame.K_RETURN) == "resume"
    m.open()
    m.handle_key(pygame.K_DOWN)
    assert m.handle_key(pygame.K_RETURN) is None and m.screen == "controls"
    assert m.rows() == controls_table()
    m.handle_key(pygame.K_ESCAPE)
    assert m.screen == "main"
    m.handle_key(pygame.K_DOWN)
    assert m.handle_key(pygame.K_RETURN) == "quit"


def test_focus_loss_pauses_and_quit_stops(session):
    pygame.init()
    from crosstownheat.game import Game

    game = Game(mute=True, session=session)
    pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSLOST))
    game.handle_events()
    assert session.state is GameState.PAUSED
    session.quit()
    t = session.time
    session.step(InputState())
    assert session.time == t
    game.shutdown()
