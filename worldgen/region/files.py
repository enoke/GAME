"""The file of one square: a short directory, then packed arrays that the game reads without converting them."""

from __future__ import annotations

import json
import struct
import zlib
from pathlib import Path

import numpy as np


def write(path: Path, sections: dict, about: dict) -> int:
    """sections: name -> array or bytes. Bytes are taken as already packed (pictures)."""
    directory, bodies, at, known = {}, [], 0, {}
    for name, content in sections.items():
        raw = content if isinstance(content, bytes) else np.ascontiguousarray(content).tobytes()
        if raw in known:  # the same again, as the walls of two equal storeys
            directory[name] = directory[known[raw]]
            continue
        known[raw] = name
        body = raw if isinstance(content, bytes) else zlib.compress(raw, 6)
        if len(body) >= len(raw):  # equal lengths tell the reader that nothing was packed
            body = raw
        directory[name] = [at, len(body), len(raw)]
        bodies.append(body)
        at += len(body)
    head = json.dumps(about | {"sections": directory}, ensure_ascii=False, separators=(",", ":")).encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    with open(partial, "wb") as handle:
        handle.write(struct.pack("<I", len(head)) + head)
        handle.writelines(bodies)
    partial.replace(path)
    return at


def read(path: Path, wanted=lambda name: True) -> tuple[dict, dict[str, bytes]]:
    """The directory, and the sections whose name is wanted."""
    with open(path, "rb") as handle:
        size = struct.unpack("<I", handle.read(4))[0]
        about, result = json.loads(handle.read(size)), {}
        for name, (at, length, raw) in about["sections"].items():
            if wanted(name):
                handle.seek(4 + size + at)
                body = handle.read(length)
                result[name] = body if length == raw else zlib.decompress(body)
    return about, result
