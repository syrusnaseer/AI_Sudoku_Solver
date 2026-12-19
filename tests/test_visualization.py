"""Step recording, replay, comparison and Phase 6 interface tests.
Run from the project root: python -m unittest discover -s tests -t ."""

import logging
import os
import unittest

from streamlit.testing.v1 import AppTest

from algorithms import basic_solver, optimized_solver
from components.sudoku_grid import cell_key
from components.visualization import (
    board_for_display,
    comparison_figures,
    comparison_rows,
    comparison_summary,
    describe_step,
    replay_steps,
    step_board_html,
)
from data.puzzles import PUZZLES, copy_board, empty_board, get_puzzle
from logic.candidates import get_candidates
from logic.performance import compare
from logic.validation import get_conflicting_cells

logging.getLogger("streamlit").setLevel(logging.ERROR)

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
SOLVERS = {basic_solver.NAME: basic_solver.solve, optimized_solver.NAME: optimized_solver.solve}


def unsolvable_board():
    """Valid but unsolvable: (0,7) and (0,8) would both need an 8."""
    board = empty_board()
    board[0] = [1, 2, 3, 4, 5, 6, 7, 0, 0]
    board[3][7] = 9
    board[6][8] = 9
    return board


def new_app():
    return AppTest.from_file(APP_PATH, default_timeout=60).run()


def load_sample(at, name):
    at.selectbox(key="sample_choice").select(name)
    at.button(key="load_btn").click()
    return at.run()


class TestRecordedSteps(unittest.TestCase):
    def test_steps_match_counters_and_final_board(self):
        for module in (basic_solver, optimized_solver):
            for name in PUZZLES:
                with self.subTest(solver=module.NAME, puzzle=name):
                    puzzle = get_puzzle(name)
                    result = module.solve(puzzle, record_steps=True)
                    kinds = [s[0] for s in result.steps]
                    self.assertEqual(kinds.count("assign"), result.nodes)
                    self.assertEqual(kinds.count("backtrack"), result.backtracks)
                    board, assigns, backtracks = replay_steps(puzzle, result.steps, len(result.steps))
                    self.assertEqual(board, result.board)
                    self.assertEqual((assigns, backtracks), (result.nodes, result.backtracks))

    def test_recording_does_not_change_the_search(self):
        for module in (basic_solver, optimized_solver):
            plain = module.solve(get_puzzle("Hard"))
            recorded = module.solve(get_puzzle("Hard"), record_steps=True)
            self.assertEqual((plain.nodes, plain.backtracks), (recorded.nodes, recorded.backtracks))
            self.assertEqual(plain.steps, [])

    def test_every_replayed_state_is_conflict_free(self):
        puzzle = get_puzzle("Medium")
        for module in (basic_solver, optimized_solver):
            steps = module.solve(puzzle, record_steps=True).steps
            for upto in range(0, len(steps) + 1, 7):
                board, _, _ = replay_steps(puzzle, steps, upto)
                self.assertEqual(get_conflicting_cells(board), set(), f"{module.NAME} step {upto}")

    def test_replay_does_not_modify_puzzle(self):
        puzzle = get_puzzle("Easy")
        before = copy_board(puzzle)
        steps = optimized_solver.solve(puzzle, record_steps=True).steps
        replay_steps(puzzle, steps, len(steps))
        self.assertEqual(puzzle, before)
        self.assertEqual(replay_steps(puzzle, steps, 0)[0], before)

    def test_unsolvable_puzzle_trace_is_fully_undone(self):
        board = unsolvable_board()
        for module in (basic_solver, optimized_solver):
            steps = module.solve(board, record_steps=True).steps
            kinds = [s[0] for s in steps]
            self.assertEqual(kinds.count("assign"), kinds.count("backtrack"))
            self.assertEqual(replay_steps(board, steps, len(steps))[0], board)

    def test_forward_checking_reports_the_empty_neighbour(self):
        steps = optimized_solver.solve(unsolvable_board(), record_steps=True).steps
        self.assertEqual(steps[0], ("assign", 0, 7, 8, 1))
        self.assertEqual(steps[1], ("backtrack", 0, 7, 8, (0, 8)))

    def test_mrv_candidate_count_is_recorded(self):
        steps = optimized_solver.solve(get_puzzle("Easy"), record_steps=True).steps
        self.assertTrue(all(s[4] is not None for s in steps if s[0] == "assign"))
        basic_steps = basic_solver.solve(get_puzzle("Easy"), record_steps=True).steps
        self.assertTrue(all(s[4] is None for s in basic_steps))


