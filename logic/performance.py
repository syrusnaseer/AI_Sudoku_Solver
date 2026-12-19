"""Performance measurement: the result record shared by both solvers.

Definitions (used identically by both algorithms, so results are comparable):
    nodes      = number of value assignments tried (a value placed in a cell
                 after passing the constraint check).
    backtracks = number of assignments undone because the search below failed.
    time       = seconds spent in the search, measured with time.perf_counter().

Recorded steps (only when a solver is called with record_steps=True).
Each step is a tuple: (kind, row, col, value, info)
    "assign"    : `value` was placed in (row, col).
                  info = number of candidates the cell had (optimized solver),
                  or None (basic solver).
    "backtrack" : that assignment was undone.
                  info = (row, col) of a neighbour that Forward Checking left
                  with no candidates, or None.
"""

import statistics
from dataclasses import dataclass, field


@dataclass
class SolveResult:
    algorithm: str          # e.g. "Basic Backtracking"
    solved: bool            # True if a complete valid solution was found
    board: list             # solved board, or the original board if not solved
    nodes: int = 0
    backtracks: int = 0
    time_seconds: float = 0.0
    message: str = ""       # short explanation, mainly for failures
    steps: list = field(default_factory=list)  # recorded search steps (see above)


def compare(board, solvers, runs=5):
    """Run every solver on the same board and return one SolveResult per solver.

    solvers: {name: solve_function}. Nodes and backtracks are identical on every
    run, so they are exact; time is the median of `runs` runs to reduce noise.
    """
    results = []
    for solve in solvers.values():
        times = []
        result = None
        for _ in range(runs):
            result = solve(board)
            times.append(result.time_seconds)
        result.time_seconds = statistics.median(times)
        results.append(result)
    return results
