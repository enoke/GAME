"""colour.py ROOT [check|apply]: leaves as blue-green as on 330 photographs (blue against green 0.47 to 0.66, ours had 0.35), and brighter where they get the light. After season.py."""
import sys; from pathlib import Path
R = Path(sys.argv[1])
PATCH = {
"godot/scripts/trees.gd": [('0.78 - hue * 0.47)', '0.92 - hue * 0.28)')],
"godot/shaders/plant_far.gdshader": [('0.78 - hue * 0.47)', '0.92 - hue * 0.28)')],
"godot/shaders/plant.gdshader": [('''		if (!fine) {  // no shadows of single twigs any more''', '''		ALBEDO *= mix(0.92, 1.32, smoothstep(0.55, 1.0, COLOR.g));
		if (!fine) {  // no shadows of single twigs any more''')],
}
if __name__ == "__main__":
    for name, pairs in PATCH.items():
        text = (R / name).read_bytes().decode("utf-8"); crlf = "\r\n" in text; text = text.replace("\r\n", "\n")
        for old, new in pairs:
            assert text.count(old) == 1, (name, text.count(old), old[:90]); text = text.replace(old, new)
        if "apply" in sys.argv: (R / name).write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
    print("fits", list(PATCH))
