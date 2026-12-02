# Contract: Setup and Launch Commands

## `./setup.sh`

- Installs `uv` to `~/.local/bin` if it's missing (user space, no sudo).
- Runs `uv sync`, which fetches Python 3.12 and the locked dependencies into `.venv/`.
- Exit 0 on success; on failure, prints a one-line reason and a hint pointing to README
  troubleshooting, then exits non-zero.
- Safe to run more than once.

## `./play.sh [options]`  (same as `uv run crosstownheat [options]`)

| Option | Default | Behaviour |
|---|---|---|
| *(none)* | — | Opens a 1280×720 window and starts a new game |
| `--fullscreen` | off | Starts in fullscreen (F11 toggles at runtime) |
| `--windowed WxH` | `1280x720` | Window size |
| `--mute` | off | Disables audio |
| `--smoke-frames N` | — | Runs N frames with a scripted demo input, then exits 0; non-zero exit on any exception |
| `--screenshot PATH` | — | Renders a scripted scene and saves a PNG to PATH, then exits |
| `--scene NAME` | `street` | Scene for `--screenshot`: `street` (busy traffic) or `chase` (3★ pursuit) |
| `--fps` | off | Shows an FPS counter |

**Exit codes**: 0 = normal quit, 1 = unexpected error (traceback printed to stderr),
2 = bad arguments.

**Environment**: runs headless when `SDL_VIDEODRIVER=dummy` and `SDL_AUDIODRIVER=dummy` are
set (used by tests, `--smoke-frames` and `--screenshot` on machines without a display).
If no audio device is found, the game prints one warning line and continues silently.
