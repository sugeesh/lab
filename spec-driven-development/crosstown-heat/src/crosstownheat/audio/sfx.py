"""Original sound effects synthesised in code (FR-037). No audio files are shipped.

If no audio device is available the game falls back to NullAudio and stays silent.
"""

import io
import math
import random
import sys
import wave
from array import array

RATE = 22050
ENGINE_LEVELS = 6


def _to_sound(samples: list[float]):
    import pygame

    data = array("h", (int(max(-1.0, min(1.0, s)) * 32000) for s in samples))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())
    buf.seek(0)
    return pygame.mixer.Sound(file=buf)


def _lowpass(samples: list[float], k: float) -> list[float]:
    out = []
    y = 0.0
    for s in samples:
        y += (s - y) * k
        out.append(y)
    return out


def synth_gunshot() -> list[float]:
    rng = random.Random(1)
    n = int(RATE * 0.16)
    noise = [rng.uniform(-1, 1) for _ in range(n)]
    noise = _lowpass(noise, 0.55)
    out = []
    for i, s in enumerate(noise):
        t = i / RATE
        thump = math.sin(math.tau * 90 * t) * math.exp(-t * 40)
        out.append((s * math.exp(-t * 32) * 0.9 + thump * 0.6) * 0.8)
    return out


def synth_siren() -> list[float]:
    """A 1.2 s two-tone wail that loops smoothly."""
    n = int(RATE * 1.2)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        freq = 640 + 260 * (0.5 - 0.5 * math.cos(math.tau * t))
        phase += math.tau * freq / RATE
        s = math.sin(phase) * 0.7 + math.sin(phase * 2) * 0.15 + math.sin(phase * 3) * 0.08
        out.append(s * 0.32)
    return out


def synth_engine(level: int) -> list[float]:
    """Short engine loop; higher level = higher pitch."""
    base = 42 + level * 16
    n = int(RATE * 0.5)
    rng = random.Random(level)
    out = []
    for i in range(n):
        t = i / RATE
        saw = 2 * ((base * t) % 1.0) - 1
        rumble = math.sin(math.tau * base * 0.5 * t)
        out.append((saw * 0.35 + rumble * 0.35 + rng.uniform(-1, 1) * 0.05) * 0.35)
    out = _lowpass(out, 0.25)
    return out


def synth_crash() -> list[float]:
    rng = random.Random(2)
    n = int(RATE * 0.35)
    noise = _lowpass([rng.uniform(-1, 1) for _ in range(n)], 0.35)
    out = []
    for i, s in enumerate(noise):
        t = i / RATE
        clank = math.sin(math.tau * 310 * t) * math.exp(-t * 25) * 0.3
        out.append((s * math.exp(-t * 12) + clank) * 0.9)
    return out


def synth_explosion() -> list[float]:
    rng = random.Random(3)
    n = int(RATE * 1.2)
    noise = _lowpass([rng.uniform(-1, 1) for _ in range(n)], 0.12)
    out = []
    for i, s in enumerate(noise):
        t = i / RATE
        rumble = math.sin(math.tau * (48 - 20 * t) * t) * math.exp(-t * 3.0)
        out.append((s * 2.2 * math.exp(-t * 3.5) + rumble * 0.7) * 0.85)
    return out


class NullAudio:
    """Same API as Audio, does nothing (no audio device, --mute, or tests)."""

    enabled = False

    def play(self, name: str) -> None:
        pass

    def loop(self, name: str) -> None:
        pass

    def stop(self, name: str) -> None:
        pass

    def set_engine(self, running: bool, speed: float = 0.0) -> None:
        pass

    def shutdown(self) -> None:
        pass


class Audio:
    enabled = True

    def __init__(self):
        import pygame

        self.pygame = pygame
        self.sounds = {
            "gunshot": _to_sound(synth_gunshot()),
            "siren": _to_sound(synth_siren()),
            "crash": _to_sound(synth_crash()),
            "explosion": _to_sound(synth_explosion()),
        }
        self.engines = [_to_sound(synth_engine(i)) for i in range(ENGINE_LEVELS)]
        pygame.mixer.set_num_channels(16)
        pygame.mixer.set_reserved(2)
        self.engine_channel = pygame.mixer.Channel(0)
        self.loop_channel = pygame.mixer.Channel(1)
        self.engine_level = -1
        self.sounds["siren"].set_volume(0.55)
        self.sounds["gunshot"].set_volume(0.7)

    def play(self, name: str) -> None:
        snd = self.sounds.get(name)
        if snd is not None:
            snd.play()

    def loop(self, name: str) -> None:
        snd = self.sounds.get(name)
        if snd is None:
            return
        if self.loop_channel.get_sound() is not snd or not self.loop_channel.get_busy():
            self.loop_channel.play(snd, loops=-1, fade_ms=150)

    def stop(self, name: str) -> None:
        snd = self.sounds.get(name)
        if snd is not None and self.loop_channel.get_sound() is snd:
            self.loop_channel.fadeout(300)

    def set_engine(self, running: bool, speed: float = 0.0) -> None:
        if not running:
            if self.engine_level != -1:
                self.engine_channel.fadeout(200)
                self.engine_level = -1
            return
        level = min(ENGINE_LEVELS - 1, int(abs(speed) / 420 * ENGINE_LEVELS))
        if level != self.engine_level:
            self.engine_channel.play(self.engines[level], loops=-1)
            self.engine_channel.set_volume(0.35)
            self.engine_level = level

    def shutdown(self) -> None:
        try:
            self.pygame.mixer.stop()
            self.pygame.mixer.quit()
        except Exception:
            pass


def create_audio(mute: bool = False):
    if mute:
        return NullAudio()
    try:
        import pygame

        pygame.mixer.pre_init(RATE, -16, 1, 512)
        pygame.mixer.init()
        return Audio()
    except Exception as e:  # no device, broken driver, ...
        print(f"crosstownheat: no audio available ({e}); playing silently", file=sys.stderr)
        return NullAudio()
