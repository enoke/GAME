"""squares.py REGION COLUMN,ROW ...: builds only these squares of a region again, to see what changed rules do to them.

A square covers 2048 m; the one at (column, row) reaches from x = column * 2048, y = row * 2048 (y north, z in the game is -y).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from worldgen.region import build

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    region, *chosen = sys.argv[1:]
    build.build(region, ["新竹市", "新竹縣"] if region == "新竹" else [region], squares=[tuple(int(v) for v in c.split(",")) for c in chosen], log=lambda text: print(text, flush=True))
