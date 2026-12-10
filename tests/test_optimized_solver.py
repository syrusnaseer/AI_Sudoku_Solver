"""Candidate + optimized solver tests. Run from the project root:
python -m unittest discover -s tests -t ."""

import unittest

from algorithms import basic_solver
from algorithms.optimized_solver import (
    forward_check,
    select_mrv_cell,
    solve,
    undo_forward_check,
)
from data.puzzles import PUZZLES, copy_board, empty_board, get_puzzle
from logic.candidates import PEERS, build_domains, get_candidates
from logic.validation import is_valid_placement, validate_board

EASY_FIRST_ROW = [5, 3, 4, 6, 7, 8, 9, 1, 2]


def count_empty(board):
    return sum(1 for row in board for v in row if v == 0)


def is_complete_solution(board):
    return count_empty(board) == 0 and validate_board(board) == []


def search_unsolvable_board():
    """Valid board with no dead cell, yet unsolvable: (0,7) and (0,8) both need 8."""
    board = empty_board()
    board[0] = [1, 2, 3, 4, 5, 6, 7, 0, 0]
    board[3][7] = 9
    board[6][8] = 9
    return board


class TestCandidates(unittest.TestCase):
    def test_every_cell_has_20_peers_excluding_itself(self):
        for cell, peers in PEERS.items():
            self.assertEqual(len(peers), 20)
            self.assertNotIn(cell, peers)

    def test_candidates_of_known_cell(self):
        self.assertEqual(get_candidates(get_puzzle("Easy"), 0, 2), {1, 2, 4})

    def test_filled_cell_has_no_candidates(self):
        self.assertEqual(get_candidates(get_puzzle("Easy"), 0, 0), set())

    def test_empty_board_domains(self):
        domains = build_domains(empty_board())
        self.assertEqual(len(domains), 81)
        self.assertTrue(all(d == set(range(1, 10)) for d in domains.values()))

    def test_domains_match_constraint_check(self):
        board = get_puzzle("Medium")
        domains = build_domains(board)
        self.assertEqual(len(domains), count_empty(board))
        for (r, c), values in domains.items():
            expected = {v for v in range(1, 10) if is_valid_placement(board, r, c, v)}
            self.assertEqual(values, expected)


class TestMrvAndForwardChecking(unittest.TestCase):
    def test_mrv_picks_fewest_candidates(self):
        domains = {(0, 0): {1, 2}, (0, 1): {3}, (1, 0): {4, 5, 6}}
        self.assertEqual(select_mrv_cell(domains), (0, 1))

    def test_mrv_tie_goes_to_first_cell_in_row_major_order(self):
        domains = {(5, 5): {1, 2}, (2, 7): {3, 4}, (2, 3): {5, 6}}
        self.assertEqual(select_mrv_cell(domains), (2, 3))

    def test_forward_check_removes_value_from_peers_only(self):
        domains = {(0, 1): {4, 5}, (1, 1): {4, 6}, (8, 8): {4, 7}}
        ok, removed = forward_check(domains, (0, 0), 4)
        self.assertTrue(ok)
        self.assertEqual(sorted(removed), [(0, 1), (1, 1)])
        self.assertEqual(domains[(0, 1)], {5})
        self.assertEqual(domains[(8, 8)], {4, 7})  # not a peer: unchanged

    def test_forward_check_detects_empty_domain(self):
        domains = {(0, 1): {4}, (1, 1): {4, 6}}
        ok, removed = forward_check(domains, (0, 0), 4)
        self.assertFalse(ok)
        self.assertEqual(domains[(0, 1)], set())

    def test_undo_restores_domains(self):
        domains = {(0, 1): {4, 5}, (1, 1): {4, 6}}
        before = {cell: set(v) for cell, v in domains.items()}
        _, removed = forward_check(domains, (0, 0), 4)
        undo_forward_check(domains, removed, 4)
        self.assertEqual(domains, before)


class TestOptimizedSolver(unittest.TestCase):
    def test_sample_puzzles_are_solved(self):
        for name in PUZZLES:
            with self.subTest(puzzle=name):
                result = solve(get_puzzle(name))
                self.assertTrue(result.solved)
                self.assertTrue(is_complete_solution(result.board))

    def test_given_numbers_are_preserved(self):
        puzzle = get_puzzle("Hard")
        result = solve(puzzle)
        for r in range(9):
            for c in range(9):
                if puzzle[r][c] != 0:
                    self.assertEqual(result.board[r][c], puzzle[r][c])

    def test_known_solution_for_easy(self):
        self.assertEqual(solve(get_puzzle("Easy")).board[0], EASY_FIRST_ROW)

    def test_same_solution_as_basic_solver(self):
        for name in PUZZLES:
            with self.subTest(puzzle=name):
                puzzle = get_puzzle(name)
                self.assertEqual(solve(puzzle).board, basic_solver.solve(puzzle).board)

    def test_input_board_is_not_modified(self):
        puzzle = get_puzzle("Hard")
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


class TestOptimizedMetrics(unittest.TestCase):
    def test_counters_and_time_are_recorded(self):
        result = solve(get_puzzle("Hard"))
        self.assertGreater(result.nodes, 0)
        self.assertGreaterEqual(result.backtracks, 0)
        self.assertGreaterEqual(result.time_seconds, 0)
        self.assertEqual(result.algorithm, "Optimized Backtracking")

    def test_nodes_equal_backtracks_plus_empty_cells_when_solved(self):
        for name in PUZZLES:
            with self.subTest(puzzle=name):
                puzzle = get_puzzle(name)
                result = solve(puzzle)
                self.assertEqual(result.nodes, result.backtracks + count_empty(puzzle))

    def test_counts_are_deterministic(self):
        a = solve(get_puzzle("Hard"))
        b = solve(get_puzzle("Hard"))
        self.assertEqual((a.nodes, a.backtracks), (b.nodes, b.backtracks))

    def test_explores_fewer_nodes_than_basic_on_hard(self):
        puzzle = get_puzzle("Hard")
        self.assertLess(solve(puzzle).nodes, basic_solver.solve(puzzle).nodes)


class TestOptimizedInvalidAndUnsolvable(unittest.TestCase):
    def test_conflicting_puzzle_is_rejected(self):
        board = empty_board()
        board[0][0] = 5
        board[0][1] = 5
        result = solve(board)
        self.assertFalse(result.solved)
        self.assertIn("Invalid puzzle", result.message)
        self.assertEqual(result.nodes, 0)

    def test_dead_cell_puzzle_is_rejected_without_search(self):
        board = empty_board()
        board[0] = [0, 1, 2, 3, 4, 5, 6, 7, 8]
        board[1][0] = 9
        result = solve(board)
        self.assertFalse(result.solved)
        self.assertEqual(result.nodes, 0)

    def test_unsolvable_puzzle_found_early_by_forward_checking(self):
        board = search_unsolvable_board()
        self.assertEqual(validate_board(board), [])  # passes validation
        before = copy_board(board)
        result = solve(board)
        self.assertFalse(result.solved)
        self.assertEqual(result.nodes, result.backtracks)  # everything undone
        self.assertEqual(result.board, before)
        self.assertEqual(board, before)
        # Forward checking spots the empty domain right after the first assignment.
        self.assertEqual((result.nodes, result.backtracks), (1, 1))


if __name__ == "__main__":
    unittest.main()
