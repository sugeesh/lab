"""The application: window, fixed-timestep loop, rendering, audio and menus."""

import os

import pygame

from . import config
from .audio.sfx import create_audio
from .input import Action, InputState, actions_for_key
from .render.camera import Camera
from .render.hud import Hud
from .render.renderer import Renderer
from .session import GameSession, GameState
from .ui.menus import PauseMenu

SOUND_RANGE = 900.0
SIREN_RANGE = 1200.0


class Game:
    def __init__(self, size=config.WINDOW_SIZE, fullscreen: bool = False, mute: bool = False,
                 show_fps: bool = False, session: GameSession | None = None):
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        pygame.init()
        pygame.display.set_caption(config.TITLE)
        self.windowed_size = tuple(size)
        self.fullscreen = fullscreen
        self.screen = self._make_screen()
        self.audio = create_audio(mute)
        self.session = session or GameSession()
        self.renderer = Renderer(self.session.city)
        self.camera = Camera(self.session.focus())
        self.hud = Hud()
        self.menu = PauseMenu()
        self.show_fps = show_fps
        self.clock = pygame.time.Clock()

    # -- window ---------------------------------------------------------------------------
    def _make_screen(self) -> pygame.Surface:
        if self.fullscreen:
            return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        return pygame.display.set_mode(self.windowed_size)

    def toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        self.screen = self._make_screen()

    # -- events ----------------------------------------------------------------------------
    def handle_events(self) -> set[Action]:
        s = self.session
        pressed: set[Action] = set()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                s.quit()
            elif event.type == pygame.WINDOWFOCUSLOST:
                if s.state in (GameState.PLAYING, GameState.MESSAGE):
                    s.pause()
                    self.menu.open()
            elif event.type == pygame.KEYDOWN:
                actions = actions_for_key(event.key)
                if Action.FULLSCREEN in actions:
                    self.toggle_fullscreen()
                    continue
                if s.state is GameState.PAUSED:
                    result = self.menu.handle_key(event.key)
                    if result == "resume":
                        s.resume()
                    elif result == "quit":
                        s.quit()
                    continue
                if Action.PAUSE in actions:
                    s.pause()
                    self.menu.open()
                    continue
                pressed.update(actions)
        return pressed

    # -- audio --------------------------------------------------------------------------------
    def update_audio(self) -> None:
        s = self.session
        a = self.audio
        listener = s.focus()
        if s.state is GameState.PAUSED:
            a.set_engine(False)
            a.stop("siren")
            s.sound_events.clear()
            return
        for name, pos in s.sound_events:
            if pos is None or pos.distance_to(listener) <= SOUND_RANGE:
                a.play(name)
        s.sound_events.clear()
        p = s.player
        a.set_engine(p.in_vehicle and p.vehicle is not None, p.vehicle.speed if p.vehicle else 0.0)
        siren_near = any(v.siren_on and v.alive and v.pos.distance_to(listener) < SIREN_RANGE
                         for v in s.vehicles)
        if siren_near:
            a.loop("siren")
        else:
            a.stop("siren")

    # -- frame -------------------------------------------------------------------------------
    def render(self, dt: float) -> None:
        s = self.session
        if s.just_respawned:
            self.camera.snap(s.focus())
            s.just_respawned = False
        if s.state is not GameState.PAUSED:
            p = s.player
            speed = abs(p.vehicle.speed) if p.in_vehicle and p.vehicle else 0.0
            self.camera.update(s.focus(), s.focus_velocity(), speed, dt)
        self.renderer.draw(self.screen, s, self.camera, dt if s.state is not GameState.PAUSED else 0.0)
        self.hud.draw(self.screen, s, self.clock.get_fps() if self.show_fps else None)
        if s.state is GameState.PAUSED:
            self.menu.draw(self.screen)
        pygame.display.flip()

    def run(self, max_frames: int | None = None, pilot=None, realtime: bool = True) -> int:
        """Main loop. With `pilot`, input comes from the autopilot instead of the keyboard."""
        s = self.session
        acc = 0.0
        frames = 0
        try:
            while s.state is not GameState.QUIT:
                pressed = self.handle_events()
                if realtime:
                    frame_dt = min(self.clock.tick(config.TICK_HZ) / 1000.0, 0.25)
                else:
                    self.clock.tick()
                    frame_dt = config.DT
                acc += frame_dt
                steps = 0
                while acc >= config.DT - 1e-9 and steps < config.MAX_STEPS_PER_FRAME:
                    if pilot is not None:
                        inp = pilot.next_input()
                    else:
                        inp = InputState.from_keys(pygame.key.get_pressed(), pressed)
                    pressed = set()   # edge-triggered actions only count once
                    s.step(inp)
                    acc -= config.DT
                    steps += 1
                if steps == config.MAX_STEPS_PER_FRAME:
                    acc = 0.0
                self.update_audio()
                self.render(frame_dt)
                frames += 1
                if max_frames is not None and frames >= max_frames:
                    break
        finally:
            self.shutdown()
        return 0

    def screenshot(self, path: str, warmup_ticks: int, pilot=None) -> None:
        s = self.session
        try:
            for _ in range(warmup_ticks):
                s.step(pilot.next_input() if pilot else InputState())
                self.render(config.DT)
                s.sound_events.clear()
            pygame.image.save(self.screen, path)
        finally:
            self.shutdown()

    def shutdown(self) -> None:
        self.audio.shutdown()
        pygame.quit()
