![tests](https://github.com/Eternxlkz-12/Physicsz/actions/workflows/tests.yml/badge.svg)

# Physicsz

A small projectile-physics sandbox. Throw a ball, pick a planet, turn on some wind, and watch what actually happens to it.

It started as a bare-bones RK4 integrator with a bouncing ball. It's grown into something that models the things that make a real throw different from the textbook parabola: air resistance, wind, thinning air, bounce and friction. It's still small enough to read in one sitting (under 900 lines, one dependency).

```
physicsz --planet mars --object golf --vel 30,25,0 --wind -4,0,0
```

## What it models

| Effect | How |
|---|---|
| **Gravity** | Per-planet surface gravity that weakens with altitude (inverse square) |
| **Air drag** | Quadratic drag, `F = ½ ρ Cd A v²`, worked out against the *wind*, not the ground |
| **Thin air at height** | Exponential atmosphere, `ρ = ρ₀ · e^(−h/H)` |
| **Wind** | Constant wind vector in any direction, so tailwinds, headwinds and crosswinds all work |
| **Bouncing** | Coefficient of restitution, per object |
| **Impact friction** | Coulomb friction on landing: it slows the ball but can't reverse it |
| **Rolling resistance** | Slows the ball to a stop once it's rolling |
| **Coming to rest** | A rest threshold so the ball settles instead of micro-bouncing forever |
| **Energy tracking** | Kinetic + potential, shown as a percentage of what you launched with |

Six planets (Earth, Moon, Mars, Venus, Titan, Jupiter) and six objects (soccer ball, baseball, golf ball, ping-pong ball, basketball, cannonball) are built in, and everything can be overridden from the command line.

## What it doesn't model

Worth being upfront about, since this is a sandbox and not a flight simulator:

- No spin, so no Magnus effect (a curveball won't curve) and no rolling-vs-sliding distinction.
- The object is a point mass for collisions; it has a radius only for working out drag.
- Wind is uniform: it doesn't change with height, and there are no gusts.
- The ground is flat and infinite.
- Planet numbers are rounded textbook values, and drag coefficients are ballpark figures. Real drag coefficients change with speed.

## Install

You need Python 3.10 or newer.

```bash
git clone https://github.com/Eternxlkz-12/Physicsz.git
cd Physicsz
pip install -e .
```

That pulls in `pygame`, the only dependency. If you'd rather not install the package, `pip install pygame` and run `python -m physicsz` from the repo folder.

## Use it

```bash
physicsz                       # default throw: soccer ball, Earth, 45 degrees
physicsz --planet moon         # same throw, much less gravity
physicsz --no-drag             # compare with the textbook parabola
physicsz --object cannonball --vel 60,40,0
physicsz --wind -8,0,0         # headwind
physicsz --headless            # no window, just print a summary
physicsz -i                    # prompts for the launch numbers
physicsz --help                # everything else
```

Axes: **x** is forward, **y** is up, **z** is sideways (it shows up in the readout and reacts to crosswinds, but the window is a side view).

### Controls

| Key | Action |
|---|---|
| `Space` | Pause / resume |
| `R` | Restart the throw |
| `↑` / `↓` | Speed up / slow down time (0.1x to 8x) |
| `Esc` or `Q` | Quit |

### Headless output

```
$ physicsz --headless --planet mars --object golf --vel 30,25,0

golf ball on Mars
  peak height           ...
  first landing         ... away, after ... s
  bounces               ...
  ...
```

Handy for quick what-ifs, or for scripting a sweep of launch angles.

### As a library

The simulation doesn't depend on pygame, so you can use it on its own:

```python
from physicsz import BODIES, PLANETS, Environment, Simulation

env = Environment(PLANETS["mars"], wind=(-4, 0, 0))
sim = Simulation([0, 0, 0, 30, 25, 0], BODIES["golf"], env)
sim.run_until_rest()

print(sim.stats.landing_distance, sim.stats.max_height)
```

## How it works

State is `[x, y, z, vx, vy, vz]`. Each step, the integrator asks `physics.make_derivative` for the acceleration at that state (gravity plus drag) and advances with RK4 (Euler is there too, via `--method euler`, mostly to show how badly it drifts by comparison). Physics runs at a fixed 240 Hz, independent of the frame rate, so a slow computer gets a slower animation but the same trajectory.

Ground contact is handled separately in `collision.py`. One detail worth knowing about: when a step overshoots the ground, the ball has picked up a little extra speed from falling "inside" the floor. If you hand that speed to the bounce, a very bouncy ball ends up in a tiny loop that never settles. The collision code backs that overshoot out before applying restitution.

```
physicsz/
├── vec.py          small list-based vector helpers
├── integrators.py  Euler and RK4
├── environment.py  planets, atmosphere, wind
├── body.py         the thrown object + presets
├── physics.py      equations of motion
├── collision.py    bounce, friction, rest
├── simulation.py   ties it together, tracks stats (no pygame)
├── viewer.py       pygame side view
└── cli.py          command-line interface
```

## Tests

```bash
pip install pytest
pytest
```

The tests check the simulation against known answers: the vacuum range and peak height formulas, energy conservation in flight, terminal velocity, bounce height from the restitution coefficient, and rolling distance from `v² / 2μg`.

## Background

I'm self-taught, and I've spent a few months building this. It began as a simple
RK4 integrator and a ball bouncing on screen, and I kept adding to it: drag,
wind, friction, other planets, and tests to check the results against the real
formulas. Writing the numerical methods by hand, instead of reaching for a
library, was a big part of how I learned how simulations work.

It's still a work in progress. If you spot a bug, a physics mistake, or have an
idea for what to add, I'd love to hear about it. Issues and pull requests are
welcome.

## Ideas for later

- Spin and the Magnus effect
- Wind that changes with height, or gusts
- Slopes and walls
- Plotting trajectories for several launch angles at once

## License

MIT, see [LICENSE](LICENSE).
