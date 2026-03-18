from pathlib import Path
from datetime import datetime
import shutil

from utils.file_io import save_uploaded_file
from services.notebook_step_runner import execute_step1, execute_step2


STEP1_INPUT_NAME_MAP = {
    "synoptic_tsys": "Synoptic_Tsys.csv",
    "s2_09_3900": "S2_09_3900.csv",
    "synoptic_fiserv": "Synoptic_Fiserv.csv",
    "s1_09_1800": "S1_09_1800.csv",
    "zoho_reports": "Zoho_Reports.xlsx",
    "valor_step1": "Valor_Step1.xlsx",
    "mex": "MEX.xlsx",
    "wireless_report": "Wireless Report - New (IRIS).xlsx",
}

STEP2_INPUT_NAME_MAP = {
    "monthly_min_with_step1": "Monthly min and annual PCI with Step1 Output.xlsx",
    "residuals_valor_step1": "Residuals - Valor Step 1.xlsx",
}


def _ensure_runs_dir(base_dir):
    runs_dir = Path(base_dir) / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    return runs_dir


def run_step1_pipeline(uploaded_files, month, year, base_dir="."):
    runs_dir = _ensure_runs_dir(base_dir)
    run_dir = runs_dir / f"step1_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=True)

    for key, target_name in STEP1_INPUT_NAME_MAP.items():
        uploaded = uploaded_files[key]
        save_uploaded_file(uploaded, run_dir / target_name)

    output_paths = execute_step1(run_dir=run_dir, month=month, year=year)
    return output_paths


def run_step2_pipeline(uploaded_files, base_dir="."):
    runs_dir = _ensure_runs_dir(base_dir)

    step1_dirs = sorted(
        [p for p in runs_dir.glob("step1_*") if p.is_dir()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    if not step1_dirs:
        raise RuntimeError("Step 2 requires a completed Step 1 run first. No Step 1 run folder was found.")

    latest_step1_dir = step1_dirs[0]

    run_dir = runs_dir / f"step2_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=True)

    for src in latest_step1_dir.iterdir():
        if src.is_file():
            shutil.copy2(src, run_dir / src.name)

    for key, target_name in STEP2_INPUT_NAME_MAP.items():
        uploaded = uploaded_files[key]
        save_uploaded_file(uploaded, run_dir / target_name)

    output_paths = execute_step2(run_dir=run_dir)
    return output_paths
"""from __future__ import annotations
from datetime import datetime
from pathlib import Path
from typing import Dict
from utils.file_io import save_uploaded_file
from services.notebook_step_runner import execute_step1, execute_step2

STEP1_INPUT_NAME_MAP = {
    "synoptic_tsys": "Synoptic_Tsys.csv",
    "s2_09_3900": "S2_09_3900.csv",
    "synoptic_fiserv": "Synoptic_Fiserv.csv",
    "s1_09_1800": "S1_09_1800.csv",
    "zoho_reports": "Zoho_Reports.xlsx",
    "valor_step1": "Valor_Step1.xlsx",
    "mex": "MEX.xlsx",
    "wireless_report": "Wireless Report - New (IRIS).xlsx",
}
STEP2_INPUT_NAME_MAP = {
    "monthly_min_with_step1": "Monthly min and annual PCI with Step1 Output.xlsx",
    "residuals_valor_step1": "Residuals - Valor Step 1.xlsx",
}

def _new_run_dir(base_dir: Path, prefix: str) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = base_dir / f"{prefix}_{stamp}"
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir

def run_step1_pipeline(uploaded_files, month: str, year: int, base_dir: Path) -> Dict[str, Path]:
    run_dir = _new_run_dir(base_dir, "step1")
    #save_uploaded_files(uploaded_files, run_dir, STEP1_INPUT_NAME_MAP)
    for key, target_name in STEP1_INPUT_NAME_MAP.items():
        uploaded = uploaded_files[key]
        save_uploaded_file(uploaded, run_dir / target_name)
    output_paths = execute_step1(run_dir=run_dir, month=month, year=year)
    renamed = {}
    for path in output_paths:
        ui_name = "MEX_Output_with_ASF.xlsx" if path.name == "MEX_and_ASF_Output.xlsx" else path.name
        renamed[ui_name] = path
    return renamed

'''def run_step2_pipeline(uploaded_files, base_dir: Path) -> Dict[str, Path]:
    run_dir = _new_run_dir(base_dir, "step2")
    save_uploaded_files(uploaded_files, run_dir, STEP2_INPUT_NAME_MAP)
    output_paths = execute_step2(run_dir=run_dir)
    return {path.name: path for path in output_paths}'''
from pathlib import Path
from datetime import datetime
import shutil

from utils.file_io import save_uploaded_file
from services.notebook_step_runner import execute_step1, execute_step2


STEP1_INPUT_NAME_MAP = {
    "synoptic_tsys": "Synoptic_Tsys.csv",
    "s2_09_3900": "S2_09_3900.csv",
    "synoptic_fiserv": "Synoptic_Fiserv.csv",
    "s1_09_1800": "S1_09_1800.csv",
    "zoho_reports": "Zoho_Reports.xlsx",
    "valor_step1": "Valor_Step1.xlsx",
    "mex": "MEX.xlsx",
    "wireless_report": "Wireless Report - New (IRIS).xlsx",
}

STEP2_INPUT_NAME_MAP = {
    "monthly_min_with_step1": "Monthly min and annual PCI with Step1 Output.xlsx",
    "residuals_valor_step1": "Residuals - Valor Step 1.xlsx",
}


def _ensure_runs_dir(base_dir):
    runs_dir = Path(base_dir) / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    return runs_dir


def run_step1_pipeline(uploaded_files, month, year, base_dir="."):
    runs_dir = _ensure_runs_dir(base_dir)
    run_dir = runs_dir / f"step1_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=True)

    for key, target_name in STEP1_INPUT_NAME_MAP.items():
        uploaded = uploaded_files[key]
        #save_uploaded_file(uploaded, run_dir / target_name)
        for key, target_name in STEP1_INPUT_NAME_MAP.items():
            uploaded = uploaded_files[key]
            save_uploaded_file(uploaded, run_dir / target_name)

    output_paths = execute_step1(run_dir=run_dir, month=month, year=year)
    return output_paths


def run_step2_pipeline(uploaded_files, base_dir="."):
    runs_dir = _ensure_runs_dir(base_dir)

    # find latest Step 1 run folder
    step1_dirs = sorted(
        [p for p in runs_dir.glob("step1_*") if p.is_dir()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    if not step1_dirs:
        raise RuntimeError("Step 2 requires a completed Step 1 run first. No Step 1 run folder was found.")

    latest_step1_dir = step1_dirs[0]

    run_dir = runs_dir / f"step2_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=True)

    # copy everything from latest Step 1 run into Step 2 run folder
    for src in latest_step1_dir.iterdir():
        if src.is_file():
            shutil.copy2(src, run_dir / src.name)

    # save Step 2 uploads into Step 2 run folder
    for key, target_name in STEP2_INPUT_NAME_MAP.items():
        uploaded = uploaded_files[key]
        #save_uploaded_file(uploaded, run_dir / target_name)
        for key, target_name in STEP1_INPUT_NAME_MAP.items():
            uploaded = uploaded_files[key]
            save_uploaded_file(uploaded, run_dir / target_name)

    output_paths = execute_step2(run_dir=run_dir)
    return output_paths"""
