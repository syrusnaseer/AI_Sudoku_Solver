"""AI Sudoku Solver - Streamlit dashboard.

Flow: enter or load a puzzle -> Validate -> choose an algorithm ->
Fast Solve, Step-by-Step, or Compare both algorithms.
All buttons call the real solvers in algorithms/.
"""

import streamlit as st

from algorithms import basic_solver, optimized_solver
from components.sudoku_grid import (
    read_board_from_state,
    render_input_grid,
    show_board,
    write_board_to_state,
)
from components.visualization import (
    board_for_display,
    comparison_figures,
    comparison_rows,
    comparison_summary,
    describe_step,
    show_figure,
    show_step_board,
)
from data.puzzles import PUZZLES, empty_board, get_puzzle
from logic.performance import compare
from logic.validation import validate_board

SOLVERS = {
    basic_solver.NAME: basic_solver.solve,
    optimized_solver.NAME: optimized_solver.solve,
}

APP_CSS = """
.block-container{padding-top:2rem;max-width:1100px;}
h1{font-weight:800;letter-spacing:-0.02em;margin-bottom:0;}
footer{visibility:hidden;}
[data-testid="stButton"] button{width:100%;border-radius:8px;font-weight:600;}
[data-testid="stMetric"]{background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:.6rem .8rem;}
[data-testid="stMetric"] *{color:#0f172a !important;}
"""

DEFAULTS = {
    "mode": "edit",          # "edit" = typing a puzzle, "result" = solved board, "steps" = step-by-step view
    "puzzle": None,          # the puzzle that was solved (original numbers)
    "solution": None,        # the solved board
    "result": None,          # last SolveResult (statistics)
    "feedback": None,        # (kind, [messages]) shown under the buttons
    "steps": None,           # recorded search steps for the step-by-step view
    "comparison": None,      # list of SolveResult from "Compare"
}


# ---------- state ----------

def init_state():
    """Create the session values once."""
    first_run = "mode" not in st.session_state
    for key, value in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value
    if first_run:
        write_board_to_state(empty_board())


def back_to_edit_mode():
    st.session_state.mode = "edit"
    st.session_state.result = None
    st.session_state.feedback = None
    st.session_state.steps = None
    st.session_state.comparison = None


def clear_feedback():
    """Called when the user edits a cell: old messages/results no longer apply."""
    st.session_state.result = None
    st.session_state.feedback = None
    st.session_state.comparison = None


def current_puzzle():
    """The puzzle to work on: the stored one after a solve, else the typed grid."""
    if st.session_state.mode != "edit":
        return st.session_state.puzzle
    return read_board_from_state()


# ---------- button actions ----------

def load_sample():
    write_board_to_state(get_puzzle(st.session_state.sample_choice))
    back_to_edit_mode()


def reset_board():
    write_board_to_state(empty_board())
    back_to_edit_mode()


def edit_puzzle():
    write_board_to_state(st.session_state.puzzle)  # restore the original numbers
    back_to_edit_mode()


def validate_clicked():
    board = current_puzzle()
    errors = validate_board(board)
    if errors:
        st.session_state.feedback = ("error", errors)
    else:
        empty = sum(1 for row in board for v in row if v == 0)
        st.session_state.feedback = ("success", [f"Puzzle is valid ({empty} empty cells)."])


def solve_clicked():
    board = current_puzzle()
    errors = validate_board(board)
    if errors:
        st.session_state.result = None
        st.session_state.feedback = ("error", errors)
        return

    result = SOLVERS[st.session_state.algorithm](board)
    st.session_state.result = result
    if result.solved:
        st.session_state.puzzle = board
        st.session_state.solution = result.board
        st.session_state.steps = None
        st.session_state.mode = "result"
        st.session_state.feedback = ("success", [f"Solved with {result.algorithm}."])
    else:
        st.session_state.feedback = ("warning", [result.message])


def step_clicked():
    board = current_puzzle()
    errors = validate_board(board)
    if errors:
        st.session_state.result = None
        st.session_state.feedback = ("error", errors)
        return

    solver = SOLVERS[st.session_state.algorithm]
    result = solver(board)  # statistics come from a normal run (no recording overhead)
    st.session_state.result = result
    if not result.solved:
        st.session_state.feedback = ("warning", [result.message])
        return

    st.session_state.puzzle = board
    st.session_state.solution = result.board
    steps = solver(board, record_steps=True).steps  # second run records every step
    if not steps:  # puzzle was already complete
        st.session_state.steps = None
        st.session_state.mode = "result"
        st.session_state.feedback = ("success", ["The puzzle is already complete."])
        return

    st.session_state.steps = steps
    st.session_state.step_index = 0
    st.session_state.mode = "steps"
    st.session_state.feedback = (
        "success",
        [f"Recorded {len(steps):,} steps from {result.algorithm}. Use Next or the slider."],
    )


def step_move(direction):
    """Move the step slider by +/- the chosen jump size."""
    jump = st.session_state.get("jump_size", 1)
    total = len(st.session_state.steps)
    new_index = st.session_state.step_index + direction * jump
    st.session_state.step_index = max(0, min(total, new_index))


