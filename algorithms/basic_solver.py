"""Algorithm 1: Basic Backtracking Search.

Find the first empty cell, try values 1-9, keep a value only if it does not
break a Sudoku constraint, then recurse. If no value works, undo and backtrack.
"""

import time

from data.puzzles import copy_board
from logic.performance import SolveResult
from logic.validation import is_valid_placement, validate_board

NAME = "Basic Backtracking"


def find_empty_cell(board):
    """Return (row, col) of the first empty cell, or None if the board is full."""
    for row in range(9):
        for col in range(9):
            if board[row][col] == 0:
                return row, col
    return None


def _search(board, counts, steps):
    """Recursive backtracking. Fills `board` in place; returns True if solved.

    If `steps` is a list, every assignment and backtrack is appended to it.
    """
    cell = find_empty_cell(board)
    if cell is None:
        return True  # no empty cells left: solved

    row, col = cell
    for value in range(1, 10):
        if is_valid_placement(board, row, col, value):
            board[row][col] = value
            counts["nodes"] += 1
            if steps is not None:
                steps.append(("assign", row, col, value, None))
            if _search(board, counts, steps):
                return True
            board[row][col] = 0  # undo the assignment
            counts["backtracks"] += 1
            if steps is not None:
                steps.append(("backtrack", row, col, value, None))
    return False


def solve(board, record_steps=False):
    """Solve a board with basic backtracking and return a SolveResult.

    The input board is never modified. Invalid puzzles (conflicts, bad values,
    cells with no legal value) are rejected before searching. With
    record_steps=True the result also holds every search step (for visualization).
    """
    errors = validate_board(board)
    if errors:
        return SolveResult(NAME, False, board, message="Invalid puzzle: " + errors[0])

    work = copy_board(board)
    counts = {"nodes": 0, "backtracks": 0}
    steps = [] if record_steps else None

    start = time.perf_counter()
    solved = _search(work, counts, steps)
    elapsed = time.perf_counter() - start

    return SolveResult(
        algorithm=NAME,
        solved=solved,
        board=work if solved else copy_board(board),
        nodes=counts["nodes"],
        backtracks=counts["backtracks"],
        time_seconds=elapsed,
        message="Solved." if solved else "No solution exists for this puzzle.",
        steps=steps if steps is not None else [],
    )
