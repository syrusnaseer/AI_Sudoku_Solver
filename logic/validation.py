"""Board validation: shape, value range, row/column/box conflicts, dead cells.

Board: 9x9 list of lists, board[row][col], 0 = empty cell.
Messages shown to the user use 1-based numbers (Row 1 ... Row 9).
"""

SIZE = 9
BOX = 3


def _is_int(value):
    """True for real integers (True/False are rejected)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _units(board=None):
    """Yield (name, cells) for every row, column and 3x3 box."""
    for r in range(SIZE):
        yield f"Row {r + 1}", [(r, c) for c in range(SIZE)]
    for c in range(SIZE):
        yield f"Column {c + 1}", [(r, c) for r in range(SIZE)]
    for b in range(SIZE):
        top, left = (b // BOX) * BOX, (b % BOX) * BOX
        cells = [(top + i, left + j) for i in range(BOX) for j in range(BOX)]
        yield f"Box {b + 1}", cells


def check_shape_and_range(board):
    """Return error messages for wrong size or values that are not integers 0-9."""
    if not isinstance(board, (list, tuple)) or len(board) != SIZE:
        return ["Board must have exactly 9 rows."]
    errors = []
    for r, row in enumerate(board):
        if not isinstance(row, (list, tuple)) or len(row) != SIZE:
            errors.append(f"Row {r + 1} must have exactly 9 cells.")
    if errors:
        return errors
    for r in range(SIZE):
        for c in range(SIZE):
            value = board[r][c]
            if not _is_int(value) or not 0 <= value <= 9:
                errors.append(
                    f"Row {r + 1}, Column {c + 1}: invalid value {value!r}. "
                    "Use a whole number from 1 to 9 (0 for empty)."
                )
    return errors


def get_conflicts(board):
    """Return a list of (message, cells) for every duplicate number in a unit.

    Assumes the board already passed check_shape_and_range.
    """
    conflicts = []
    for name, cells in _units():
        seen = {}
        for r, c in cells:
            value = board[r][c]
            if value != 0:
                seen.setdefault(value, []).append((r, c))
        for value, where in seen.items():
            if len(where) > 1:
                conflicts.append((f"{name} has duplicate number {value}.", where))
    return conflicts


def get_conflicting_cells(board):
    """Return the set of (row, col) cells involved in any conflict (for highlighting)."""
    cells = set()
    for _, where in get_conflicts(board):
        cells.update(where)
    return cells


def is_valid_placement(board, row, col, value):
    """True if `value` does not clash with row, column or box (ignoring cell itself)."""
    for i in range(SIZE):
        if i != col and board[row][i] == value:
            return False
        if i != row and board[i][col] == value:
            return False
    top, left = (row // BOX) * BOX, (col // BOX) * BOX
    for r in range(top, top + BOX):
        for c in range(left, left + BOX):
            if (r, c) != (row, col) and board[r][c] == value:
                return False
    return True


def find_dead_cells(board):
    """Return empty cells that have no legal value (proves the puzzle is unsolvable)."""
    dead = []
    for r in range(SIZE):
        for c in range(SIZE):
            if board[r][c] == 0 and not any(
                is_valid_placement(board, r, c, v) for v in range(1, 10)
            ):
                dead.append((r, c))
    return dead


def validate_board(board):
    """Return a list of error messages. An empty list means the board is valid."""
    errors = check_shape_and_range(board)
    if errors:
        return errors
    errors = [message for message, _ in get_conflicts(board)]
    if errors:
        return errors
    return [
        f"Row {r + 1}, Column {c + 1} has no possible value, so the puzzle is unsolvable."
        for r, c in find_dead_cells(board)
    ]


def is_valid(board):
    """True if validate_board finds no problems."""
    return not validate_board(board)
