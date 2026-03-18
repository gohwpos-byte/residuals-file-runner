
from pathlib import Path
from services.notebook_bridge import run_step2_pipeline

def run_step2_controller(uploaded_files):
    base_dir = Path("runs"); base_dir.mkdir(exist_ok=True)
    return run_step2_pipeline(uploaded_files, base_dir=base_dir)
