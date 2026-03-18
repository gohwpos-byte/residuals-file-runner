
from pathlib import Path
from services.notebook_bridge import run_step1_pipeline

def run_step1_controller(uploaded_files, month: str, year: int):
    base_dir = Path("runs"); base_dir.mkdir(exist_ok=True)
    return run_step1_pipeline(uploaded_files, month, year, base_dir=base_dir)
