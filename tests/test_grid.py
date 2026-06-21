from __future__ import annotations

import pytest

from gridworld import (
    DEFAULT_ACTIONS,
    DEFAULT_GRID,
    DEFAULT_OBJECTS,
    Action,
    Grid,
    GridObject,
    Move,
    State,
    simulate,
)


def test_action_apply_returns_the_expected_state() -> None:
    action = Action("right", 0, 1)

    assert action.apply(State(2, 3)) == State(2, 4)


def test_grid_parses_shape_and_renders_symbols_with_overlays() -> None:
    grid = Grid(
        """
        .G
        X#
        """
    )

    assert grid.n_rows == 2
    assert grid.n_cols == 2
    assert grid.render() == ".G\nX#"
    assert grid.render(overlays={(1, 1): "A"}) == ".G\nXA"


def test_grid_cell_lookup_returns_default_outside_object() -> None:
    grid = Grid(".G")

    assert grid.cell_at(0, 0).name == "empty"
    assert grid.cell_at(0, -1).name == "wall"


def test_simulate_moves_into_empty_cell_and_returns_transition_values() -> None:
    grid = Grid("..G")

    move = simulate(grid, State(0, 0), DEFAULT_ACTIONS[3])

    assert move.old_state == State(0, 0)
    assert move.proposed_state == State(0, 1)
    assert move.new_state == State(0, 1)
    assert move.reward == -1
    assert not move.done


def test_goal_and_trap_finish_the_move() -> None:
    goal_grid = Grid(".G")
    trap_grid = Grid(".X")

    goal_move = simulate(goal_grid, State(0, 0), DEFAULT_ACTIONS[3])
    trap_move = simulate(trap_grid, State(0, 0), DEFAULT_ACTIONS[3])

    assert goal_move.new_state == State(0, 1)
    assert goal_move.reward == 10
    assert goal_move.done
    assert trap_move.new_state == State(0, 1)
    assert trap_move.reward == -10
    assert trap_move.done


def test_wall_and_outside_block_movement_with_step_cost() -> None:
    wall_grid = Grid(".#G")
    outside_grid = Grid(".G")

    wall_move = simulate(wall_grid, State(0, 0), DEFAULT_ACTIONS[3])
    outside_move = simulate(outside_grid, State(0, 0), DEFAULT_ACTIONS[2])

    assert wall_move.new_state == State(0, 0)
    assert wall_move.reward == -1
    assert not wall_move.done
    assert outside_move.new_state == State(0, 0)
    assert outside_move.reward == -1
    assert not outside_move.done


def test_custom_outside_object_is_used_for_off_grid_moves() -> None:
    outside = GridObject("!", "edge", blocks=True, reward=-5)
    grid = Grid(".G", outside_object=outside)

    move = simulate(grid, State(0, 0), DEFAULT_ACTIONS[2])

    assert move.new_state == State(0, 0)
    assert move.reward == -5
    assert not move.done


def test_custom_grid_object_effect_can_modify_the_move() -> None:
    def teleport(_grid: Grid, move: Move) -> None:
        move.new_state = State(1, 0)
        move.reward += 4
        move.info["effect"] = "teleport"

    objects = [
        *DEFAULT_OBJECTS,
        GridObject("T", "teleporter", reward=-1, effect=teleport),
    ]
    grid = Grid(
        """
        .T
        .G
        """,
        objects,
    )

    move = simulate(grid, State(0, 0), DEFAULT_ACTIONS[3])

    assert move.new_state == State(1, 0)
    assert move.reward == 3
    assert not move.done
    assert move.info == {"effect": "teleport"}


def test_custom_objects_are_passed_as_an_iterable() -> None:
    objects = [
        *DEFAULT_OBJECTS,
        GridObject("~", "mud", reward=-3),
    ]
    grid = Grid(".~", objects)

    move = simulate(grid, State(0, 0), DEFAULT_ACTIONS[3])

    assert move.new_state == State(0, 1)
    assert move.reward == -3


def test_custom_actions_can_be_used_with_simulate() -> None:
    wait = Action("wait", 0, 0)
    grid = Grid(".")

    move = simulate(grid, State(0, 0), wait)

    assert move.proposed_state == State(0, 0)
    assert move.new_state == State(0, 0)
    assert move.reward == -1


def test_grid_validation_rejects_invalid_grids_and_objects() -> None:
    with pytest.raises(ValueError, match="at least one non-empty row"):
        Grid("")

    with pytest.raises(ValueError, match="same length"):
        Grid(
            """
            .
            ..
            """
        )

    with pytest.raises(ValueError, match="unknown grid symbol"):
        Grid(".?")

    with pytest.raises(ValueError, match="duplicate grid object symbol"):
        Grid(
            ".",
            [
                GridObject(".", "empty"),
                GridObject(".", "duplicate empty"),
            ],
        )


def test_default_grid_is_valid() -> None:
    grid = Grid(DEFAULT_GRID)

    assert grid.n_rows == 4
    assert grid.n_cols == 7
