# gridworld

A tiny deterministic grid-world simulator for reinforcement-learning lessons.

The package defines a grid, state/action value objects, and a pure transition
helper. It does not own an episode loop or choose actions for the agent; lesson
code keeps that state and calls `simulate(...)` when it wants to evaluate a
move.

## Install

```bash
uv sync
```

## Core API

```python
from gridworld import DEFAULT_ACTIONS, Grid, State, simulate

grid = Grid("""
....#.X
.......
.X...#.
.....#G
""")

state = State(0, 0)
move = simulate(grid, state, DEFAULT_ACTIONS[3])  # right

print(move.new_state, move.reward, move.done)
print(grid.render(overlays={(move.new_state.row, move.new_state.col): "A"}))
```

`State(row, col)` uses a top-left origin. Moving down increases `row`; moving
right increases `col`.

## Actions

The default actions are:

| Index | Name  | Delta     |
| ----- | ----- | --------- |
| `0`   | up    | `(-1, 0)` |
| `1`   | down  | `(1, 0)`  |
| `2`   | left  | `(0, -1)` |
| `3`   | right | `(0, 1)`  |

Actions are plain inputs to `simulate`; callers decide which action to use.

## Grid Objects

A grid is a rectangular text map. Each character is one cell:

```text
....#.X
.......
.X...#.
.....#G
```

The default object mapping is:

| Symbol | Object | Behavior |
| ------ | ------ | -------- |
| `.` | empty | Passable cell with reward `-1`. |
| `X` | trap | Passable terminal cell with reward `-10`. |
| `G` | goal | Passable terminal cell with reward `10`. |
| `#` | wall | Blocks movement and gives reward `-1`. |

By default, moving outside the grid uses the last configured object. With the
default objects, that means outside movement behaves like hitting a wall.

## Customization

Add cell types by passing an iterable of `GridObject` instances:

```python
from gridworld import DEFAULT_OBJECTS, Grid, GridObject

objects = [
    *DEFAULT_OBJECTS,
    GridObject("~", "mud", reward=-3),
]

grid = Grid(".~G", objects)
```

Use `effect` for behavior beyond reward, blocking, or terminal state:

```python
from gridworld import DEFAULT_OBJECTS, Grid, GridObject, Move, State

def teleport(_grid: Grid, move: Move) -> None:
    move.new_state = State(1, 0)
    move.reward += 2

objects = [
    *DEFAULT_OBJECTS,
    GridObject("T", "teleporter", reward=-1, effect=teleport),
]

grid = Grid(".T\n.G", objects)
```

## Tests

```bash
uv run pytest
```
