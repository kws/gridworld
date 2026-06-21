from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class State:
    """The agent position in the grid.

    Coordinates use row/column order with a top-left origin. The object is
    immutable and hashable so lesson code can safely store visited states.
    """

    row: int
    col: int

@dataclass(frozen=True, slots=True)
class Action:
    name: str
    row_delta: int
    col_delta: int

    def apply(self, state: State) -> State:
        return State(row=state.row + self.row_delta, col=state.col + self.col_delta)

@dataclass(slots=True)
class Move:
    """A transition that grid objects can inspect and modify."""

    old_state: State
    proposed_state: State
    new_state: State = field(init=False)
    reward: float = 0.0
    done: bool = False
    info: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.new_state = self.proposed_state


GridEffect = Callable[["Grid", Move], None]


@dataclass(frozen=True, slots=True)
class GridObject:
    """Behavior attached to one grid symbol.

    Most cells only need the built-in flags: block the move, add a reward, or
    mark the episode done. For unusual cells, pass an effect function that
    mutates the `Move`.
    """

    symbol: str
    name: str
    blocks: bool = False
    reward: float = 0.0
    done: bool = False
    effect: GridEffect | None = None

    def apply(self, grid: "Grid", move: Move) -> None:
        if self.blocks:
            move.new_state = move.old_state

        move.reward += self.reward

        if self.done:
            move.done = True

        if self.effect is not None:
            self.effect(grid, move)


DEFAULT_OBJECTS = [
    GridObject(".", "empty", reward=-1),
    GridObject("X", "trap", reward=-10, done=True),
    GridObject("G", "goal", reward=10, done=True),
    GridObject("#", "wall", blocks=True, reward=-1),
]


def validate_grid_objects(objects: Iterable[GridObject]) -> tuple[GridObject, ...]:
    """Validate grid object symbols and return the objects as a tuple."""

    grid_objects = tuple(objects)
    seen_symbols: set[str] = set()
    for grid_object in grid_objects:
        if grid_object.symbol in seen_symbols:
            raise ValueError(f"duplicate grid object symbol: {grid_object.symbol!r}")
        seen_symbols.add(grid_object.symbol)
    return grid_objects


DEFAULT_ACTIONS = [
    Action("up", -1, 0),
    Action("down", 1, 0),
    Action("left", 0, -1),
    Action("right", 0, 1),
]

DEFAULT_GRID = """
....#.X
.......
.X...#.
.....#G
"""

class Grid:
    def __init__(
        self,
        text: str,
        objects: Iterable[GridObject] | None = None,
        outside_object: GridObject | None = None,
    ) -> None:
        """Parse a rectangular text grid into immutable rows of symbols."""

        grid_objects = DEFAULT_OBJECTS if objects is None else objects
        grid_objects = validate_grid_objects(grid_objects)
        grid_lookup = {obj.symbol: obj for obj in grid_objects}

        self.outside_object = outside_object or grid_objects[-1]  # Default to the last object if not provided

        rows = [line.strip() for line in text.strip().splitlines()]
        rows = [row for row in rows if row]

        if not rows:
            raise ValueError("grid must contain at least one non-empty row")

        width = len(rows[0])
        if width == 0:
            raise ValueError("grid rows must not be empty")

        parsed_rows: list[tuple[GridObject, ...]] = []
        for row_number, row in enumerate(rows, start=1):
            if len(row) != width:
                raise ValueError("all grid rows must have the same length")

            symbols: list[GridObject] = []
            for col_number, symbol in enumerate(row, start=1):
                if symbol not in grid_lookup:
                    raise ValueError(
                        f"unknown grid symbol {symbol!r} at row {row_number}, "
                        f"column {col_number}"
                    )
                symbols.append(grid_lookup[symbol])
            parsed_rows.append(tuple(symbols))

        self.rows = tuple(parsed_rows)
        self.n_rows = len(self.rows)
        self.n_cols = width
        self.objects = grid_lookup

    def is_inside(self, row: int, col:int) -> bool:
        return 0 <= row < self.n_rows and 0 <= col < self.n_cols

    def cell_at(self, row: int, col: int) -> GridObject | None:
        if not self.is_inside(row, col):
            return self.outside_object
        return self.rows[row][col]

    def render(self, *, overlays: dict[tuple[int, int], str] | None = None) -> str:
        """Return a text rendering of the grid with the optional overlaid."""

        lines: list[str] = []
        for row_index, row in enumerate(self.rows):
            symbols: list[str] = []
            for col_index, grid_object in enumerate(row):
                if overlays and (row_index, col_index) in overlays:
                    symbols.append(overlays[(row_index, col_index)])
                else:
                    symbols.append(grid_object.symbol)
            lines.append("".join(symbols))
        return "\n".join(lines)


def simulate(world: Grid, current_state: State, action: Action) -> Move:
        # Calculate the proposed new state based on the action
        proposed_state = action.apply(current_state)

        # Create a Move object to track the transition details
        move = Move(old_state=current_state, proposed_state=proposed_state)

        # Determine the GridObject at the proposed state and apply its effects
        target_object = world.cell_at(proposed_state.row, proposed_state.col)

        target_object.apply(world, move)

        # Return the move
        return move