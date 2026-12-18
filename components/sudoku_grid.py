"""Sudoku grid component.

- render_input_grid(): 81 text boxes the user types into (values live in
  st.session_state under the keys cell_<row>_<col>).
- show_board(): read-only coloured board used to display the solved puzzle.

Board: 9x9 list of lists, board[row][col], 0 = empty cell.
"""

import streamlit as st

from logic.validation import check_shape_and_range, get_conflicting_cells

SIZE = 9
DIGITS = "123456789"

SHADE = "#eef2f7"       # alternate 3x3 boxes are lightly shaded
CONFLICT_BG = "#fecaca"
CONFLICT_TEXT = "#b91c1c"


# ---------- converting between cell text and board values ----------

def cell_key(row, col):
    return f"cell_{row}_{col}"


def parse_cell(text):
    """Text from a cell -> int (0 = empty).

    Anything that is not blank, 0, '.' or a single digit 1-9 is returned
    unchanged, so validate_board() can report it as an invalid value.
    """
    text = "" if text is None else str(text).strip()
    if text in ("", "0", "."):
        return 0
    if len(text) == 1 and text in DIGITS:
        return int(text)
    return text


def cell_text(value):
    """Board value -> text shown in a cell (0 -> empty)."""
    return "" if value in (0, None) else str(value)


def read_board_from_state():
    """Build a board from the 81 input boxes."""
    return [
        [parse_cell(st.session_state.get(cell_key(r, c), "")) for c in range(SIZE)]
        for r in range(SIZE)
    ]


def write_board_to_state(board):
    """Put a board into the 81 input boxes."""
    for r in range(SIZE):
        for c in range(SIZE):
            st.session_state[cell_key(r, c)] = cell_text(board[r][c])


# ---------- editable grid ----------

INPUT_GRID_CSS = """
.st-key-sudoku_input{max-width:560px;gap:4px !important;}
.st-key-sudoku_input [data-testid="stHorizontalBlock"]{flex-wrap:nowrap !important;gap:4px !important;}
.st-key-sudoku_input [data-testid="stColumn"],
.st-key-sudoku_input [data-testid="column"]{min-width:0 !important;width:auto !important;flex:1 1 0 !important;}
.st-key-sudoku_input input{text-align:center;font-weight:700;font-size:1.3rem;
  padding:0 !important;height:2.6rem;color:#111827 !important;caret-color:#2563eb;}
.st-key-sudoku_input [data-baseweb="input"]{border-radius:6px;}
@media (max-width:640px){.st-key-sudoku_input input{height:2.1rem;font-size:1.05rem;}}
"""


def _cell_css(conflicts):
    """Per-cell colours: box shading, and red for cells that break a rule."""
    rules = []
    for r in range(SIZE):
        for c in range(SIZE):
            sel = f".st-key-{cell_key(r, c)}"
            if (r, c) in conflicts:
                bg, text = CONFLICT_BG, f"{sel} input{{color:{CONFLICT_TEXT} !important;}}"
            else:
                bg = SHADE if (r // 3 + c // 3) % 2 == 0 else "#ffffff"
                text = ""
            rules.append(
                f"{sel} [data-baseweb], {sel} input{{background-color:{bg} !important;}}{text}"
            )
    return "".join(rules)


def render_input_grid(on_change=None):
    """Draw the editable 9x9 grid. Cells that break a rule are shown in red."""
    board = read_board_from_state()
    conflicts = set()
    if not check_shape_and_range(board):
        conflicts = get_conflicting_cells(board)

    st.markdown(f"<style>{INPUT_GRID_CSS}{_cell_css(conflicts)}</style>", unsafe_allow_html=True)
    with st.container(key="sudoku_input"):
        for r in range(SIZE):
            cols = st.columns(SIZE, gap="small")
            for c in range(SIZE):
                cols[c].text_input(
                    f"Row {r + 1}, column {c + 1}",
                    key=cell_key(r, c),
                    max_chars=1,
                    label_visibility="collapsed",
                    on_change=on_change,
                )


# ---------- read-only board (original vs AI-filled numbers) ----------

BOARD_CSS = """
.sd-board{display:grid;grid-template-columns:repeat(9,1fr);width:100%;max-width:560px;
  aspect-ratio:1/1;border:3px solid #111827;border-radius:8px;overflow:hidden;background:#fff;box-sizing:border-box;}
.sd-cell{display:flex;align-items:center;justify-content:center;box-sizing:border-box;min-width:0;
  border:1px solid #cbd5e1;font-size:clamp(1rem,4.5vw,1.7rem);color:#111827;}
.sd-right{border-right:3px solid #111827;}
.sd-bottom{border-bottom:3px solid #111827;}
.sd-given{font-weight:800;color:#111827;}
.sd-ai{font-weight:600;color:#2563eb;background:#eff6ff;}
.sd-legend{margin-top:.6rem;font-size:.9rem;}
"""

LEGEND_HTML = (
    '<div class="sd-legend">'
    '<span style="color:#111827;font-weight:800">&#9632; Original</span> &nbsp; '
    '<span style="color:#2563eb;font-weight:700">&#9632; AI-filled</span>'
    "</div>"
)


def board_html(board, given_cells):
    """Return the HTML for a board. Cells in `given_cells` are original numbers."""
    cells = []
    for r in range(SIZE):
        for c in range(SIZE):
            value = board[r][c]
            classes = ["sd-cell"]
            if c % 3 == 2 and c != SIZE - 1:
                classes.append("sd-right")
            if r % 3 == 2 and r != SIZE - 1:
                classes.append("sd-bottom")
            if value != 0:
                classes.append("sd-given" if (r, c) in given_cells else "sd-ai")
            text = "" if value == 0 else str(value)
            cells.append(f'<div class="{" ".join(classes)}">{text}</div>')
    return f'<div class="sd-board">{"".join(cells)}</div>'


def show_board(board, given_cells):
    """Display a read-only board with a small legend."""
    st.markdown(
        f"<style>{BOARD_CSS}</style>{board_html(board, given_cells)}{LEGEND_HTML}",
        unsafe_allow_html=True,
    )
