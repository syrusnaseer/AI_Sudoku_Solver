"""Performance measurement: the result record shared by both solvers.

Definitions (used identically by both algorithms, so results are comparable):
    nodes      = number of value assignments tried (a value placed in a cell
                 after passing the constraint check).
    backtracks = number of assignments undone because the search below failed.
    time       = seconds spent in the search, measured with time.perf_counter().
"""

from dataclasses import dataclass


@dataclass
class SolveResult:
    algorithm: str          # e.g. "Basic Backtracking"
    solved: bool            # True if a complete valid solution was found
    board: list             # solved board, or the original board if not solved
    nodes: int = 0
    backtracks: int = 0
    time_seconds: float = 0.0
    message: str = ""       # short explanation, mainly for failures
