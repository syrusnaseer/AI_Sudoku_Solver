"""Phase 7 edge cases, run on BOTH solvers.
Run from the project root: python -m unittest discover -s tests -t ."""

import logging
import os
import unittest

from streamlit.testing.v1 import AppTest

from algorithms import basic_solver, optimized_solver
from components.sudoku_grid import cell_key
from components.visualization import comparison_summary, replay_steps
from data.puzzles import PUZZLES, copy_board, empty_board, get_puzzle
from logic.performance import compare
from logic.validation import validate_board

logging.getLogger("streamlit").setLevel(logging.ERROR)

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
SOLVERS = {basic_solver.NAME: basic_solver.solve, optimized_solver.NAME: optimized_solver.solve}
BOTH = (basic_solver, optimized_solver)

# A known 17-clue puzzle (the minimum number of clues for a unique solution).
SEVENTEEN_CLUES = [
    "000000010", "400000000", "020000000",
    "000050407", "008000300", "001090000",
    "300400200", "050100000", "000806000",
]


def solved_board():
    return optimized_solver.solve(get_puzzle("Easy")).board


def is_complete_solution(board):
    return all(v != 0 for row in board for v in row) and validate_board(board) == []


def keeps_givens(puzzle, solution):
    return all(puzzle[r][c] in (0, solution[r][c]) for r in range(9) for c in range(9))


class TestBoundaryPuzzles(unittest.TestCase):
    def test_one_empty_cell(self):
        full = solved_board()
        for module in BOTH:
            with self.subTest(solver=module.NAME):
                puzzle = copy_board(full)
                puzzle[4][4] = 0
                result = module.solve(puzzle)
                self.assertTrue(result.solved)
                self.assertEqual(result.board, full)
                self.assertEqual((result.nodes, result.backtracks), (1, 0))

    def test_few_clues_many_solutions(self):
        puzzle = empty_board()
        puzzle[0][0], puzzle[4][4], puzzle[8][8] = 1, 2, 3
        for module in BOTH:
            with self.subTest(solver=module.NAME):
                result = module.solve(puzzle)
                self.assertTrue(result.solved)
                self.assertTrue(is_complete_solution(result.board))
                self.assertTrue(keeps_givens(puzzle, result.board))

    def test_seventeen_clue_puzzle(self):
        puzzle = [[int(ch) for ch in row] for row in SEVENTEEN_CLUES]
        result = optimized_solver.solve(puzzle)  # basic backtracking is too slow here
        self.assertTrue(result.solved)
        self.assertTrue(is_complete_solution(result.board))
        self.assertTrue(keeps_givens(puzzle, result.board))

    def test_solvers_agree_on_solvability(self):
        boards = [get_puzzle(n) for n in PUZZLES] + [empty_board(), solved_board()]
        for board in boards:
            self.assertEqual(basic_solver.solve(board).solved, optimized_solver.solve(board).solved)


class TestRejectedBoards(unittest.TestCase):
    def test_board_full_of_nines(self):
        board = [[9] * 9 for _ in range(9)]
        for module in BOTH:
            result = module.solve(board)
            self.assertFalse(result.solved)
            self.assertEqual((result.nodes, result.backtracks), (0, 0))

    def test_complete_board_with_a_duplicate(self):
        board = solved_board()
        board[0][0], board[0][1] = board[0][1], board[0][1]  # row 1 now has a repeated number
        self.assertNotEqual(validate_board(board), [])
        for module in BOTH:
            self.assertFalse(module.solve(board).solved)

    def test_wrong_size_boards(self):
        for module in BOTH:
            for bad in (None, [], [[0] * 9] * 8, [[0] * 8 for _ in range(9)]):
                with self.subTest(solver=module.NAME, board=repr(bad)[:30]):
                    self.assertFalse(module.solve(bad).solved)

    def test_rejected_boards_are_not_modified(self):
        board = empty_board()
        board[0][0] = board[0][1] = 7
        before = copy_board(board)
        for module in BOTH:
            module.solve(board)
        self.assertEqual(board, before)


class TestStepsOnEdgeCases(unittest.TestCase):
    def test_trace_of_a_puzzle_with_many_solutions(self):
        puzzle = empty_board()
        puzzle[0][0] = 5
        for module in BOTH:
            result = module.solve(puzzle, record_steps=True)
            board, assigns, backtracks = replay_steps(puzzle, result.steps, len(result.steps))
            self.assertEqual(board, result.board)
            self.assertEqual((assigns, backtracks), (result.nodes, result.backtracks))

    def test_already_complete_puzzle_has_empty_trace(self):
        for module in BOTH:
            self.assertEqual(module.solve(solved_board(), record_steps=True).steps, [])


class TestComparisonEdgeCases(unittest.TestCase):
    def test_summary_on_empty_grid_and_complete_board(self):
        for board in (empty_board(), solved_board()):
            summary = comparison_summary(compare(board, SOLVERS, runs=1))
            self.assertIsInstance(summary, str)
            self.assertNotEqual(summary, "")

    def test_compare_returns_same_solution_for_unique_puzzle(self):
        basic, optimized = compare(get_puzzle("Medium"), SOLVERS, runs=1)
        self.assertEqual(basic.board, optimized.board)


class TestInterfaceEdgeCases(unittest.TestCase):
    def new_app(self):
        return AppTest.from_file(APP_PATH, default_timeout=60).run()

    def test_step_by_step_on_empty_grid(self):
        at = self.new_app()
        at.button(key="step_btn").click()
        at.run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(at.session_state.mode, "steps")
        at.slider(key="step_index").set_value(len(at.session_state.steps))
        at.run()
        self.assertEqual(len(at.exception), 0)

    def test_compare_on_empty_grid(self):
        at = self.new_app()
        at.button(key="compare_btn").click()
        at.run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(len(at.session_state.comparison), 2)

    def test_compare_on_unsolvable_puzzle(self):
        at = self.new_app()
        for c, v in enumerate([1, 2, 3, 4, 5, 6, 7]):
            at.text_input(key=cell_key(0, c)).set_value(str(v))
        at.text_input(key=cell_key(3, 7)).set_value("9")
        at.text_input(key=cell_key(6, 8)).set_value("9")
        at.button(key="compare_btn").click()
        at.run()
        self.assertEqual(len(at.exception), 0)
        self.assertFalse(any(r.solved for r in at.session_state.comparison))

    def test_switching_algorithm_between_runs_keeps_app_healthy(self):
        at = self.new_app()
        for name in (basic_solver.NAME, optimized_solver.NAME, basic_solver.NAME):
            at.radio(key="algorithm").set_value(name)
            at.button(key="solve_btn").click()
            at.run()
            self.assertEqual(len(at.exception), 0)
            self.assertEqual(at.session_state.result.algorithm, name)


if __name__ == "__main__":
    unittest.main()
