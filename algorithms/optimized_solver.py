"""Algorithm 2: Backtracking with Minimum Remaining Values (MRV) and Forward Checking.

MRV:              pick the unassigned cell with the fewest candidate values.
Forward Checking: after assigning a value, remove it from the candidates of the
                  cell's peers (same row, column, box). If any peer is left with
                  no candidates, this assignment cannot work, so backtrack early.
"""

import time

from data.puzzles import copy_board
from logic.candidates import PEERS, build_domains
from logic.performance import SolveResult
from logic.validation import validate_board

NAME = "Optimized Backtracking"


def select_mrv_cell(domains):
    """Return the cell with the fewest candidates (ties: first in row-major order)."""
    return min(domains, key=lambda cell: (len(domains[cell]), cell))


def forward_check(domains, cell, value):
    """Remove `value` from the candidates of the cell's unassigned peers.

    Returns (ok, removed). `removed` lists the peers changed, so the change can
    be undone. ok is False if some peer was left with no candidates (that peer
    is the last one in `removed`).
    """
    removed = []
    for peer in PEERS[cell]:
        if peer in domains and value in domains[peer]:
            domains[peer].remove(value)
            removed.append(peer)
            if not domains[peer]:
                return False, removed
    return True, removed


def undo_forward_check(domains, removed, value):
    """Put `value` back into the candidates of the peers listed in `removed`."""
    for peer in removed:
        domains[peer].add(value)


def _search(board, domains, counts, steps):
    """Recursive search. Fills `board` in place; returns True if solved.

    If `steps` is a list, every assignment and backtrack is appended to it.
    """
    if not domains:
        return True  # every cell assigned: solved

    cell = select_mrv_cell(domains)
    row, col = cell
    candidates = domains.pop(cell)  # cell is now "assigned"

    for value in sorted(candidates):
        board[row][col] = value
        counts["nodes"] += 1
        if steps is not None:
            steps.append(("assign", row, col, value, len(candidates)))

        ok, removed = forward_check(domains, cell, value)
        if ok and _search(board, domains, counts, steps):
            return True

        undo_forward_check(domains, removed, value)
        board[row][col] = 0
        counts["backtracks"] += 1
        if steps is not None:
            steps.append(("backtrack", row, col, value, None if ok else removed[-1]))

    domains[cell] = candidates  # restore before returning to the previous level
    return False


def solve(board, record_steps=False):
    """Solve a board with MRV + Forward Checking and return a SolveResult.

    The input board is never modified. Invalid puzzles are rejected before
    searching. Time includes building the initial candidate domains. With
    record_steps=True the result also holds every search step (for visualization).
    """
    errors = validate_board(board)
    if errors:
        return SolveResult(NAME, False, board, message="Invalid puzzle: " + errors[0])

    work = copy_board(board)
    counts = {"nodes": 0, "backtracks": 0}
    steps = [] if record_steps else None

    start = time.perf_counter()
    domains = build_domains(work)
    solved = _search(work, domains, counts, steps)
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
