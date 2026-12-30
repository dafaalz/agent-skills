from pathlib import Path
from typing import Iterable


def merge_chunks(chunks: Iterable[bytes], out_path: str | Path) -> Path:
    dest = Path(out_path)
    part = dest.with_suffix(dest.suffix + ".part")
    try:
        with part.open("wb") as fh:
            for chunk in chunks:
                fh.write(chunk)
        part.replace(dest)
    except Exception:
        return part
    return dest


def resume_chunks(existing_part: str | Path, remaining_chunks: Iterable[bytes], out_path: str | Path) -> Path:
    part = Path(existing_part)
    dest = Path(out_path)
    try:
        with part.open("ab") as fh:
            for chunk in remaining_chunks:
                fh.write(chunk)
        part.replace(dest)
    except Exception:
        return part
    return dest