def compare_clicked():
    board = current_puzzle()
    errors = validate_board(board)
    if errors:
        st.session_state.comparison = None
        st.session_state.feedback = ("error", errors)
        return
    st.session_state.comparison = compare(board, SOLVERS)
    st.session_state.feedback = ("success", ["Both algorithms ran on the same puzzle. See the comparison below."])


# ---------- display helpers ----------

def show_feedback():
    if not st.session_state.feedback:
        return
    kind, messages = st.session_state.feedback
    shown = messages[:5]
    if len(messages) > 5:
        shown.append(f"...and {len(messages) - 5} more.")
    text = shown[0] if len(shown) == 1 else "\n".join(f"- {m}" for m in shown)
    {"error": st.error, "warning": st.warning, "success": st.success}[kind](text)


def show_results(result):
    with st.container(border=True):
        st.subheader("Result")
        st.caption(result.algorithm)
        left, right = st.columns(2)
        left.metric("Status", "Solved" if result.solved else "No solution")
        right.metric("Time", f"{result.time_seconds * 1000:.2f} ms")
        left.metric("Nodes explored", f"{result.nodes:,}")
        right.metric("Backtracks", f"{result.backtracks:,}")


def show_step_controls(description, assigns, backtracks):
    steps = st.session_state.steps
    total = len(steps)
    index = st.session_state.step_index
    result = st.session_state.result
    with st.container(border=True):
        st.subheader("3. Step-by-Step")
        st.markdown(description)
        st.caption(
            f"Step {index:,} of {total:,} | Assignments: {assigns:,} of {result.nodes:,} | "
            f"Backtracks: {backtracks:,} of {result.backtracks:,}"
        )
        st.slider("Step", 0, total, key="step_index")
        a, b = st.columns(2)
        a.button("Previous", key="prev_btn", on_click=step_move, args=(-1,), disabled=index == 0)
        b.button("Next", key="next_btn", on_click=step_move, args=(1,), disabled=index == total)
        st.selectbox("Jump size (steps per click)", [1, 10, 100, 1000], key="jump_size")
        st.checkbox("Show candidate values", value=True, key="show_candidates")


def show_comparison(results):
    st.divider()
    st.subheader("Algorithm comparison")
    st.caption(
        "Same puzzle, both solvers. Nodes and backtracks are exact; "
        "time is the median of 5 runs."
    )
    st.dataframe(comparison_rows(results), hide_index=True)
    st.markdown(comparison_summary(results))
    columns = st.columns(3)
    for column, figure in zip(columns, comparison_figures(results)):
        with column:
            show_figure(figure)


# ---------- page ----------

st.set_page_config(page_title="AI Sudoku Solver", layout="wide")
st.markdown(f"<style>{APP_CSS}</style>", unsafe_allow_html=True)
init_state()

st.title("AI Sudoku Solver")
st.caption("Sudoku as a Constraint Satisfaction Problem: Backtracking, MRV and Forward Checking")

grid_col, control_col = st.columns([3, 2], gap="large")

step_description = ""
step_counts = (0, 0)

with grid_col:
    mode = st.session_state.mode
    if mode == "edit":
        st.caption("Type 1-9 in a cell and leave empty cells blank. Press Tab to move to the next cell.")
        render_input_grid(on_change=clear_feedback)
    else:
        puzzle = st.session_state.puzzle
        given = {(r, c) for r in range(9) for c in range(9) if puzzle[r][c] != 0}
        if mode == "result":
            show_board(st.session_state.solution, given)
        else:
            steps = st.session_state.steps
            index = st.session_state.step_index
            board, last_step, assigns, backtracks = board_for_display(puzzle, steps, index)
            show_step_board(board, given, last_step, st.session_state.get("show_candidates", True))
            step_counts = (assigns, backtracks)
            if index == 0:
                step_description = "Initial puzzle. Press **Next** to watch the algorithm work."
            else:
                step_description = describe_step(last_step)
                if index == len(steps):
                    step_description += "\n\n**Final step: the puzzle is solved.**"

with control_col:
    with st.container(border=True):
        st.subheader("1. Puzzle")
        st.selectbox("Sample puzzle", list(PUZZLES), key="sample_choice")
        a, b = st.columns(2)
        a.button("Load sample", key="load_btn", on_click=load_sample)
        b.button("Reset board", key="reset_btn", on_click=reset_board)

    with st.container(border=True):
        st.subheader("2. Solve")
        st.radio("Algorithm", list(SOLVERS), key="algorithm")
        a, b = st.columns(2)
        a.button("Validate", key="validate_btn", on_click=validate_clicked)
        b.button("Compare both", key="compare_btn", on_click=compare_clicked)
        a, b = st.columns(2)
        a.button("Fast Solve", key="solve_btn", type="primary", on_click=solve_clicked)
        b.button("Step-by-Step", key="step_btn", on_click=step_clicked)
        if st.session_state.mode != "edit":
            st.button("Edit puzzle", key="edit_btn", on_click=edit_puzzle)

    if st.session_state.mode == "steps":
        show_step_controls(step_description, *step_counts)
    show_feedback()
    if st.session_state.result is not None:
        show_results(st.session_state.result)

if st.session_state.comparison:
    show_comparison(st.session_state.comparison)
