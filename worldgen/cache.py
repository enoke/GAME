from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from .config import CACHE_DIR, CACHE_LIMIT_BYTES

keep_arrays = True  # switched off while a region is built, whose squares are used once and would fill the disk


def path_for(kind: str, key: object, suffix: str) -> Path:
    digest = hashlib.sha256(json.dumps(key, sort_keys=True, default=str).encode()).hexdigest()[:20]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{kind}_{digest}{suffix}"


def array(kind: str, key: object, build):
    if not keep_arrays:
        return build()
    path = path_for(kind, key, ".npy")
    if path.exists():
        path.touch()
        return np.load(path)
    result = build()
    partial = path.with_name(path.name + ".partial")
    with open(partial, "wb") as handle:
        np.save(handle, result)
    partial.replace(path)
    return result


def document(kind: str, key: object, build):
    path = path_for(kind, key, ".json")
    if path.exists():
        path.touch()
        return json.loads(path.read_text("utf-8"))
    result = build()
    path.write_text(json.dumps(result, ensure_ascii=False), "utf-8")
    return result


def prune(limit: int = CACHE_LIMIT_BYTES, folder: Path = CACHE_DIR) -> int:
    """Drop the least recently used files until the cache fits. Returns bytes freed.

    Grids of heights and colours go first and then pictures. Answers of map and photo servers are small, and those servers are often busy.
    """
    rank = {".npy": 0, ".jpg": 1}
    files = sorted((p for p in folder.glob("*") if p.is_file()), key=lambda p: (rank.get(p.suffix, 2), p.stat().st_mtime))
    total, freed = sum(p.stat().st_size for p in files), 0
    for path in files:
        if total - freed <= limit:
            break
        freed += path.stat().st_size
        path.unlink()
    return freed
