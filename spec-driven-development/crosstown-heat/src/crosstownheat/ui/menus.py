"""Pause menu and Controls screen (FR-032)."""

import pygame

from ..input import controls_table

ITEMS = ("Resume", "Controls", "Quit")


class PauseMenu:
    def __init__(self):
        pygame.font.init()
        self.title_font = pygame.font.Font(None, 72)
        self.font = pygame.font.Font(None, 44)
        self.small = pygame.font.Font(None, 30)
        self.index = 0
        self.screen = "main"   # or "controls"

    def open(self) -> None:
        self.index = 0
        self.screen = "main"

    def rows(self) -> list[tuple[str, str]]:
        return controls_table()

    def handle_key(self, key: int) -> str | None:
        """Returns 'resume', 'quit' or None."""
        if self.screen == "controls":
            if key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_BACKSPACE, pygame.K_p):
                self.screen = "main"
            return None
        if key in (pygame.K_UP, pygame.K_w):
            self.index = (self.index - 1) % len(ITEMS)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.index = (self.index + 1) % len(ITEMS)
        elif key in (pygame.K_ESCAPE, pygame.K_p):
            return "resume"
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_f, pygame.K_SPACE):
            choice = ITEMS[self.index]
            if choice == "Resume":
                return "resume"
            if choice == "Controls":
                self.screen = "controls"
                return None
            return "quit"
        return None

    def draw(self, screen: pygame.Surface) -> None:
        sw, sh = screen.get_size()
        shade = pygame.Surface((sw, sh), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 170))
        screen.blit(shade, (0, 0))
        if self.screen == "controls":
            self._draw_controls(screen)
            return
        title = self.title_font.render("PAUSED", True, (255, 214, 40))
        screen.blit(title, title.get_rect(center=(sw // 2, sh // 2 - 120)))
        for i, item in enumerate(ITEMS):
            selected = i == self.index
            label = f"> {item} <" if selected else item
            col = (255, 255, 255) if selected else (160, 160, 160)
            img = self.font.render(label, True, col)
            screen.blit(img, img.get_rect(center=(sw // 2, sh // 2 - 20 + i * 56)))

    def _draw_controls(self, screen: pygame.Surface) -> None:
        sw, sh = screen.get_size()
        title = self.title_font.render("CONTROLS", True, (255, 214, 40))
        screen.blit(title, title.get_rect(center=(sw // 2, 80)))
        rows = self.rows()
        y = 150
        for keys, what in rows:
            k = self.small.render(keys, True, (255, 255, 255))
            w = self.small.render(what, True, (200, 200, 200))
            screen.blit(k, k.get_rect(topright=(sw // 2 - 20, y)))
            screen.blit(w, (sw // 2 + 20, y))
            y += 40
        hint = self.small.render("Press Esc or Enter to go back", True, (150, 150, 150))
        screen.blit(hint, hint.get_rect(center=(sw // 2, y + 30)))
