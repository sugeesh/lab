"""Command line entry point (specs/001-open-city-driving/contracts/cli.md)."""

import argparse
import os
import sys
import traceback


def _size(text: str) -> tuple[int, int]:
    try:
        w, h = text.lower().split("x")
        w, h = int(w), int(h)
        if w < 320 or h < 240:
            raise ValueError
        return w, h
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected WIDTHxHEIGHT like 1280x720, got {text!r}") from None


def parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="crosstownheat", description="Crosstown Heat - a top-down open-city game.")
    p.add_argument("--fullscreen", action="store_true", help="start in fullscreen (F11 toggles)")
    p.add_argument("--windowed", type=_size, default=(1280, 720), metavar="WxH", help="window size")
    p.add_argument("--mute", action="store_true", help="no sound")
    p.add_argument("--fps", action="store_true", help="show an FPS counter")
    p.add_argument("--smoke-frames", type=int, metavar="N",
                   help="run N frames with the autopilot, then exit (testing)")
    p.add_argument("--screenshot", metavar="PATH", help="render a scripted scene to a PNG and exit")
    p.add_argument("--scene", default="street", choices=("street", "chase"), help="scene for --screenshot")
    return p.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    if args.screenshot:
        # no need to flash a window on screen just to take a picture
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    try:
        from .game import Game
        from .scenes import SCENE_TICKS, DemoPilot, build_scene

        if args.screenshot:
            session = build_scene(args.scene)
            game = Game(size=args.windowed, mute=True, session=session)
            pilot = DemoPilot(session, shoot_every=0, hop_out_every=0)
            game.screenshot(args.screenshot, SCENE_TICKS[args.scene], pilot)
            print(f"saved {args.screenshot}")
            return 0
        if args.smoke_frames is not None:
            if args.smoke_frames <= 0:
                print("crosstownheat: --smoke-frames must be positive", file=sys.stderr)
                return 2
            from .session import GameSession

            session = GameSession(seed=11)
            game = Game(size=args.windowed, mute=args.mute, show_fps=args.fps, session=session)
            game.run(max_frames=args.smoke_frames, pilot=DemoPilot(session, shoot_every=3.0),
                     realtime=False)
            s = session
            print(f"smoke ok: {args.smoke_frames} frames, sim {s.time:.1f}s, vehicles {len(s.vehicles)}, "
                  f"peds {len(s.peds)}, max crimes {len(s.crime_log)}, stars {s.wanted.stars}")
            return 0
        game = Game(size=args.windowed, fullscreen=args.fullscreen, mute=args.mute, show_fps=args.fps)
        return game.run()
    except KeyboardInterrupt:
        return 0
    except Exception:
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
