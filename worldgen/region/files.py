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


def read(path: Path) -> tuple[dict, dict[str, bytes]]:
    data = path.read_bytes()
    size = struct.unpack_from("<I", data)[0]
    about = json.loads(data[4:4 + size])
    start, result = 4 + size, {}
    for name, (at, length, raw) in about["sections"].items():
        body = data[start + at:start + at + length]
        result[name] = body if length == raw else zlib.decompress(body)
    return about, result
