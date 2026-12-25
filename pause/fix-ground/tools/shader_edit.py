"""shader_edit.py ROOT: walk.gdshader of the third round: small tiles in a dark grid with rows of another colour (after the photographs of 浩然廣場, 資電館 and 化工館), slabs with grass between them on paths, pale edges of steps."""
import sys
from pathlib import Path
path = Path(sys.argv[1]) / "godot/shaders/walk.gdshader"; text = Path("C:/Users/enoke/Desktop/Program/GAME/godot/shaders/walk.gdshader").read_text("utf-8")
def swap(old, new):
    global text
    assert text.count(old) == 1, (text.count(old), old[:70]); text = text.replace(old, new)
swap("""// CUSTOM0: style, two lengths of the pattern (for a strip its width and nothing), a number of its own from 0 to 1.
""", """// CUSTOM0: style, two lengths of the pattern (for a strip its width and nothing, for the edge of a step -1), a number of its own from 0 to 1.
""")
swap("""// The outline of a rectangle around the origin""", """// The same for lines that come back every few metres. blur: metres across the pixel, for each direction by itself, so that
// lines which run away from the eye stay sharp where those across them have long become one grey.
vec2 rows(vec2 off, float half_width, float apart, vec2 blur) {
	vec2 near_ = smoothstep(half_width + blur, half_width - blur, abs(off)) * min(vec2(1.0), half_width / blur);
	return mix(near_, vec2(min(2.0 * half_width / apart, 1.0)), smoothstep(0.2, 0.5, blur / apart));
}

// The outline of a rectangle around the origin""")
swap("	bool strip = kind.z == 0.0 && kind.y > 0.0 && style < CARS;\n", "	bool strip = kind.z == 0.0 && kind.y > 0.0 && style < CARS, lip = kind.y < 0.0;\n")
swap("	bool banded = kind.z > 0.5 && style < CARS;\n	bool grown = style == GRANITE && !strip && !banded && fract(seed * 11.0) < 0.6;", "	bool banded = kind.z > 0.5 && style < TILED;\n	bool grown = style == GRANITE && !banded && fract(seed * 11.0) < 0.6;")
swap("""		vec2 slab = vec2(1.2, 0.8), at = UV / slab;
		at.x += 0.5 * mod(floor(at.y), 2.0);
""", """		vec2 slab = strip ? vec2(kind.y * 0.5, 0.55) : vec2(1.2, 0.8), at = UV / slab;  // two beside each other on a path
		at.x += strip ? 0.0 : 0.5 * mod(floor(at.y), 2.0);
""")
swap("""		// Squares have small sandy tiles, paths in parks larger ones, grey and reddish without order.
		float side = strip ? 0.4 : 0.3;
		vec2 number = floor(UV / side) + seed * 40.0, off = (0.5 - abs(fract(UV / side) - 0.5)) * side;
		vec3 tile = strip ? mix(vec3(0.215, 0.208, 0.196), vec3(0.170, 0.142, 0.134), step(0.5, hash(number + 7.0))) : vec3(0.285, 0.238, 0.190);
		colour = mix(picture, vec3(1.0), 0.4) * tile * (0.84 + 0.28 * hash(number));
		colour *= 1.0 - 0.6 * band(min(off.x, off.y), 0.006, grain);
""", """		// Squares have small pink or white tiles, paths in parks larger ones, grey and reddish without order.
		float side = strip ? 0.4 : 0.1875;
		vec2 number = floor(UV / side) + seed * 40.0, off = (0.5 - abs(fract(UV / side) - 0.5)) * side, blur = 0.6 * (abs(gx) + abs(gy)) + 0.001;
		float apart = smoothstep(1.0, 0.3, max(blur.x, blur.y) / side);  // whether one tile can be told from the next
		vec3 tile = strip ? mix(vec3(0.215, 0.208, 0.196), vec3(0.170, 0.142, 0.134), mix(0.5, step(0.5, hash(number + 7.0)), apart)) : seed < 0.5 ? vec3(0.325, 0.315, 0.290) : vec3(0.285, 0.203, 0.144);
		if (kind.z > 0.5) {  // rows of another colour, three tiles wide, between the fields, every second time two of them, and grey where they meet
			float half_ = kind.y > 2.0 ? 1.5 * side : side, back = kind.y * 2.0;
			vec2 at = mod(UV + 0.25 * kind.y, back) - 0.25 * kind.y;
			vec2 belt = max(rows(at - half_, half_, back, blur), rows(at - kind.y - half_, half_, back, blur));
			belt = kind.y > 4.0 ? max(belt, rows(at - 5.0 * half_, half_, back, blur)) : belt;
			vec3 other = int(kind.z) == 1 ? vec3(0.215, 0.092, 0.066) : int(kind.z) == 2 ? vec3(0.125, 0.122, 0.118) : vec3(0.330, 0.318, 0.285);
			tile = mix(mix(tile, other, max(belt.x, belt.y)), int(kind.z) == 3 ? vec3(0.150, 0.143, 0.134) : other, belt.x * belt.y);
		}
		colour = mix(picture, vec3(1.0), 0.4) * tile * mix(1.0, 0.86 + 0.28 * hash(number), apart);
		vec2 joint = rows(off, strip ? 0.006 : 0.007, side, blur);
		colour *= 1.0 - (strip ? 0.6 : 0.8) * (joint.x + joint.y - joint.x * joint.y);
	} else if (lip) {
		colour = picture * GREY * 1.5;
""")
swap("GREY * (style == TILED ? 1.7 : 1.2)}", "GREY * 1.2}")
swap("	colour *= 1.0 - 0.35 * wall;  // splashed with earth\n", "	colour *= 1.0 - (lip ? 0.10 : 0.35) * wall;  // splashed with earth\n")
path.write_text(text, "utf-8", newline="\n"); print("written", path)