class TestStepDisplay(unittest.TestCase):
    def test_wipeout_step_shows_board_before_undo(self):
        board = unsolvable_board()
        steps = optimized_solver.solve(board, record_steps=True).steps
        shown, last, assigns, backtracks = board_for_display(board, steps, 2)
        self.assertEqual(shown[0][7], 8)  # the failed assignment is still visible
        self.assertEqual(get_candidates(shown, 0, 8), set())  # neighbour has no candidates
        self.assertEqual((assigns, backtracks), (1, 1))
        html = step_board_html(shown, set(), last)
        self.assertIn("sd-hl-wipe", html)
        self.assertIn("sd-hl-undo", html)

    def test_plain_backtrack_shows_board_after_undo(self):
        puzzle = get_puzzle("Easy")
        steps = basic_solver.solve(puzzle, record_steps=True).steps
        first_backtrack = next(i for i, s in enumerate(steps) if s[0] == "backtrack")
        shown, last, _, _ = board_for_display(puzzle, steps, first_backtrack + 1)
        self.assertEqual(shown[last[1]][last[2]], 0)

    def test_html_has_81_cells_and_candidates_toggle(self):
        puzzle = get_puzzle("Easy")
        given = {(r, c) for r in range(9) for c in range(9) if puzzle[r][c]}
        with_c = step_board_html(puzzle, given, None, True)
        without = step_board_html(puzzle, given, None, False)
        self.assertEqual(with_c.count('class="sd-cell'), 81)
        self.assertEqual(with_c.count("sd-cands"), 81 - len(given))
        self.assertEqual(without.count("sd-cands"), 0)

    def test_html_highlights_assigned_cell(self):
        puzzle = get_puzzle("Easy")
        steps = optimized_solver.solve(puzzle, record_steps=True).steps
        board, last, _, _ = board_for_display(puzzle, steps, 1)
        html = step_board_html(board, set(), last)
        self.assertEqual(html.count("sd-selected"), 1)
        self.assertIn("sd-hl-assign", html)

    def test_descriptions(self):
        self.assertIn("first empty cell", describe_step(("assign", 0, 2, 4, None)))
        self.assertIn("MRV", describe_step(("assign", 0, 2, 4, 2)))
        self.assertIn("Forward Checking", describe_step(("backtrack", 0, 7, 8, (0, 8))))
        self.assertIn("row 1, column 9", describe_step(("backtrack", 0, 7, 8, (0, 8))))
        self.assertIn("no valid continuation", describe_step(("backtrack", 0, 7, 8, None)))


class TestComparison(unittest.TestCase):
    def test_compare_matches_direct_runs(self):
        puzzle = get_puzzle("Hard")
        results = compare(puzzle, SOLVERS, runs=3)
        self.assertEqual([r.algorithm for r in results], [basic_solver.NAME, optimized_solver.NAME])
        for result, module in zip(results, (basic_solver, optimized_solver)):
            direct = module.solve(puzzle)
            self.assertTrue(result.solved)
            self.assertEqual((result.nodes, result.backtracks), (direct.nodes, direct.backtracks))
            self.assertGreaterEqual(result.time_seconds, 0)

    def test_rows_and_figures_use_measured_values(self):
        results = compare(get_puzzle("Hard"), SOLVERS, runs=1)
        rows = comparison_rows(results)
        self.assertEqual(rows[0]["Nodes explored"], results[0].nodes)
        self.assertEqual(rows[1]["Backtracks"], results[1].backtracks)
        figures = comparison_figures(results)
        self.assertEqual(len(figures), 3)
        self.assertEqual(list(figures[0].data[0].y), [results[0].nodes, results[1].nodes])
        self.assertEqual(list(figures[1].data[0].y), [results[0].backtracks, results[1].backtracks])

    def test_summary_reports_fewer_nodes_on_hard(self):
        summary = comparison_summary(compare(get_puzzle("Hard"), SOLVERS, runs=1))
        self.assertIn("fewer nodes", summary)

    def test_summary_for_unsolvable_puzzle(self):
        summary = comparison_summary(compare(unsolvable_board(), SOLVERS, runs=1))
        self.assertIn("No solution", summary)


