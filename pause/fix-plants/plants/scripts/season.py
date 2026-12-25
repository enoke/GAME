"""season.py [check|draft|apply]: leaves turn and fall with the month, and ivy climbs some trunks. draft: into S/r3 only; apply: into the project (after its library is baked with the two new pictures)."""
import sys; from pathlib import Path
R = Path("C:/Users/enoke/Desktop/Program/GAME"); S = Path(__file__).parent
PATCH = {
"worldgen/plants/leaves.py": [
 ('''}
LATER = ("mat",)''', '''    "bare": Spray(Leaf(0.007, 0.30, (0.070, 0.045, 0.034), stalk=0.0, gloss=0.3, needle=True), 0.60, 15, 0.035, angle=46, reach=0.55, taper=0.45, lean=22, plane=0.8, start=0.10, wood=(0.105, 0.086, 0.070), thick=0.0032),  # any tree in winter
}
LATER = ("mat", "bare")'''),
],
"worldgen/plants/__init__.py": [
 ('\n\ndef install(', '''

# How leaves turn before they fall, against their green, and how cold the coldest month has to be for that.
AUTUMN = {"sweetgum": (4.2, 0.85, 0.7, 99), "cherry": (3.7, 1.05, 0.9, 99), "cypress": (2.5, 0.72, 0.8, 99), "larch": (4.4, 1.8, 0.9, 99), "birch": (5.0, 2.2, 0.9, 99), "linden": (4.6, 2.0, 0.9, 99), "broadleaf": (3.4, 1.25, 0.9, 3), "shrub": (2.6, 1.1, 0.9, -3)}


def install('''),
 ('"tuft": kind.form == "tuft", "models": []}', '"tuft": kind.form == "tuft", "models": [],\n                     "leaf": [leaves.LAYERS.index(n) for n in (kind.leaf, kind.leaf + "+") if n in leaves.LAYERS], "autumn": AUTUMN.get(kind.leaf)}'),
 ('"leaves": leaves.LAYERS,', '"leaves": leaves.LAYERS, "bare": leaves.LAYERS.index("bare"),'),
],
"godot/scripts/plant_library.gd": [
 ('@export var kinds: Array = []\n', '@export var kinds: Array = []\n@export var bare := -1  # picture of a twig in winter, the one of a bough follows\n'),
 ('\tkinds = listing.kinds\n', '\tkinds = listing.kinds\n\tbare = int(listing.get("bare", -1))\n'),
],
"godot/scripts/trees.gd": [
 ('var _sorting := -1\n', 'var _month := Vector2(6, 0)  # after midwinter, latitude\nvar _season := Vector3(0, 1, 0)  # how far leaves have turned, how many are left, how many are new\nvar _autumn: PackedVector4Array = []  # by kind: colour against the green, 1 for those that fall\nvar _sorting := -1\n'),
 ('''		push_warning("No plants. Run python -m worldgen plants")
''', '''		push_warning("No plants. Run python -m worldgen plants")
	add_to_group("night")  # hears of the month from daylight.gd
'''),
 ('''	material.set_shader_parameter("trees", list)
''', '''	if _tiles.is_empty():
		_dress(corner.y)
	material.set_shader_parameter("season", _season)
	material.set_shader_parameter("autumn", _autumn)
	material.set_shader_parameter("trees", list)
'''),
 ('''

static func _spans() -> void:
''', '''

## Which leaves have turned or fallen in this month. after_winter counts from January, in the south from July.
func set_month(after_winter: int, latitude: float) -> void:
	if _month != Vector2(after_winter, latitude) and _library != null:
		_month = Vector2(after_winter, latitude)
		if not _tiles.is_empty():
			_dress(_tiles.values()[0].corner.y)
			for tile: Dictionary in _tiles.values():
				tile.material.set_shader_parameter("season", _season)
				tile.material.set_shader_parameter("autumn", _autumn)


## Works that out from the temperatures of the year. ground: metres above the sea.
func _dress(ground: float) -> void:
	var at := func(table: Array) -> float:
		for i in range(1, table.size()):
			if _month.y <= table[i].x:
				return remap(_month.y, table[i - 1].x, table[i].x, table[i - 1].y, table[i].y)
		return table[-1].y
	var mean: float = at.call(MEAN) - 0.0055 * maxf(ground, 0.0)
	var swing: float = at.call(SWING)
	var now := mean - swing * cos((_month.x - 0.2) / 12.0 * TAU)
	var bare := maxf(5.0, mean - 6.0)
	if _month.x > 6.0:
		var turn := maxf(minf(11.0, 0.72 * (mean + swing)), mean - 3.0)
		_season = Vector3(1.0 - smoothstep(turn - 1.0, turn + 2.0, now), smoothstep(bare - 1.0, bare + 2.5, now), 0.0)
	else:
		var out := smoothstep(bare - 0.5, bare + 2.5, now)
		_season = Vector3(0.0, out, 4.0 * out * (1.0 - out))
	_autumn.resize(48)
	_autumn.fill(Vector4(1, 1, 1, 0))
	var pictures := PackedVector4Array()
	pictures.resize(64)
	pictures.fill(Vector4(1, 1, 1, 0))
	for k in _library.kinds.size():
		var turned: Variant = _library.kinds[k].get("autumn")
		if turned != null and mean - swing < turned[3] and _library.bare >= 0:
			_autumn[k] = Vector4(turned[0], turned[1], turned[2], 1)
			for picture: float in _library.kinds[k].leaf:
				pictures[int(picture)] = _autumn[k]
	_make_materials()
	for material in _materials:
		material.set_shader_parameter("season", _season)
		material.set_shader_parameter("autumn", pictures)
		material.set_shader_parameter("bare", float(_library.bare))


static func _spans() -> void:
'''),
 ('const PLOTS := 1024', 'const MEAN := [Vector2(0, 27), Vector2(15, 27), Vector2(25, 22.5), Vector2(35, 15.5), Vector2(45, 11), Vector2(55, 7), Vector2(63, 4), Vector2(70, -7), Vector2(90, -18)]  # temperature of the year at the sea by latitude, as in planting.py\nconst SWING := [Vector2(0, 1), Vector2(15, 3), Vector2(25, 6.5), Vector2(36, 11), Vector2(45, 11), Vector2(56, 13), Vector2(63, 6), Vector2(90, 15)]  # half of the way from winter to summer\nconst PLOTS := 1024'),
],
"godot/scripts/daylight.gd": [('''		get_tree().call_group("night", "set_month", posmod(month - (1 if latitude >= 0.0 else 7), 12), absf(latitude))
''', '''		get_tree().call_group("night", "set_month", posmod(month - (1 if latitude >= 0.0 else 7), 12), absf(latitude))
'''),
 ('''	if is_inside_tree():
		get_tree().call_group("night", "set_night", dark)
''', '''	RenderingServer.global_shader_parameter_set("winter", (0.5 + 0.5 * cos((month - (1 if latitude >= 0.0 else 7)) / 6.0 * PI)) * smoothstep(14.0, 24.0, absf(latitude)))  # near the equator there is none
	if is_inside_tree():
		get_tree().call_group("night", "set_night", dark)
''')],
"godot/project.godot": [('''[shader_globals]

''', '''[shader_globals]

winter={
"type": "float",
"value": 0.0
}
''')],
"godot/shaders/plant.gdshader": [
 ('varying vec2 gone;', '''uniform vec3 season = vec3(0.0, 1.0, 0.0);  // how far leaves have turned, how many are left, how many are new
uniform vec4 autumn[64];  // by picture: their colour then against the green, 1 for those that fall
uniform float bare = 43.0;  // picture of a twig in winter, the one of a bough follows
const float IVY = 9.0;  // the picture of leaves that serves for it

varying vec2 gone;'''),
 ('''varying flat vec3 tint;
''', '''varying flat vec3 tint;
varying flat float own;  // a number for each tree
'''),
 ('''	tint = INSTANCE_CUSTOM.rgb;
''', '''	tint = INSTANCE_CUSTOM.rgb;
	own = hash(vec2(tint.r * 91.0, tint.g * 57.0));
'''),
 ('''		// Where leaves are smaller than pixels, the picture''', '''		vec4 turned = autumn[int(layer)];
		bool wood = false;
		if (turned.a > 0.5) {  // not every tree of a kind on the same day, and twig by twig
			turned.a = clamp(season.x * 1.5 - 0.25 + 0.8 * (own - 0.5), 0.0, 1.0) * min(season.x * 9.0, 1.0);
			wood = hash(vec2(COLOR.b * 3.1, layer + 5.0)) > season.y + 1.4 * (own - 0.5) * season.y * (1.0 - season.y) * 2.0;
			layer = wood ? bare + float(layer > 22.5) : layer;
		}
		// Where leaves are smaller than pixels, the picture'''),
 ('''		ALBEDO = leaf.rgb * tint;
''', '''		ALBEDO = leaf.rgb * (wood ? vec3(0.8) : tint * mix(mix(vec3(1.0), turned.rgb, turned.a), vec3(1.35, 1.2, 0.8), season.z * float(turned.r > 1.01)));
'''),
 ('''		BACKLIGHT = vec3(0.85, 1.0, 0.42) * form.b;
''', '''		BACKLIGHT = wood ? vec3(0.0) : vec3(0.85, 1.0, 0.42) * form.b;
'''),
 ('''		// In the shade of a wood trunks are dark with algae''', '''		// Ivy climbs one trunk in four of a wood, some metres high and with a ragged edge. Palms, birches and dead firs stay bare.
		float climb = fine && crowd > 0.3 && tall > 7.0 && layer < 8.0 && layer != 2.0 ? (own - 0.75) * 26.0 - rise : -1.0;
		if (climb > 3.0 * noise(UV * vec2(4.0, 1.5) + own * 90.0) - 0.5) {
			for (float i = 0.0; i < 3.0; i++) {  // three layers of leaves, each in the shadow of the next
				vec4 leaf = textureGrad(leaves, vec3(fract(UV * 2.0 + own + vec2(0.37, 0.53) * i), IVY), ux * 2.0, uy * 2.0);
				float there = smoothstep(0.3, 0.6, leaf.a);
				wood = mix(wood * 0.7, leaf.rgb * vec3(0.85, 0.95, 0.80), there);
				relief.b = mix(relief.b, 0.66 + 0.17 * i, there);
			}
		}
		// In the shade of a wood trunks are dark with algae'''),
],
"godot/shaders/plant_far.gdshader": [
 ('uniform vec3 corner;', 'uniform vec3 season = vec3(0.0, 1.0, 0.0);  // as in plant.gdshader\nuniform vec4 autumn[48];  // by kind\nuniform vec3 corner;'),
 ('varying flat float off;\n', 'varying flat float off;\nvarying flat vec4 autumnal;  // colour of autumn, and how much of the crown is bare\n'),
 ('''		float hue = float(c.y) / 255.0 - 0.5;
''', '''		autumnal = vec4(1.0, 1.0, 1.0, 0.0);
		if (autumn[int(b.z) / 2].a > 0.5) {
			float own = hash(vec2(float(c.x), float(c.y))) - 0.5;
			autumnal.rgb = mix(vec3(1.0), autumn[int(b.z) / 2].rgb, clamp(season.x * 1.5 - 0.25 + 0.8 * own, 0.0, 1.0) * min(season.x * 9.0, 1.0));
			autumnal.rgb = mix(autumnal.rgb, vec3(1.35, 1.2, 0.8), season.z);
			autumnal.a = 1.0 - clamp(season.y + 2.8 * own * season.y * (1.0 - season.y), 0.0, 1.0);
		}
		float hue = float(c.y) / 255.0 - 0.5;
'''),
 ('clamp((seen.a * (1.0 + level * 0.18) -', 'clamp((seen.a * (1.0 + level * 0.18) * (1.0 - 0.45 * autumnal.a) -'),
 ('''	vec3 colour = seen.rgb / max(seen.a, 0.05) * tint;
''', '''	vec3 colour = mix(seen.rgb / max(seen.a, 0.05) * tint * autumnal.rgb, vec3(0.082, 0.070, 0.060), autumnal.a);
'''),
 ('''	BACKLIGHT = vec3(0.85, 1.0, 0.42) * 0.55;
''', '''	BACKLIGHT = vec3(0.85, 1.0, 0.42) * 0.55 * (1.0 - autumnal.a);
'''),
],
}
def patched(path):
    raw = (R / path).read_bytes().decode("utf-8"); crlf = "\r\n" in raw; t = raw.replace("\r\n", "\n")
    for a, b in PATCH[path]:
        if b in t: continue
        assert t.count(a) == 1, (path, t.count(a), a[:90]); t = t.replace(a, b)
    return t.replace("\n", "\r\n") if crlf else t
if __name__ == "__main__":
    new = {p: patched(p) for p in PATCH}; print("fits", list(new))
    for p, t in new.items():
        if "check" not in sys.argv: (R / p if "apply" in sys.argv else S / p.replace("/", "_")).write_bytes(t.encode("utf-8"))
