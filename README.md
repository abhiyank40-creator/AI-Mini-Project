# Smart Rockets Evolution Sandbox

A pygame simulation of the classic "smart rockets" genetic algorithm: a
population of rockets attempts to fly from a launch pad to a target, and
improves generation over generation through selection, crossover, and
mutation rather than any hand-coded flight logic.

This is a genetic algorithm (GA), not machine learning in the neural-network
sense — there's no training loop or gradient descent, just evolution acting
on a population of random flight paths.

## Demo

![Gameplay demo](docs/demo.gif)

## How it works

Each rocket carries a "DNA": a sequence of 500 force vectors, one per frame
of its lifespan. On every frame, the rocket simply applies the next vector
in its sequence as thrust — that's the entirety of its "decision making."
There's no sensing or steering logic; a rocket with a good DNA sequence
happens to steer itself toward the target, and one with a bad sequence flies
into a wall, the obstacle, or off the edge of the screen.

At the end of each generation, every rocket is scored by a fitness function:
closer to the target scores higher, reaching the target gives a large bonus,
and crashing applies a penalty. The next generation is bred from the current
one in three steps:

1. **Selection** — fitter rockets are entered into the mating pool more
   times than weaker ones, making them more likely to be picked as parents.
2. **Crossover** — two parent DNA sequences are spliced together at a random
   point to produce a child sequence.
3. **Mutation** — each gene in a child's DNA has a small (1%) chance of
   being replaced with a random force vector, keeping new behavior available
   even when it wasn't present in either parent.

Repeated over enough generations, the population converges on flight paths
that reliably reach the target while avoiding the obstacle.

## Project structure

The simulation is implemented in a single file, [rocket.py](rocket.py), organized into:

| Component | Responsibility |
|---|---|
| `DNA` | Holds a rocket's gene sequence; implements `crossover()` and `mutate()`. |
| `Rocket` | Per-rocket physics and state (position, velocity, crashed/completed flags, trail). `update()` advances one frame, `calc_fitness()` scores the rocket, `draw()` renders it. |
| `Population` | Owns the current generation's rockets. `evaluate()` scores them and builds the mating pool; `selection()` breeds the next generation from it. |
| `draw_grid`, `draw_launch_pad` | Rendering helpers for the background grid and launch pad. |
| `main()` | The pygame loop — ticks the clock, updates and draws every rocket, detects the end of a generation, and triggers evaluation/breeding. |

Simulation parameters (`WIDTH`, `HEIGHT`, `POP_SIZE`, `LIFESPAN`,
`MUTATION_RATE`, etc.) are defined as constants at the top of the file, so
the behavior of the sim can be tuned without touching any of the logic.

## Getting started

**Requirements:** Python 3 and `pygame`.

```bash
pip install pygame
python rocket.py
```

A window opens and generations begin running immediately — no input is
required. Close the window to exit.

## Reading the simulation

| Element | Meaning |
|---|---|
| Blue dot | Rocket still active in the current generation. |
| Green dot | Rocket that reached the target. |
| Red dot | Rocket that crashed (obstacle or out of bounds). |
| Fading white trail | Each rocket's flight path over the last ~2 seconds. |
| Green circle | The target. |
| Red bar | The obstacle. |
| Background grid | Coordinate reference, purely visual. |
| Top-left HUD | Current generation, frames elapsed in the generation, and target-reach counts (this generation / all-time). |

## Ideas for extending this

- Adjust `MUTATION_RATE` and observe its effect on convergence speed.
- Add more entries to `OBSTACLES` for a harder course.
- Move `TARGET`, or make it move during a generation.
- Persist the best-performing DNA of a generation to disk so a strong run
  isn't lost when the program exits.