class TestStepInterface(unittest.TestCase):
    def start_steps(self, puzzle="Easy", algorithm=optimized_solver.NAME):
        at = load_sample(new_app(), puzzle)
        at.radio(key="algorithm").set_value(algorithm)
        at.button(key="step_btn").click()
        return at.run()

    def test_step_mode_starts_at_step_zero(self):
        at = self.start_steps()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(at.session_state.mode, "steps")
        result = at.session_state.result
        self.assertEqual(len(at.session_state.steps), result.nodes + result.backtracks)
        self.assertEqual(at.session_state.step_index, 0)
        self.assertEqual(len(at.metric), 4)  # statistics still shown

    def test_next_and_previous_buttons(self):
        at = self.start_steps()
        at.button(key="next_btn").click()
        at.run()
        self.assertEqual(at.session_state.step_index, 1)
        at.button(key="prev_btn").click()
        at.run()
        self.assertEqual(at.session_state.step_index, 0)

    def test_jump_size_and_slider_to_final_step(self):
        at = self.start_steps()
        at.selectbox(key="jump_size").select(10)
        at.button(key="next_btn").click()
        at.run()
        self.assertEqual(at.session_state.step_index, 10)
        total = len(at.session_state.steps)
        at.slider(key="step_index").set_value(total)
        at.run()
        self.assertTrue(any("Final step" in m.value for m in at.markdown))

    def test_step_by_step_on_hard_puzzle_with_basic_solver(self):
        at = self.start_steps("Hard", basic_solver.NAME)
        self.assertEqual(len(at.exception), 0)
        total = len(at.session_state.steps)
        at.slider(key="step_index").set_value(total // 2)
        at.run()
        self.assertEqual(len(at.exception), 0)

    def test_fast_solve_from_step_mode_switches_to_result(self):
        at = self.start_steps()
        at.button(key="solve_btn").click()
        at.run()
        self.assertEqual(at.session_state.mode, "result")

    def test_edit_puzzle_from_step_mode(self):
        at = self.start_steps()
        at.button(key="edit_btn").click()
        at.run()
        self.assertEqual(at.session_state.mode, "edit")
        self.assertEqual(at.text_input(key=cell_key(0, 0)).value, "5")

    def test_step_by_step_rejects_invalid_puzzle(self):
        at = new_app()
        at.text_input(key=cell_key(0, 0)).set_value("5")
        at.text_input(key=cell_key(0, 1)).set_value("5")
        at.button(key="step_btn").click()
        at.run()
        self.assertEqual(at.session_state.mode, "edit")
        self.assertGreater(len(at.error), 0)

    def test_already_complete_puzzle_has_no_steps(self):
        solved = optimized_solver.solve(get_puzzle("Easy")).board
        at = new_app()
        for r in range(9):
            for c in range(9):
                at.text_input(key=cell_key(r, c)).set_value(str(solved[r][c]))
        at.button(key="step_btn").click()
        at.run()
        self.assertEqual(at.session_state.mode, "result")


class TestCompareInterface(unittest.TestCase):
    def test_compare_button_shows_table_and_charts(self):
        at = load_sample(new_app(), "Hard")
        at.button(key="compare_btn").click()
        at.run()
        self.assertEqual(len(at.exception), 0)
        results = at.session_state.comparison
        self.assertEqual(len(results), 2)
        self.assertEqual(len(at.dataframe), 1)
        self.assertEqual(len(at.get("plotly_chart")), 3)
        self.assertEqual(results[0].nodes, basic_solver.solve(get_puzzle("Hard")).nodes)

    def test_compare_rejects_invalid_puzzle(self):
        at = new_app()
        at.text_input(key=cell_key(0, 0)).set_value("5")
        at.text_input(key=cell_key(0, 1)).set_value("5")
        at.button(key="compare_btn").click()
        at.run()
        self.assertIsNone(at.session_state.comparison)
        self.assertGreater(len(at.error), 0)

    def test_editing_a_cell_clears_comparison(self):
        at = load_sample(new_app(), "Easy")
        at.button(key="compare_btn").click()
        at.run()
        at.text_input(key=cell_key(0, 2)).set_value("4")
        at.run()
        self.assertIsNone(at.session_state.comparison)


if __name__ == "__main__":
    unittest.main()
