"""Validation tests. Run from the project root: python -m unittest discover -s tests -t ."""

import unittest

from data.puzzles import PUZZLES, copy_board, empty_board, get_puzzle
from logic.validation import (
    check_shape_and_range,
    find_dead_cells,
    get_conflicting_cells,
    is_valid,
    is_valid_placement,
    validate_board,
)


class TestValidBoards(unittest.TestCase):
    def test_sample_puzzles_are_valid(self):
        for name in PUZZLES:
            with self.subTest(puzzle=name):
                self.assertEqual(validate_board(get_puzzle(name)), [])

    def test_empty_board_is_valid(self):
        self.assertTrue(is_valid(empty_board()))

    def test_validation_does_not_change_board(self):
        board = get_puzzle("Medium")
        before = copy_board(board)
        validate_board(board)
        self.assertEqual(board, before)


class TestConflicts(unittest.TestCase):
    def test_row_duplicate(self):
        board = empty_board()
        board[2][0] = 5
        board[2][8] = 5
        errors = validate_board(board)
        self.assertIn("Row 3 has duplicate number 5.", errors)

    def test_column_duplicate(self):
        board = empty_board()
        board[0][4] = 7
        board[8][4] = 7
        errors = validate_board(board)
        self.assertIn("Column 5 has duplicate number 7.", errors)

    def test_box_duplicate(self):
        board = empty_board()
        board[3][3] = 2
        board[5][5] = 2  # same box (Box 5), different row and column
        errors = validate_board(board)
        self.assertEqual(errors, ["Box 5 has duplicate number 2."])

    def test_conflicting_cells_for_highlighting(self):
        board = empty_board()
        board[3][3] = 2
        board[5][5] = 2
        self.assertEqual(get_conflicting_cells(board), {(3, 3), (5, 5)})

    def test_no_conflicting_cells_on_valid_board(self):
        self.assertEqual(get_conflicting_cells(get_puzzle("Hard")), set())


class TestShapeAndRange(unittest.TestCase):
    def test_value_too_large(self):
        board = empty_board()
        board[0][0] = 10
        self.assertEqual(len(check_shape_and_range(board)), 1)

    def test_negative_value(self):
        board = empty_board()
        board[4][4] = -1
        self.assertFalse(is_valid(board))

    def test_non_integer_values(self):
        for bad in (3.5, "5", None, True, [1]):
            with self.subTest(value=bad):
                board = empty_board()
                board[1][1] = bad
                self.assertFalse(is_valid(board))

    def test_wrong_number_of_rows(self):
        self.assertFalse(is_valid(empty_board()[:8]))

    def test_wrong_row_length(self):
        board = empty_board()
        board[3] = [0] * 8
        errors = validate_board(board)
        self.assertEqual(errors, ["Row 4 must have exactly 9 cells."])

    def test_not_a_board(self):
        for bad in (None, "board", 5, []):
            with self.subTest(value=bad):
                self.assertFalse(is_valid(bad))


class TestUnsolvable(unittest.TestCase):
    def make_dead_cell_board(self):
        board = empty_board()
        board[0] = [0, 1, 2, 3, 4, 5, 6, 7, 8]
        board[1][0] = 9  # (0, 0) now has no legal value
        return board

    def test_dead_cell_detected(self):
        board = self.make_dead_cell_board()
        self.assertEqual(find_dead_cells(board), [(0, 0)])
        errors = validate_board(board)
        self.assertEqual(len(errors), 1)
        self.assertIn("unsolvable", errors[0])

    def test_no_dead_cells_on_valid_puzzle(self):
        self.assertEqual(find_dead_cells(get_puzzle("Easy")), [])


class TestPlacement(unittest.TestCase):
    def test_placement_checks(self):
        board = get_puzzle("Easy")  # (0, 2) is empty; row 0 has 5, 3, 7
        self.assertFalse(is_valid_placement(board, 0, 2, 5))  # row clash
        self.assertFalse(is_valid_placement(board, 0, 2, 6))  # column clash
        self.assertFalse(is_valid_placement(board, 0, 2, 9))  # box clash
        self.assertTrue(is_valid_placement(board, 0, 2, 4))   # legal (solution value)


if __name__ == "__main__":
    unittest.main()
