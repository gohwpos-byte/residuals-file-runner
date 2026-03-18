from pathlib import Path
import os
import pandas as pd

from services import notebook_cell_bank as bank


def _run_cells(cell_ids, env):
    for idx in cell_ids:
        try:
            code = bank.CELLS[idx]
            exec(compile(code, f"cell_{idx}", "exec"), env, env)
        except Exception as e:
            raise RuntimeError(f"Notebook cell {idx} failed: {e}") from e


def _collect_changed_outputs(run_dir, before_state):
    outputs = [
        p for p in run_dir.iterdir()
        if p.is_file()
        and p.suffix.lower() in (".csv", ".xlsx")
        and (
            p.name not in before_state
            or p.stat().st_mtime > before_state[p.name]
        )
    ]

    if not outputs:
        raise RuntimeError(f"No new output files were created in {run_dir}")

    return sorted(outputs, key=lambda p: p.name.lower())


def execute_step1(run_dir, month, year):
    run_dir = Path(run_dir).resolve()

    env = {
        "__name__": "__main__",
        "__file__": str(run_dir),
        "pd": pd,
    }

    original_cwd = Path.cwd()

    try:
        os.chdir(run_dir)

        env["selected_month"] = month
        env["selected_year"] = year

        step1_cells = [
            1, 3, 4, 5,
            8,
            11, 12, 13, 14, 19, 21,
            27, 29, 31,
            36, 41, 42, 44,
            49, 50, 54, 55, 57,
            121, 122, 123
        ]

        before_state = {
            p.name: p.stat().st_mtime
            for p in run_dir.iterdir()
            if p.is_file()
        }

        _run_cells(step1_cells, env)

        return _collect_changed_outputs(run_dir, before_state)

    finally:
        os.chdir(original_cwd)


def execute_step2(run_dir):
    run_dir = Path(run_dir).resolve()

    env = {
        "__name__": "__main__",
        "__file__": str(run_dir),
        "pd": pd,
    }

    original_cwd = Path.cwd()

    try:
        os.chdir(run_dir)

        # Rebuild required notebook state from Step 1 source + outputs,
        # then run only the Step 2-specific cells.
        bootstrap_cells = [
            1, 3, 4, 5,
            8,
            11, 12, 13, 14, 19, 21,
            27, 29, 31,
            36, 41, 42, 44,
            49, 50, 54, 55, 57,
            121, 122, 123
        ]

        # Step 2-specific cells:
        # 95,97,98 => Monthly Min.xlsx path
        # 67,68,69,70,85,86,112 => Valor_Final.xlsx path
        final_step2_cells = [
            95, 97, 98,
            67, 68, 69, 70,
            85, 86,
            71
        ]
        

        before_state = {
            p.name: p.stat().st_mtime
            for p in run_dir.iterdir()
            if p.is_file()
        }

        _run_cells(bootstrap_cells + final_step2_cells, env)

        # collect only files created/modified during this run
        changed_outputs = [
            p for p in run_dir.iterdir()
            if p.is_file()
            and p.suffix.lower() in (".csv", ".xlsx")
            and (
                p.name not in before_state
                or p.stat().st_mtime > before_state[p.name]
            )
        ]

        # show only final Step 2 deliverables
        final_outputs = [
            p for p in changed_outputs
            if p.name.lower() in ("monthly min.xlsx", "valor_final.xlsx")
        ]

        if not final_outputs:
            available = sorted([p.name for p in changed_outputs])
            raise RuntimeError(
                "Step 2 finished, but final outputs were not found. "
                f"Changed files in this run: {available}"
            )

        return sorted(final_outputs, key=lambda p: p.name.lower())

    finally:
        os.chdir(original_cwd)
"""from __future__ import annotations
from pathlib import Path
import traceback
import pandas as pd
import numpy as np
import calendar
from pandas.tseries.offsets import MonthEnd, DateOffset
from openpyxl import load_workbook

def _selected_month_year(month: str, year: int) -> pd.Timestamp:
    month_list = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    month_number = month_list.index(month) + 1
    last_day = calendar.monthrange(year, month_number)[1]
    return pd.Timestamp(f"{year}-{month_number:02d}-{last_day}")

def _run_cells(cell_numbers: list[int], env: dict):
    from services import notebook_cell_bank as bank
    for idx in cell_numbers:
        code = bank.CELLS[idx]
        if code.strip():
            exec(compile(code, f"cell_{idx}", "exec"), env, env)
    return env

from pathlib import Path
import os

from services import notebook_cell_bank as bank


def _run_cells(cell_ids, env):
    for idx in cell_ids:
        code = bank.CELLS[idx]
    for idx in cell_ids:
        code = bank.CELLS[idx]


from pathlib import Path
import os
import pandas as pd

from services import notebook_cell_bank as bank


def _run_cells(cell_ids, env):
    for idx in cell_ids:
        try:
            code = bank.CELLS[idx]
            exec(compile(code, f"cell_{idx}", "exec"), env, env)
        except Exception as e:
            raise RuntimeError(f"Notebook cell {idx} failed: {e}") from e


def execute_step1(run_dir, month, year):
    run_dir = Path(run_dir).resolve()

    env = {
        "__name__": "__main__",
        "__file__": str(run_dir),
        "pd": pd,
    }

    original_cwd = Path.cwd()

    try:
        os.chdir(run_dir)

        env["selected_month"] = month
        env["selected_year"] = year

        step1_cells = [
            1, 3, 4, 5,
            8,
            11, 12, 13, 14, 19, 21,
            27, 29, 31,
            36, 41, 42, 44,
            49, 50, 54, 55, 57,
            121, 122, 123
        ]

        # snapshot files before notebook runs
        before_state = {
            p.name: p.stat().st_mtime
            for p in run_dir.iterdir()
            if p.is_file()
        }

        _run_cells(step1_cells, env)

        # collect only files newly created or modified by this run
        outputs = [
            p for p in run_dir.iterdir()
            if p.is_file()
            and p.suffix.lower() in (".csv", ".xlsx")
            and (
                p.name not in before_state
                or p.stat().st_mtime > before_state[p.name]
            )
        ]

        if not outputs:
            raise RuntimeError(
                f"Step 1 finished but no new output files were created in {run_dir}"
            )

        return sorted(outputs, key=lambda p: p.name.lower())

    finally:
        os.chdir(original_cwd)

def execute_step2(run_dir):
    run_dir = Path(run_dir).resolve()

    env = {
        "__name__": "__main__",
        "__file__": str(run_dir),
        "pd": pd,
    }

    original_cwd = Path.cwd()

    try:
        os.chdir(run_dir)

        bootstrap_cells = [
            1, 3, 4, 5,
            8,
            11, 12, 13, 14, 19, 21,
            27, 29, 31,
            36, 41, 42, 44,
            49, 50, 54, 55, 57,
            121, 122, 123
        ]

        final_step2_cells = [
            67, 68, 69, 70, 85, 86, 112
        ]

        before_state = {
            p.name: p.stat().st_mtime
            for p in run_dir.iterdir()
            if p.is_file()
        }

        _run_cells(bootstrap_cells + final_step2_cells, env)

        outputs = [
            p for p in run_dir.iterdir()
            if p.is_file()
            and p.suffix.lower() in (".csv", ".xlsx")
            and (
                p.name not in before_state
                or p.stat().st_mtime > before_state[p.name]
            )
        ]

        if not outputs:
            raise RuntimeError(f"Step 2 finished but no new output files were created in {run_dir}")

        return sorted(outputs, key=lambda p: p.name.lower())

    finally:
        os.chdir(original_cwd)"""
