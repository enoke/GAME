class_name Streets
extends Node3D
## Roads, footpaths, parking places, and what stands along them: lamps, poles with wires, scooters and cars.
## See roads.py, walks.py and street.py in worldgen/compose.

## How far each thing is seen, how strongly its lamps shine after dark.
const FURNITURE := {"lamp": [900.0, 9.0], "post": [400.0, 8.0], "pole": [700.0, 9.0], "wire": [420.0, 0.0], "signal": [700.0, 6.0], "scooter": [170.0, 0.6], "car": [380.0, 0.8], "hatch": [380.0, 0.8], "suv": [380.0, 0.8], "van": [380.0, 0.8], "truck": [380.0, 0.8],
	"hydrant": [160.0, 0.0], "mirror": [260.0, 0.0], "cone": [140.0, 0.0], "bicycle": [120.0, 0.0], "rental": [150.0, 0.3], "dock": [120.0, 0.6], "hoop": [90.0, 0.0], "bus": [450.0, 0.8], "escooter": [120.0, 0.5], "stand": [100.0, 0.0], "stake": [260.0, 0.0], "chain": [130.0, 0.0]}
const CLOSE := 38.0  ## metres to a vehicle within which it is drawn in detail
const CLOSE_CELL := 32.0
const LAMPS := 40
const HEADS := {"lamp": Vector3(2.15, 7.9, 0), "post": Vector3(0.36, 4.35, 0), "pole": Vector3(1.35, 5.8, 0)}
const WALKS := 1500.0  ## metres within which footpaths are seen

var road := ShaderMaterial.new()
var walk := ShaderMaterial.new()
var _models := {}
var _paints := {}
var _shown := {}  # Node3D -> copies that stand on it
var _lamps: Array[SpotLight3D] = []
var _dark := 0.0
var _lit_at := Vector3.INF


func _init() -> void:
	add_to_group("night")
	road.shader = load("res://shaders/road.gdshader")
	for entry: Array in [["albedo_height", "terrain/asphalt_alb_ht"], ["normal_rough", "terrain/asphalt_nrm_rgh"], ["slabs", "terrain/sidewalk_alb_ht"], ["slabs_bump", "terrain/sidewalk_nrm_rgh"], ["stones", "terrain/gravel_alb_ht"], ["wear", "town/road_wear"], ["symbols", "town/road_paint"]]:
		road.set_shader_parameter(entry[0], load("res://assets/%s.png" % entry[1]))
	walk.shader = load("res://shaders/walk.gdshader")
	for entry: Array in [["pictures", "terrain/laid_alb_ht"], ["bumps", "terrain/laid_nrm_rgh"], ["wear", "town/road_wear"], ["litter_pictures", "terrain/turf"]]:
		walk.set_shader_parameter(entry[0], load("res://assets/%s.png" % entry[1]))
	var file := LandFile.open("res://assets/town/props.land")
	for kind: String in FURNITURE:
		for model: String in [kind, kind + "_far"]:
			if not file.has(model + ".vertex"):
				continue
			_models[model] = file.sheet(model, {Mesh.ARRAY_NORMAL: "normal", Mesh.ARRAY_COLOR: "colour"})
			var paint := ShaderMaterial.new()
			paint.shader = load("res://shaders/prop.gdshader")
			paint.set_shader_parameter("shine", FURNITURE[kind][1])
			paint.set_shader_parameter("weather", load("res://assets/walls/weather.png"))
			_paints[model] = paint
		if _paints.has(kind + "_far"):
			_paints[kind].set_shader_parameter("until", CLOSE)
			_paints[kind + "_far"].set_shader_parameter("from", CLOSE)


## Everything in a file, ready to be shown. May run beside the game.
func read(file: LandFile) -> Dictionary:
	var result := {"sheets": [], "copies": _copies(file), "ramps": PackedVector3Array()}
	var extra := {Mesh.ARRAY_TEX_UV: "place", Mesh.ARRAY_CUSTOM0: "look"}
	if file.has("road.vertex"):
		result.sheets.append([file.sheet("road", extra), road, 0.0])
	for tile: String in file.about.get("roads", []):
		result.sheets.append([file.sheet("road." + tile, extra), road, 0.0])
	for tile: String in file.about.get("walks", []):
		result.sheets.append([file.sheet("walk." + tile, extra), walk, WALKS])
	if file.has("ramps"):
		result.ramps = file.raw("ramps").to_vector3_array()
	return result


