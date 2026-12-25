"""bake.py: the trees again with the changed shapes, the pictures of leaves and bark kept."""
import sys; sys.path.insert(0,"."); sys.stdout.reconfigure(encoding="utf-8",line_buffering=True)
from pathlib import Path
from worldgen import plants
if __name__=="__main__":
    plants.GODOT=Path("C:/Users/enoke/Desktop/Program/GAME/tools/godot/Godot_v4.8-stable_win64_console.exe"); plants.install(pictures=False)
