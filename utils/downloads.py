
import io, zipfile
from pathlib import Path

def zip_bytes_from_outputs(outputs: dict[str, Path]) -> bytes:
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, path in outputs.items():
            zf.write(path, arcname=name)
    mem.seek(0)
    return mem.getvalue()
