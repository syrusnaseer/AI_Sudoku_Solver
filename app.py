"""AI Sudoku Solver - Streamlit dashboard (Phase 5).

Flow: enter or load a puzzle -> Validate -> choose an algorithm -> Fast Solve.
The solve buttons call the real solvers in algorithms/.
"""

import streamlit as st

from algorithms import basic_solver, optimized_solver
from components.sudoku_grid import (
    read_board_from_state,
    render_input_grid,
    show_board,
    write_board_to_state,
)
from data.puzzles import PUZZLES, empty_board, get_puzzle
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


# ---------- state ----------

def init_state():
    """Create the session values once, on the first run."""
    if "mode" not in st.session_state:
        st.session_state.mode = "edit"      # "edit" = typing a puzzle, "result" = showing a solution
        st.session_state.puzzle = None      # the puzzle that was solved (original numbers)
        st.session_state.solution = None    # the solved board
        st.session_state.result = None      # last SolveResult
        st.session_state.feedback = None    # (kind, [messages]) shown under the buttons
        write_board_to_state(empty_board())


def back_to_edit_mode():
    st.session_state.mode = "edit"
    st.session_state.result = None
    st.session_state.feedback = None


def clear_feedback():
    """Called when the user edits a cell: old messages/results no longer apply."""
    st.session_state.result = None
    st.session_state.feedback = None


def current_puzzle():
    """The puzzle to work on: the stored one in result mode, else the typed grid."""
    if st.session_state.mode == "result":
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
        st.session_state.mode = "result"
        st.session_state.feedback = ("success", [f"Solved with {result.algorithm}."])
    else:
        st.session_state.feedback = ("warning", [result.message])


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


# ---------- page ----------

st.set_page_config(page_title="AI Sudoku Solver", layout="wide")
st.markdown(f"<style>{APP_CSS}</style>", unsafe_allow_html=True)
init_state()

st.title("AI Sudoku Solver")
st.caption("Sudoku as a Constraint Satisfaction Problem: Backtracking, MRV and Forward Checking")

grid_col, control_col = st.columns([3, 2], gap="large")

with grid_col:
    if st.session_state.mode == "edit":
        st.caption("Type 1-9 in a cell and leave empty cells blank. Press Tab to move to the next cell.")
        render_input_grid(on_change=clear_feedback)
    else:
        puzzle = st.session_state.puzzle
        given = {(r, c) for r in range(9) for c in range(9) if puzzle[r][c] != 0}
        show_board(st.session_state.solution, given)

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
        b.button("Fast Solve", key="solve_btn", type="primary", on_click=solve_clicked)
        if st.session_state.mode == "result":
            st.button("Edit puzzle", key="edit_btn", on_click=edit_puzzle)

    show_feedback()
    if st.session_state.result is not None:
        show_results(st.session_state.result)
