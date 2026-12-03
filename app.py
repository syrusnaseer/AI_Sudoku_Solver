"""AI Sudoku Solver - Streamlit entry point.

Phase 1: placeholder page that confirms the project structure and sample
puzzles load correctly. The real dashboard is built in Phase 5.
"""

import streamlit as st

from data.puzzles import PUZZLES, get_puzzle

st.set_page_config(page_title="AI Sudoku Solver", layout="wide")
st.title("AI Sudoku Solver")
st.caption("Classical AI: CSP, Backtracking, MRV and Forward Checking")

name = st.selectbox("Sample puzzle", list(PUZZLES.keys()))
board = get_puzzle(name)
st.table(board)
