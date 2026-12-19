"""Step-by-step visualization and Plotly comparison charts.

The step view replays the steps recorded by the real solvers (see
logic/performance.py), so what you see is what the algorithm actually did.
"""

import inspect

import plotly.graph_objects as go
import streamlit as st

from components.sudoku_grid import BOARD_CSS, SIZE
from data.puzzles import copy_board
from logic.candidates import get_candidates

# ---------- replaying recorded steps ----------


def replay_steps(puzzle, steps, upto):
    """Apply the first `upto` steps to a copy of the puzzle.

    Returns (board, assignments_so_far, backtracks_so_far).
    """
    board = copy_board(puzzle)
    assigns = backtracks = 0
    for i in range(upto):
        kind, row, col, value, _ = steps[i]
        if kind == "assign":
            board[row][col] = value
            assigns += 1
        else:
            board[row][col] = 0
            backtracks += 1
    return board, assigns, backtracks


def board_for_display(puzzle, steps, upto):
    """Return (board, last_step, assigns, backtracks) for the board to draw.

    When the last step is a backtrack caused by Forward Checking, the board is
    drawn *before* the undo, so the neighbour with no candidates is visible.
    """
    board, assigns, backtracks = replay_steps(puzzle, steps, upto)
    last_step = steps[upto - 1] if upto > 0 else None
    if last_step and last_step[0] == "backtrack" and last_step[4] is not None:
        board[last_step[1]][last_step[2]] = last_step[3]
    return board, last_step, assigns, backtracks


def describe_step(step):
    """One plain-English sentence for a recorded step."""
    kind, row, col, value, info = step
    cell = f"row {row + 1}, column {col + 1}"
    if kind == "assign":
        if info is None:
            return f"**Try {value}** in {cell} (the first empty cell)."
        return f"**Try {value}** in {cell} (MRV: fewest candidates, {info} left)."
    if info is not None:
        pr, pc = info
        return (
            f"**Backtrack:** Forward Checking found that placing {value} in {cell} "
            f"leaves row {pr + 1}, column {pc + 1} with no candidates. Undo it."
        )
    return f"**Backtrack:** no valid continuation after {value} in {cell}. Undo it."


# ---------- step board (HTML) ----------

STEP_CSS = """
.sd-cands{display:grid;grid-template-columns:repeat(3,1fr);grid-template-rows:repeat(3,1fr);
  width:100%;height:100%;font-size:clamp(.4rem,1.6vw,.65rem);line-height:1;color:#64748b;}
.sd-cands span{display:flex;align-items:center;justify-content:center;}
.sd-selected{outline:3px solid #f59e0b;outline-offset:-3px;}
.sd-hl-assign{background:#dcfce7;}
.sd-hl-undo{background:#fee2e2;}
.sd-hl-wipe{background:#fed7aa;}
"""

STEP_LEGEND = (
    '<div class="sd-legend">'
    '<span style="font-weight:800">&#9632; Original</span> &nbsp; '
    '<span style="color:#2563eb;font-weight:700">&#9632; AI-placed</span> &nbsp; '
    '<span style="background:#dcfce7;padding:0 .3rem">placed</span> '
    '<span style="background:#fee2e2;padding:0 .3rem">undone</span> '
    '<span style="background:#fed7aa;padding:0 .3rem">no candidates</span>'
    "</div>"
)


def step_board_html(board, given_cells, last_step=None, show_candidates=True):
    """HTML for the board at one step: highlights the cell the step touched."""
    focus = kind = wipe = None
    if last_step:
        kind, row, col, _, info = last_step
        focus = (row, col)
        wipe = info if kind == "backtrack" else None

    cells = []
    for r in range(SIZE):
        for c in range(SIZE):
            value = board[r][c]
            classes = ["sd-cell"]
            if c % 3 == 2 and c != SIZE - 1:
                classes.append("sd-right")
            if r % 3 == 2 and r != SIZE - 1:
                classes.append("sd-bottom")

            inner = ""
            if value != 0:
                classes.append("sd-given" if (r, c) in given_cells else "sd-ai")
                inner = str(value)
            elif show_candidates:
                candidates = get_candidates(board, r, c)
                spans = "".join(f"<span>{d if d in candidates else ''}</span>" for d in range(1, 10))
                inner = f'<div class="sd-cands">{spans}</div>'

            if (r, c) == focus:
                classes.append("sd-selected")
                classes.append("sd-hl-assign" if kind == "assign" else "sd-hl-undo")
            if wipe == (r, c):
                classes.append("sd-hl-wipe")
            cells.append(f'<div class="{" ".join(classes)}">{inner}</div>')
    return f'<div class="sd-board">{"".join(cells)}</div>'


