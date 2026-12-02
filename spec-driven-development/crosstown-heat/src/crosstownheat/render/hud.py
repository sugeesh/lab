"""On-screen display: health, wanted stars, speed, hints and Busted/Wasted banners."""

import math

import pygame

from .. import config

YELLOW = (255, 214, 40)
WHITE = (240, 240, 240)
SHADOW = (0, 0, 0)
RED = (220, 40, 40)


def star_points(cx: float, cy: float, r_out: float, r_in: float) -> list[tuple[float, float]]:
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


class Hud:
    def __init__(self):
        pygame.font.init()
        self.small = pygame.font.Font(None, 24)
        self.medium = pygame.font.Font(None, 36)
        self.big = pygame.font.Font(None, 120)

    def text(self, screen, font, msg, pos, color=WHITE, center=False, right=False):
        img = font.render(msg, True, color)
        shadow = font.render(msg, True, SHADOW)
        r = img.get_rect()
        if center:
            r.center = pos
        elif right:
            r.topright = pos
        else:
            r.topleft = pos
        screen.blit(shadow, r.move(2, 2))
        screen.blit(img, r)
        return r

    def draw(self, screen: pygame.Surface, session, fps: float | None = None) -> None:
        sw, sh = screen.get_size()
        p = session.player

        # health (top-left)
        x, y = 20, 18
        pygame.draw.circle(screen, RED, (x + 6, y + 8), 6)
        pygame.draw.circle(screen, RED, (x + 16, y + 8), 6)
        pygame.draw.polygon(screen, RED, [(x, y + 10), (x + 22, y + 10), (x + 11, y + 22)])
        bx = x + 34
        pygame.draw.rect(screen, SHADOW, (bx - 2, y + 2, 204, 18))
        pygame.draw.rect(screen, (70, 20, 20), (bx, y + 4, 200, 14))
        frac = max(0.0, p.health / config.PLAYER_HEALTH)
        pygame.draw.rect(screen, (230, 50, 50), (bx, y + 4, int(200 * frac), 14))
        pygame.draw.rect(screen, (255, 150, 150), (bx, y + 4, int(200 * frac), 3))

        # wanted level (top-right), only while wanted (FR-021)
        stars = session.wanted.stars
        if stars > 0:
            flash = session.wanted.unseen_timer > 0 and int(session.time * 3) % 2 == 0
            for i in range(config.MAX_STARS):
                cx = sw - 36 - (config.MAX_STARS - 1 - i) * 42
                pts = star_points(cx, 34, 17, 7)
                pygame.draw.polygon(screen, SHADOW, [(a + 2, b + 2) for a, b in pts])
                if i < stars:
                    pygame.draw.polygon(screen, (255, 240, 160) if flash else YELLOW, pts)
                else:
                    pygame.draw.polygon(screen, (90, 90, 90), pts, 2)

        # speed while driving (FR-030)
        if p.in_vehicle and p.vehicle is not None:
            v = p.vehicle
            mph = int(abs(v.speed) * config.SPEED_DISPLAY_FACTOR)
            self.text(screen, self.medium, f"{mph} mph", (sw - 24, sh - 60), right=True)
            self.text(screen, self.small, v.type.name.upper(), (sw - 24, sh - 30), color=(200, 200, 200),
                      right=True)

        if fps is not None:
            self.text(screen, self.small, f"{fps:.0f} FPS", (sw // 2, 16), center=True)

        if session.hint_timer > 0 and session.message is None:
            msg = "Arrows/WASD move   F or Enter: get in/out   Left Ctrl: shoot   Esc: menu"
            self.text(screen, self.small, msg, (sw // 2, sh - 34), center=True)

        if session.message:
            color = (220, 40, 40) if session.message == "WASTED" else (80, 140, 255)
            self.text(screen, self.big, session.message, (sw // 2, sh // 2), color=color, center=True)
