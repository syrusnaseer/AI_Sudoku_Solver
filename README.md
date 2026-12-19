# AI Sudoku Solver

A Sudoku solver for the Artificial Intelligence course, built with classical AI:
Sudoku is modelled as a **Constraint Satisfaction Problem (CSP)** and solved with
**Backtracking Search**, then improved with **Minimum Remaining Values (MRV)** and
**Forward Checking**. The Streamlit dashboard lets you enter a puzzle, solve it,
watch the real search step by step, and compare both algorithms with measured results.

## Features

- Interactive 9x9 grid, plus Easy, Medium and Hard sample puzzles and a reset button.
- Validation: duplicates in a row, column or box, invalid values, wrong board size,
  and puzzles that are unsolvable because a cell has no legal value. Conflicting cells turn red.
- Two independent solvers: Basic Backtracking and Optimized Backtracking (MRV + Forward Checking).
- Fast Solve, with original numbers (black) and AI-filled numbers (blue) clearly separated.
- Step-by-Step mode that replays the steps the solver really took: selected cell,
  candidate values, assignments and backtracks (green = placed, red = undone, orange = a neighbour with no candidates).
- Compare both: table, plain-English summary and Plotly charts of nodes, backtracks and time.

## Sudoku as a CSP

| CSP part | In this project |
|---|---|
| Variables | The 81 cells |
| Domains | 1-9 for an empty cell; a given cell is fixed to its number |
| Constraints | 27 "all different" rules: 9 rows, 9 columns, 9 boxes |

## Algorithms

**Basic Backtracking** (`algorithms/basic_solver.py`): take the first empty cell, try 1-9, keep a
value only if it breaks no constraint, recurse; if nothing fits, undo the previous value (backtrack).

**Optimized Backtracking** (`algorithms/optimized_solver.py`):
- *MRV*: always pick the empty cell with the fewest candidates (ties: first in row-major order).
- *Forward Checking*: after placing a value, remove it from the candidates of the 20 neighbours
  (same row, column, box). If any neighbour has no candidates left, backtrack immediately.

**Metrics** (identical for both solvers, so they can be compared fairly):
- *Nodes explored*: value assignments tried.
- *Backtracks*: assignments undone because the search below them failed.
- *Time*: seconds spent in the search (`time.perf_counter`). In Compare, the median of 5 runs.
  Nodes and backtracks are exact and repeatable; time depends on the computer.

## Measured results (nodes and backtracks)

| Puzzle | Basic nodes | Basic backtracks | Optimized nodes | Optimized backtracks |
|---|---|---|---|---|
| Easy (30 clues) | 4,208 | 4,157 | 51 | 0 |
| Medium (36 clues) | 54 | 9 | 45 | 0 |
| Hard (21 clues) | 49,558 | 49,498 | 10,101 | 10,041 |

To get times on your own computer, load a puzzle and press **Compare both**. The puzzle labels describe
human difficulty, not search effort: the Medium puzzle happens to be very easy for basic backtracking,
so the optimized solver gains little there (and can be slightly slower in time because of its setup work).

## Project structure

```
AI_Sudoku_Solver/
├── app.py                      Streamlit dashboard (buttons, layout, state)
├── algorithms/
│   ├── basic_solver.py         Algorithm 1: basic backtracking
│   └── optimized_solver.py     Algorithm 2: MRV + Forward Checking
├── logic/
│   ├── validation.py           Row/column/box conflicts, ranges, dead cells
│   ├── candidates.py           Candidate values and neighbours of each cell
│   └── performance.py          SolveResult record, solver comparison
├── data/puzzles.py             Sample puzzles and board helpers
├── components/
│   ├── sudoku_grid.py          Input grid and solved-board display
│   └── visualization.py        Step replay, step board, Plotly charts
├── tests/                      117 automated tests
├── requirements.txt
└── README.md
```

A board is a 9x9 list of lists (`board[row][col]`), where `0` means an empty cell.

## Setup and run

```
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

(`streamlit run app.py` also works where the `streamlit` command is allowed.)

## Tests

```
python -m unittest discover -s tests -t .
```

117 tests cover: validation, both solvers, candidates, MRV and Forward Checking, step recording
and replay, comparison, the whole interface (driven headlessly with Streamlit's AppTest), and edge cases
(empty grid, already solved, one empty cell, 17-clue puzzle, invalid and unsolvable boards, full-of-9s boards).
Harmless "missing ScriptRunContext" warnings may appear during the interface tests.

## Requirements covered

| Requirement | Where |
|---|---|
| Interactive grid, samples, reset, validation | `app.py`, `components/sudoku_grid.py`, `logic/validation.py` |
| Basic and optimized solvers, kept separate | `algorithms/` |
| Fast Solve and Step-by-Step (real execution) | `app.py`, `components/visualization.py` |
| Nodes, backtracks, time, success/failure | `logic/performance.py` |
| Comparison table and Plotly charts | `components/visualization.py` |

## Limitations

- Basic backtracking can take very long on some puzzles (the 17-clue test puzzle is solved by the
  optimized solver only); the app has no time limit.
- If a puzzle has several solutions, the solvers return the first one they find.
- Step-by-Step keeps every step in memory (about 99,000 for the Hard puzzle with the basic solver).
- The interface tests check behaviour, not visual appearance.
- This is a solver, not a game: there is no hint or "check my answer" feature.

## Demo guide (about 3 minutes)

1. Load **Hard**, press **Validate** (valid, 60 empty cells).
2. Duplicate a number in one row: both cells turn red and Validate explains the conflict. Press **Reset board**.
3. Load **Easy**, choose Basic, press **Fast Solve**: point out original vs AI-filled numbers and the statistics.
4. Choose Optimized and press **Fast Solve** again: far fewer nodes, no backtracks.
5. Load **Hard**, choose Basic, press **Step-by-Step**, set the jump size to 1000, click Next: watch red backtracks.
   Switch to Optimized to show an orange "no candidates" early backtrack.
6. Press **Compare both**: read the table, the summary line and the three charts.

## Viva quick notes

- **CSP**: variables = 81 cells, domains = 1-9, constraints = 27 all-different groups.
- **Backtracking**: try a value, go deeper, undo when stuck.
- **MRV**: solve the most constrained cell first, so wrong paths fail early.
- **Forward Checking**: after a placement, remove it from neighbours' candidates; an empty candidate set means stop now.
- **Why optimized is better**: fewer nodes and backtracks, shown by measured numbers, not claims.
- **Unsolvable puzzle**: either a cell has no legal value (caught at validation) or the search exhausts every option and reports no solution.
