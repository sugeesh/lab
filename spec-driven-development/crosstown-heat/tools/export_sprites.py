#!/usr/bin/env python3
"""Dump the code-generated sprites to PNG files for review.

Usage: uv run python tools/export_sprites.py [out_dir]   (default: build/sprites)
"""

import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame  # noqa: E402

from crosstownheat.render.sprites import export_all  # noqa: E402


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else "build/sprites"
    pygame.init()
    for path in export_all(out):
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
