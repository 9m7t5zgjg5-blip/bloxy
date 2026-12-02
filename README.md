# Blox Obby 🧱

A Roblox-style 3D obstacle course (obby) built entirely in Python with the
[Ursina](https://www.ursinaengine.org/) game engine. No Roblox Studio needed —
run it on your own computer.

## What's inside

- A blocky "noob" character with a third-person orbit camera
- WASD movement, jumping, gravity and collision
- An obby course: platforms, lava hazards, a moving platform
- Checkpoints that save your respawn point when you step on them
- Spinning coins to collect and a live timer
- A golden win platform at the top

## Setup

```bash
pip install -r requirements.txt
python main.py
```

Requires Python 3.9+ and a machine with a display (Windows, macOS, Linux).

## Controls

| Key   | Action      |
|-------|-------------|
| WASD  | Move        |
| Space | Jump        |
| Mouse | Look around |
| Esc   | Quit        |

## Tips

- Step on gray pads to turn them green — that's your new respawn point.
- Orange blocks are lava. Touch them and you restart at your last checkpoint.
- Ride the orange moving platform to cross the big gap.

## Troubleshooting

- **Black screen on Mac (with `version '130' is not supported` in the
  terminal):** fixed in this repo — `main.py` forces an OpenGL 3.3 context and
  upgrades Ursina's built-in GLSL shaders from 130/140 to 150, which is what
  macOS's core profile requires. Make sure you've pulled the latest code:
  `git pull`. Also run `pip3 install -U panda3d ursina` to update the engine.
- **`ModuleNotFoundError: No module named 'ursina'`** → run
  `pip3 install -r requirements.txt`.
- **Mouse feels stuck** → it's locked to the window for camera control on
  purpose; press `Esc` to quit and release it.

## Tweaking the game

Open `main.py` — everything is in one file on purpose:

- `GRAVITY`, `SPEED`, `JUMP_VELOCITY` at the top change how the character feels.
- `build_level()` defines the whole course. Add a row with
  `platform(x, top_height, z)` to extend it.
- `coin(x, y, z)` and `checkpoint(x, y, z)` drop collectibles and save points
  anywhere.
