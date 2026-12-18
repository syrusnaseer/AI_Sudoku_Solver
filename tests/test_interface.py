"""Interface tests (Streamlit AppTest runs the real app headlessly).
Run from the project root: python -m unittest discover -s tests -t ."""

import logging
import os
import unittest

from streamlit.testing.v1 import AppTest

from algorithms import basic_solver, optimized_solver
from components.sudoku_grid import board_html, cell_key, cell_text, parse_cell
from data.puzzles import copy_board, empty_board, get_puzzle
from logic.validation import validate_board

logging.getLogger("streamlit").setLevel(logging.ERROR)  # hide harmless "bare mode" warnings
for _name in list(logging.root.manager.loggerDict):
    if _name.startswith("streamlit"):
        logging.getLogger(_name).setLevel(logging.ERROR)

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


def new_app():
    return AppTest.from_file(APP_PATH, default_timeout=30).run()


def grid_values(at):
    return [[at.text_input(key=cell_key(r, c)).value for c in range(9)] for r in range(9)]


def type_cells(at, cells):
    """cells: {(row, col): text}"""
    for (r, c), text in cells.items():
        at.text_input(key=cell_key(r, c)).set_value(text)
    return at


def load_sample(at, name):
    at.selectbox(key="sample_choice").select(name)
    at.button(key="load_btn").click()
    return at.run()


def unsolvable_cells():
    """Valid but unsolvable: (0,7) and (0,8) would both need an 8."""
    cells = {(0, c): str(v) for c, v in enumerate([1, 2, 3, 4, 5, 6, 7])}
    cells[(3, 7)] = "9"
    cells[(6, 8)] = "9"
    return cells


class TestHelpers(unittest.TestCase):
    def test_parse_cell(self):
        for text in ("", " ", "0", "."):
            self.assertEqual(parse_cell(text), 0)
        self.assertEqual(parse_cell("7"), 7)
        self.assertEqual(parse_cell(" 3 "), 3)
        for bad in ("x", "10", "²", "-"):
            self.assertEqual(parse_cell(bad), bad.strip())  # passed on unchanged for validation

    def test_cell_text(self):
        self.assertEqual(cell_text(0), "")
        self.assertEqual(cell_text(9), "9")

    def test_board_html_marks_original_and_ai_numbers(self):
        puzzle = get_puzzle("Easy")
        solved = optimized_solver.solve(puzzle).board
        given = {(r, c) for r in range(9) for c in range(9) if puzzle[r][c] != 0}
        html = board_html(solved, given)
        self.assertEqual(html.count('class="sd-cell'), 81)
        self.assertEqual(html.count("sd-given"), len(given))
        self.assertEqual(html.count("sd-ai"), 81 - len(given))


class TestApp(unittest.TestCase):
    def test_app_starts_with_empty_grid(self):
        at = new_app()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(len(at.text_input), 81)
        self.assertEqual(grid_values(at), [[""] * 9 for _ in range(9)])
        self.assertEqual(at.session_state.mode, "edit")

    def test_load_sample_fills_grid(self):
        at = load_sample(new_app(), "Hard")
        expected = [[cell_text(v) for v in row] for row in get_puzzle("Hard")]
        self.assertEqual(grid_values(at), expected)

    def test_fast_solve_with_basic_solver(self):
        at = load_sample(new_app(), "Easy")
        at.radio(key="algorithm").set_value(basic_solver.NAME)
        at.button(key="solve_btn").click()
        at.run()
        result = at.session_state.result
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(at.session_state.mode, "result")
        self.assertTrue(result.solved)
        self.assertEqual(result.algorithm, basic_solver.NAME)
        self.assertEqual(result.nodes, basic_solver.solve(get_puzzle("Easy")).nodes)
        self.assertEqual(validate_board(result.board), [])
        self.assertEqual(len(at.metric), 4)

    def test_resolve_with_optimized_solver_from_result_screen(self):
        at = load_sample(new_app(), "Hard")
        at.radio(key="algorithm").set_value(basic_solver.NAME)
        at.button(key="solve_btn").click()
        at.run()
        at.radio(key="algorithm").set_value(optimized_solver.NAME)
        at.button(key="solve_btn").click()
        at.run()
        result = at.session_state.result
        self.assertEqual(result.algorithm, optimized_solver.NAME)
        self.assertEqual(result.nodes, optimized_solver.solve(get_puzzle("Hard")).nodes)
        self.assertEqual(at.session_state.mode, "result")

    def test_edit_puzzle_restores_original_numbers(self):
        at = load_sample(new_app(), "Medium")
        at.button(key="solve_btn").click()
        at.run()
        at.button(key="edit_btn").click()
        at.run()
        self.assertEqual(at.session_state.mode, "edit")
        expected = [[cell_text(v) for v in row] for row in get_puzzle("Medium")]
        self.assertEqual(grid_values(at), expected)

    def test_reset_clears_grid_and_results(self):
        at = load_sample(new_app(), "Easy")
        at.button(key="solve_btn").click()
        at.run()
        at.button(key="reset_btn").click()
        at.run()
        self.assertEqual(at.session_state.mode, "edit")
        self.assertIsNone(at.session_state.result)
        self.assertEqual(grid_values(at), [[""] * 9 for _ in range(9)])

    def test_empty_grid_can_be_solved(self):
        at = new_app()
        at.button(key="solve_btn").click()
        at.run()
        self.assertTrue(at.session_state.result.solved)


class TestAppValidation(unittest.TestCase):
    def test_valid_puzzle_message(self):
        at = load_sample(new_app(), "Easy")
        at.button(key="validate_btn").click()
        at.run()
        self.assertTrue(any("valid" in s.value for s in at.success))
        self.assertEqual(len(at.error), 0)

    def test_duplicate_is_reported(self):
        at = type_cells(new_app(), {(0, 0): "5", (0, 1): "5"})
        at.button(key="validate_btn").click()
        at.run()
        self.assertTrue(any("Row 1 has duplicate number 5." in e.value for e in at.error))

    def test_invalid_character_is_reported(self):
        at = type_cells(new_app(), {(2, 3): "x"})
        at.button(key="validate_btn").click()
        at.run()
        self.assertTrue(any("invalid value" in e.value for e in at.error))

    def test_solving_invalid_puzzle_shows_error_and_stays_in_edit_mode(self):
        at = type_cells(new_app(), {(0, 0): "5", (0, 1): "5"})
        at.button(key="solve_btn").click()
        at.run()
        self.assertEqual(at.session_state.mode, "edit")
        self.assertIsNone(at.session_state.result)
        self.assertGreater(len(at.error), 0)

    def test_conflicting_cells_get_red_highlight(self):
        clean = new_app()
        self.assertFalse(any("#fecaca" in m.value for m in clean.markdown))
        at = type_cells(new_app(), {(0, 0): "5", (0, 1): "5"})
        at.run()
        self.assertTrue(any("#fecaca" in m.value for m in at.markdown))

    def test_unsolvable_puzzle_shows_warning(self):
        at = type_cells(new_app(), unsolvable_cells())
        at.button(key="solve_btn").click()
        at.run()
        self.assertEqual(at.session_state.mode, "edit")
        self.assertGreater(len(at.warning), 0)
        self.assertFalse(at.session_state.result.solved)


if __name__ == "__main__":
    unittest.main()
