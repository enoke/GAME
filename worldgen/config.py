from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = ROOT / "data" / "cache"
SCENES_DIR = ROOT / "data" / "scenes"
MAPS_DIR = ROOT / "data" / "maps"
CACHE_LIMIT_BYTES = 3 * 1024**3

# Sent to public services, so it must not identify the user.
USER_AGENT = "worldgen-scenery/0.1 (generic client)"

# Walkable terrain: 2048 x 2048 vertices, 2 m apart (about 4 km).
NEAR_SIZE = 2048
NEAR_SPACING = 2.0
# Backdrop: 1025 x 1025 vertices, 60 m apart (30 km in every direction).
FAR_SIZE = 1025
FAR_SPACING = 60.0
# The outer edge of the near terrain fades into the backdrop over this distance.
BLEND_WIDTH = 160.0