## Copies of street furniture, by cells of 256 m so that most of them can be left out of the picture.
## Vehicles come a second time in small cells: their detailed models, for the few that stand next to the player.
func _copies(file: LandFile) -> Array:
	var result := []
	for kind: String in FURNITURE:
		if not file.has("street." + kind):
			continue
		var rows := file.raw("street." + kind).to_float32_array()
		var sizes := {kind: 256.0}
		if _models.has(kind + "_far"):
			sizes = {kind: CLOSE_CELL, kind + "_far": 256.0}
		for model: String in sizes:
			var side: float = sizes[model]
			var cells := {}
			for i in range(0, rows.size(), 16):
				var cell := Vector2i(floori(rows[i + 3] / side), floori(rows[i + 11] / side))
				if not cells.has(cell):
					cells[cell] = PackedFloat32Array()
				cells[cell].append_array(rows.slice(i, i + 16))
			for cell: Vector2i in cells:
				var many := MultiMesh.new()
				many.transform_format = MultiMesh.TRANSFORM_3D
				many.use_custom_data = true
				many.mesh = _models[model]
				many.instance_count = cells[cell].size() / 16
				many.buffer = cells[cell]
				var until: float = CLOSE + CLOSE_CELL * 0.75 if side == CLOSE_CELL else FURNITURE[kind][0] + 130.0
				result.append([model, many, (Vector2(cell) + Vector2.ONE * 0.5) * side, until])
	return result


## Show what read() found on a node that stands at the middle of its land.
func put(found: Dictionary, holder: Node3D) -> void:
	for entry: Array in found.sheets:
		var sheet := MeshInstance3D.new()
		sheet.mesh = entry[0]
		sheet.material_override = entry[1]
		sheet.visibility_range_end = entry[2]
		sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.add_child(sheet)
	for entry: Array in found.copies:
		var copies := MultiMeshInstance3D.new()
		copies.multimesh = entry[1]
		copies.material_override = _paints[entry[0]]
		copies.visibility_range_end = entry[3]
		if entry[0] in ["wire", "chain"]:
			copies.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.add_child(copies)
	if not found.ramps.is_empty():
		var shape := ConcavePolygonShape3D.new()
		shape.backface_collision = true
		shape.set_faces(found.ramps)
		var place := CollisionShape3D.new()
		place.shape = shape
		var body := StaticBody3D.new()
		body.add_child(place)
		holder.add_child(body)
	_shown[holder] = found.copies


func forget(holder: Node3D) -> void:
	_shown.erase(holder)


func set_night(amount: float) -> void:
	for paint: ShaderMaterial in _paints.values():
		paint.set_shader_parameter("night", amount)
	_dark = amount
	_lit_at = Vector3.INF


## Real light only comes from the street lamps next to the player.
func follow(spot: Vector3) -> void:
	if spot.distance_squared_to(_lit_at) < 64.0:
		return
	_lit_at = spot
	if _lamps.is_empty() and _dark > 0.0:
		for i in LAMPS:
			var lamp := SpotLight3D.new()
			lamp.spot_range = 17.0
			lamp.spot_angle = 68.0
			lamp.spot_attenuation = 0.9
			lamp.light_color = Color(1.0, 0.80, 0.56)
			lamp.rotation.x = -PI / 2.0
			lamp.shadow_enabled = false
			lamp.distance_fade_enabled = true
			add_child(lamp)
			_lamps.append(lamp)
	var found := []
	if _dark > 0.0:
		for holder: Node3D in _shown:
			for entry: Array in _shown[holder]:
				if not HEADS.has(entry[0]) or (entry[2] + Vector2(holder.position.x, holder.position.z)).distance_to(Vector2(spot.x, spot.z)) > 330.0:
					continue
				for i: int in entry[1].instance_count:
					var place: Transform3D = entry[1].get_instance_transform(i)
					var head: Vector3 = holder.position + place * HEADS[entry[0]]
					found.append([head.distance_squared_to(spot), head])
		found.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	# The farthest have faded away before others take their place, so none is seen to go on or off.
	var reach := maxf(sqrt(found[LAMPS][0]) - 8.0, 20.0) if found.size() > LAMPS else 300.0
	for i in _lamps.size():
		_lamps[i].distance_fade_begin = reach * 0.6
		_lamps[i].distance_fade_length = reach * 0.4
		_lamps[i].visible = i < found.size()
		if _lamps[i].visible:
			_lamps[i].position = found[i][1]
			_lamps[i].light_energy = 5.0 * _dark
