
"""from pathlib import Path
from typing import Dict

def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path

def save_uploaded_files(uploaded_files: Dict[str, object], run_dir: Path, name_map: Dict[str, str]) -> Dict[str, Path]:
    saved = {}
    ensure_dir(run_dir)
    for key, uploaded in uploaded_files.items():
        target_name = name_map.get(key, uploaded.name)
        target = run_dir / target_name
        with open(target, "wb") as f:
            f.write(uploaded.getbuffer())
        saved[key] = target
    return saved"""

from pathlib import Path
import shutil
import zipfile
import io


def save_uploaded_file(uploaded_file, destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    with open(destination, "wb") as f:
        f.write(uploaded_file.getbuffer())

    return destination


def copy_file(src, dst):
    src = Path(src)
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return dst


def make_zip_from_paths(paths):
    memory = io.BytesIO()

    with zipfile.ZipFile(memory, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in paths:
            path = Path(path)
            if path.exists() and path.is_file():
                zf.write(path, arcname=path.name)

    memory.seek(0)
    return memory.getvalue()