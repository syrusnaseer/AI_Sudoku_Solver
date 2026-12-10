"""Candidate calculation: which values are still legal for each empty cell.

A cell's "domain" is the set of values 1-9 it may still take (CSP term).
Domains are stored in a dict {(row, col): set_of_values} for empty cells only.
"""

SIZE = 9
BOX = 3


def _peers_of(row, col):
    """Cells that share a row, column or 3x3 box with (row, col), excluding itself."""
    peers = set()
    for i in range(SIZE):
        peers.add((row, i))
        peers.add((i, col))
    top, left = (row // BOX) * BOX, (col // BOX) * BOX
    for r in range(top, top + BOX):
        for c in range(left, left + BOX):
            peers.add((r, c))
    peers.discard((row, col))
    return sorted(peers)


# Precomputed once: every cell has 20 peers.
PEERS = {(r, c): _peers_of(r, c) for r in range(SIZE) for c in range(SIZE)}


def get_candidates(board, row, col):
    """Return the set of legal values for an empty cell (empty set if cell is filled)."""
    if board[row][col] != 0:
        return set()
    used = {board[r][c] for r, c in PEERS[(row, col)]}
    return set(range(1, 10)) - used


def build_domains(board):
    """Return {(row, col): candidates} for every empty cell of the board."""
    return {
        (r, c): get_candidates(board, r, c)
        for r in range(SIZE)
        for c in range(SIZE)
        if board[r][c] == 0
    }
