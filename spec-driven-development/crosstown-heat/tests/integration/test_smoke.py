import os
import subprocess
import sys

import pygame


def run_cli(*args, timeout=240):
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    return subprocess.run([sys.executable, "-m", "crosstownheat", *args], env=env, capture_output=True,
                          text=True, timeout=timeout)


def test_smoke_frames_exit_zero():
    r = run_cli("--smoke-frames", "3600")
    assert r.returncode == 0, r.stderr
    assert "smoke ok" in r.stdout


def test_screenshots_are_real_pngs(tmp_path):
    for scene in ("street", "chase"):
        out = tmp_path / f"{scene}.png"
        r = run_cli("--screenshot", str(out), "--scene", scene)
        assert r.returncode == 0, r.stderr
        img = pygame.image.load(str(out))
        assert img.get_size() == (1280, 720)


def test_bad_arguments_exit_two():
    assert run_cli("--windowed", "huge").returncode == 2
