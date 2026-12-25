# Animated Aquarium v2.0 (PyOpenGL + GLUT)

An interactive 2D animated aquarium built with **Python**, **PyOpenGL**, and **GLUT**. Features an evolving underwater ecosystem with a day/night cycle, predator shark AI, bioluminescent jellyfish, interactive treasure chest & crab, schooling fish, weather effects, and water currents.

## Features

- **Day / Dawn / Dusk / Night Cycle** — Smooth sky and water depth gradients, sun/moon transitions, twinkling stars, underwater light shafts, and caustics.
- **Bioluminescent Jellyfish & Creatures** — Translucent pulsing jellyfish with animated tentacles that glow vividly at night (draggable with mouse).
- **Predator Shark & Panic AI (`K`)** — Hunts small fish while big fish detect danger and flee with warning ripples.
- **Interactive Treasure Chest & Golden Pearls** — Click the chest to open/close it; open chests release bubble streams and high-value Golden Pearls (`+50` pts).
- **Walking Crab** — Scuttles along the sand; click it to make it hop for bonus points (`+5` pts).
- **Big Fish Growth & Energy** — Animated tail wagging, fluttering pectoral fins, eating mouth animation, growth up to `1.45x`, and a subtle hunger bar when energy drops below `40%`.
- **Boids-lite Schooling** — Small fish swim in loose schools and evade big fish and the shark.
- **Animated Water Surface, Current (`W`) & Rain (`M`)** — Sine-wave water surface, swaying seaweed/grass, toggleable water current (`Calm`, `Right ->`, `<- Left`), and rain with surface splashes.
- **Visual Feedback & HUD (`H`)** — Click ripple rings, particle bursts, floating score popups (`+10`, `+30`, `+50`), session High Score, pause mode, resize support, and clean on-screen controls.

## Requirements

- Python 3.8+
- `PyOpenGL[glut]` (includes bundled FreeGLUT on Windows)

## Installation & Run

```bash
pip install -r requirements.txt
python animated_aquarium.py
```

### Windows Note

If you get a `NullFunctionError: Attempt to call an undefined function glutInit`, run:

```powershell
python -m pip install --upgrade "PyOpenGL[glut]"
```

## Controls

### Mouse

| Action | Effect |
| --- | --- |
| **Left Click + Drag** | Drag any big fish, small fish, or jellyfish |
| **Left Click (Water)** | Drop 1 food pellet |
| **Left Click (Treasure Chest)** | Open / close chest |
| **Left Click (Crab)** | Make crab jump (`+5` bonus) |
| **Right Click** | Drop a 5-pellet food shower |
| **Mouse Wheel** | Increase / decrease speed |

### Keyboard

| Key | Action |
| --- | --- |
| `A` / `X` | Add / remove big fish |
| `S` / `C` | Add / remove small fish |
| `J` | Add bioluminescent jellyfish (max 8) |
| `K` | Toggle predator shark |
| `F` | Spawn food |
| `W` | Cycle water current (`Calm` / `Right ->` / `<- Left`) |
| `M` | Toggle rain weather |
| `B` | Toggle wall mode (`Bounce` / `Wrap`) |
| `I` / `D` | Increase / decrease speed |
| `T` / `R` | Skip time period / reset to Day |
| `P` / `Space` | Pause / resume |
| `H` | Toggle HUD |
| `Z` | Reset aquarium (keeps session high score) |
| `ESC` | Exit |

## Scoring

- **Food pellet eaten:** `+10`
- **Small fish eaten:** `+30`
- **Golden pearl eaten:** `+50`
- **Crab tap bonus:** `+5`

## Project Structure

```text
animated-aquarium/
├── animated_aquarium.py
├── requirements.txt
├── README.md
└── .gitignore
```
