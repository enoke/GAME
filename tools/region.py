"""python -X utf8 tools/region.py 新竹 新竹市 新竹縣 --only 新竹市: the region command, for runs in the background."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from worldgen.cli import main

if __name__ == "__main__":
    sys.argv.insert(1, "region")
    sys.stdout.reconfigure(line_buffering=True)
    main()
