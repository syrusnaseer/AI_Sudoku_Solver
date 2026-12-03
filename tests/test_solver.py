"""Tests. Run from the project root: python -m unittest discover -s tests -t ."""

import unittest

from data.puzzles import PUZZLES, copy_board, empty_board, get_puzzle


class TestPuzzleData(unittest.TestCase):
    def test_all_puzzles_are_9x9_with_valid_values(self):
        for name, board in PUZZLES.items():
            with self.subTest(puzzle=name):
                self.assertEqual(len(board), 9)
                for row in board:
                    self.assertEqual(len(row), 9)
                    for value in row:
                        self.assertIn(value, range(10))

    def test_empty_board(self):
        board = empty_board()
        self.assertEqual(len(board), 9)
        self.assertTrue(all(v == 0 for row in board for v in row))

    def test_get_puzzle_returns_independent_copy(self):
        board = get_puzzle("Easy")
        board[0][2] = 4
        self.assertEqual(PUZZLES["Easy"][0][2], 0)

    def test_copy_board_is_independent(self):
        original = get_puzzle("Hard")
        clone = copy_board(original)
        clone[0][0] = 0
        self.assertEqual(original[0][0], 8)


if __name__ == "__main__":
    unittest.main()
