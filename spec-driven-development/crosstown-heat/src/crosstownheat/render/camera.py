"""Camera that follows the player and zooms out with speed (FR-003)."""

from pygame.math import Vector2

from .. import config
from ..world.geometry import clamp


class Camera:
    def __init__(self, pos: Vector2 | None = None):
        self.pos = Vector2(pos) if pos else Vector2()
        self.zoom = config.ZOOM_MAX
        self.screen_size = config.WINDOW_SIZE

    @staticmethod
    def target_zoom(speed: float) -> float:
        k = clamp(abs(speed) / config.ZOOM_SPEED_REF, 0.0, 1.0)
        return config.ZOOM_MAX - (config.ZOOM_MAX - config.ZOOM_MIN) * k

    def update(self, target: Vector2, velocity: Vector2, speed: float, dt: float) -> None:
        look = Vector2(velocity) * 0.35
        if look.length() > 180:
            look.scale_to_length(180)
        goal = target + look
        self.pos += (goal - self.pos) * min(1.0, dt * 6.0)
        self.zoom += (self.target_zoom(speed) - self.zoom) * min(1.0, dt * 1.5)
        self.zoom = clamp(self.zoom, config.ZOOM_MIN, config.ZOOM_MAX)

    def snap(self, target: Vector2) -> None:
        self.pos = Vector2(target)

    def view_size(self) -> tuple[float, float]:
        w, h = self.screen_size
        return w / self.zoom, h / self.zoom

    def view_rect(self) -> tuple[float, float, float, float]:
        vw, vh = self.view_size()
        return self.pos.x - vw / 2, self.pos.y - vh / 2, vw, vh

    def world_to_view(self, p: Vector2) -> tuple[float, float]:
        """World -> coordinates on the unscaled world surface."""
        x0, y0, _, _ = self.view_rect()
        return p.x - x0, p.y - y0

    def world_to_screen(self, p: Vector2) -> tuple[float, float]:
        vx, vy = self.world_to_view(p)
        return vx * self.zoom, vy * self.zoom
