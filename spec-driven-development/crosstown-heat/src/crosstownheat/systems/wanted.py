"""Wanted level: crimes add heat, heat maps to 0-4 stars, stars decay when unseen."""

from .. import config


class WantedLevel:
    def __init__(self):
        self.stars = 0
        self.heat = 0.0
        self.unseen_timer = 0.0

    @staticmethod
    def stars_for(heat: float) -> int:
        return sum(1 for t in config.STAR_THRESHOLDS if heat >= t)

    def report_crime(self, kind: str) -> None:
        self.heat += config.CRIME_HEAT[kind]
        self.stars = min(config.MAX_STARS, max(self.stars, self.stars_for(self.heat), 1))
        self.unseen_timer = 0.0

    def update(self, dt: float, seen: bool) -> None:
        if self.stars == 0:
            self.unseen_timer = 0.0
            return
        if seen:
            self.unseen_timer = 0.0
            return
        self.unseen_timer += dt
        if self.unseen_timer >= config.UNSEEN_DECAY_TIME:
            self.stars -= 1
            self.heat = config.STAR_THRESHOLDS[self.stars - 1] if self.stars > 0 else 0.0
            self.unseen_timer = 0.0

    def quota(self) -> int:
        return config.POLICE_QUOTA[self.stars]

    def clear(self) -> None:
        self.stars = 0
        self.heat = 0.0
        self.unseen_timer = 0.0