def show_step_board(board, given_cells, last_step=None, show_candidates=True):
    html = step_board_html(board, given_cells, last_step, show_candidates)
    st.markdown(f"<style>{BOARD_CSS}{STEP_CSS}</style>{html}{STEP_LEGEND}", unsafe_allow_html=True)


# ---------- comparison table, summary and Plotly charts ----------

COLORS = ["#64748b", "#2563eb"]


def comparison_rows(results):
    """Table rows (list of dicts) for the comparison table."""
    return [
        {
            "Algorithm": r.algorithm,
            "Solved": "Yes" if r.solved else "No",
            "Nodes explored": r.nodes,
            "Backtracks": r.backtracks,
            "Time (ms)": round(r.time_seconds * 1000, 3),
        }
        for r in results
    ]


def comparison_summary(results):
    """Plain-English summary of the measured results (first = basic, second = optimized)."""
    first, second = results
    if not (first.solved and second.solved):
        return "No solution was found by either algorithm."
    lines = []
    if second.nodes < first.nodes and second.nodes > 0:
        lines.append(
            f"{second.algorithm} explored {first.nodes / second.nodes:.1f}x fewer nodes "
            f"({second.nodes:,} vs {first.nodes:,})."
        )
    elif second.nodes == first.nodes:
        lines.append(f"Both algorithms explored the same number of nodes ({first.nodes:,}).")
    else:
        lines.append(f"{second.algorithm} explored more nodes ({second.nodes:,} vs {first.nodes:,}).")
    if second.backtracks < first.backtracks and second.backtracks > 0:
        lines.append(
            f"It made {first.backtracks / second.backtracks:.1f}x fewer backtracks "
            f"({second.backtracks:,} vs {first.backtracks:,})."
        )
    elif second.backtracks == 0 and first.backtracks > 0:
        lines.append(f"It needed no backtracks (the basic solver made {first.backtracks:,}).")
    if second.time_seconds >= first.time_seconds:
        lines.append(
            "On this puzzle the basic solver was as fast or faster in time, "
            "so judge by nodes and backtracks as well."
        )
    return "\n\n".join(lines)


def comparison_figures(results):
    """Three Plotly bar charts: nodes, backtracks and time for each algorithm."""
    names = [r.algorithm for r in results]
    specs = [
        ("Nodes explored", [r.nodes for r in results], "{:,}"),
        ("Backtracks", [r.backtracks for r in results], "{:,}"),
        ("Time (ms, median of runs)", [r.time_seconds * 1000 for r in results], "{:.3f}"),
    ]
    figures = []
    for title, values, fmt in specs:
        fig = go.Figure(
            go.Bar(
                x=names,
                y=values,
                text=[fmt.format(v) for v in values],
                textposition="outside",
                marker_color=COLORS[: len(names)],
                cliponaxis=False,
            )
        )
        fig.update_layout(
            title=title,
            template="plotly_white",
            showlegend=False,
            height=320,
            margin=dict(l=10, r=10, t=50, b=10),
            yaxis=dict(rangemode="tozero"),
        )
        figures.append(fig)
    return figures


def show_figure(fig):
    """Show a Plotly figure full width (works with old and new Streamlit versions)."""
    if "width" in inspect.signature(st.plotly_chart).parameters:
        st.plotly_chart(fig, width="stretch")
    else:
        st.plotly_chart(fig, use_container_width=True)
