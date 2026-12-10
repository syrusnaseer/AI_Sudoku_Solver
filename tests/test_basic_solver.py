"""Basic solver tests. Run from the project root: python -m unittest discover -s tests -t ."""

import unittest

from algorithms.basic_solver import solve
from data.puzzles import PUZZLES, copy_board, empty_board, get_puzzle
from logic.validation import validate_board

EASY_FIRST_ROW = [5, 3, 4, 6, 7, 8, 9, 1, 2]


def count_empty(board):
    return sum(1 for row in board for v in row if v == 0)


def is_complete_solution(board):
    """Full board, no empty cells, no conflicts."""
    return count_empty(board) == 0 and validate_board(board) == []


def search_unsolvable_board():
    """Valid board with no dead cell, yet unsolvable: (0,7) and (0,8) both need 8."""
    board = empty_board()
    board[0] = [1, 2, 3, 4, 5, 6, 7, 0, 0]
    board[3][7] = 9
    board[6][8] = 9
    return board


class TestSolvablePuzzles(unittest.TestCase):
    def test_sample_puzzles_are_solved(self):
        for name in PUZZLES:
            with self.subTest(puzzle=name):
                puzzle = get_puzzle(name)
                result = solve(puzzle)
                self.assertTrue(result.solved)
                self.assertTrue(is_complete_solution(result.board))

    def test_given_numbers_are_preserved(self):
        puzzle = get_puzzle("Medium")
        result = solve(puzzle)
        for r in range(9):
            for c in range(9):
                if puzzle[r][c] != 0:
                    self.assertEqual(result.board[r][c], puzzle[r][c])

    def test_known_solution_for_easy(self):
        self.assertEqual(solve(get_puzzle("Easy")).board[0], EASY_FIRST_ROW)

    def test_input_board_is_not_modified(self):
        puzzle = get_puzzle("Easy")
        before = copy_board(puzzle)
        solve(puzzle)
        self.assertEqual(puzzle, before)

    def test_empty_grid_is_solved(self):
        result = solve(empty_board())
        self.assertTrue(result.solved)
        self.assertTrue(is_complete_solution(result.board))

    def test_already_solved_puzzle(self):
        solved = solve(get_puzzle("Easy")).board
        result = solve(solved)
        self.assertTrue(result.solved)
        self.assertEqual(result.board, solved)
        self.assertEqual((result.nodes, result.backtracks), (0, 0))


class TestMetrics(unittest.TestCase):
    def test_counters_and_time_are_recorded(self):
        result = solve(get_puzzle("Medium"))
        self.assertGreater(result.nodes, 0)
        self.assertGreaterEqual(result.backtracks, 0)
        self.assertGreaterEqual(result.time_seconds, 0)
        self.assertEqual(result.algorithm, "Basic Backtracking")

    def test_nodes_equal_backtracks_plus_empty_cells_when_solved(self):
        # Every assignment is either kept (one per empty cell) or undone.
        for name in ("Easy", "Medium"):
            with self.subTest(puzzle=name):
                puzzle = get_puzzle(name)
                result = solve(puzzle)
                self.assertEqual(result.nodes, result.backtracks + count_empty(puzzle))

    def test_counts_are_deterministic(self):
        a = solve(get_puzzle("Medium"))
        b = solve(get_puzzle("Medium"))
        self.assertEqual((a.nodes, a.backtracks), (b.nodes, b.backtracks))


class TestInvalidAndUnsolvable(unittest.TestCase):
    def test_conflicting_puzzle_is_rejected(self):
        board = empty_board()
        board[0][0] = 5
        board[0][1] = 5
        result = solve(board)
        self.assertFalse(result.solved)
        self.assertIn("Invalid puzzle", result.message)
        self.assertEqual(result.nodes, 0)

    def test_out_of_range_value_is_rejected(self):
        board = empty_board()
        board[4][4] = 12
        self.assertFalse(solve(board).solved)

    def test_dead_cell_puzzle_is_rejected_without_search(self):
        board = empty_board()
        board[0] = [0, 1, 2, 3, 4, 5, 6, 7, 8]
        board[1][0] = 9
        result = solve(board)
        self.assertFalse(result.solved)
        self.assertEqual(result.nodes, 0)

    def test_unsolvable_puzzle_found_by_search(self):
        board = search_unsolvable_board()
        self.assertEqual(validate_board(board), [])  # passes validation
        before = copy_board(board)
        result = solve(board)
        self.assertFalse(result.solved)
        self.assertGreater(result.backtracks, 0)
        self.assertEqual(result.nodes, result.backtracks)  # everything undone
        self.assertEqual(result.board, before)
        self.assertEqual(board, before)


if __name__ == "__main__":
    unittest.main()
