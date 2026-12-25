class_name Models
extends Node3D
## Buildings and landmarks of a scene. Collision is built only near the player, because a city is too much at once.

const Solids := preload("res://scripts/solids.gd")
const Lamps := preload("res://scripts/lamps.gd")
## How far away thin things are still seen, and still throw a shadow: bars and frames, then railings and air conditioners.
## Beyond that they are smaller than a point of the screen.
const SEEN := {"-fine": 150.0, "-small": 420.0}
const SHADED := {"-fine": 40.0, "-small": 130.0}
const PLAIN := {
	"painted_metal": [0.45, 0.0, 0.0], "gold": [0.28, 1.0, 0.0], "glass": [0.06, 0.0, 0.0], "doorway": [0.06, 0.0, 0.0], "window": [0.42, 0.0, 0.0], "lamp": [0.5, 0.0, 3.0],
	"lotus": [0.45, 0.0, 0.0], "lotus_dry": [0.85, 0.0, 0.0],  # leaves of summer, stalks of winter, see set_month()
	"tiles": [0.4, 0.0, 0.0], "mosaic": [0.4, 0.0, 0.0], "squares": [0.4, 0.0, 0.0], "cladding": [0.4, 0.0, 0.0], "floodlit": [0.45, 0.0, 0.0],  # painted metal with lamps shining on it after dark
}
## How much a surface shows of the weather; 0.8 for all others.
const WORN := {"marble": 0.55, "brick": 0.7, "wood": 0.6, "roof_metal": 0.40, "painted_metal": 0.40, "floodlit": 0.45, "gold": 0.12, "glass": 0.1, "doorway": 0.1, "lamp": 0.0, "grass": 0.0, "bark": 0.3, "rock": 0.6, "office": 0.55, "asphalt": 0.4, "tiles": 0.38, "mosaic": 0.38, "squares": 0.38, "cladding": 0.38, "plaster": 0.42, "facade": 0.5, "window": 0.25, "concrete": 0.7}
## How much of the light and dark of its picture a surface shows, 1 for all others. Paint covers what is below it.
const SPOTTY := {"plaster": 0.35, "facade": 0.35, "concrete": 0.75, "roof_metal": 0.6}
## Slabs of cut stone: width and height on walls, on floors.
const SLABS := {"stone": Vector4(1.2, 0.6, 0.6, 0.6)}
## Tiles on walls, as Taiwan has them: width, height, joint, and how they are laid (see surface.gdshader).
const TILES := {"tiles": Vector4(0.235, 0.068, 0.008, 1.0), "mosaic": Vector4(0.10, 0.10, 0.006, 0.0), "squares": Vector4(0.20, 0.20, 0.014, 0.0), "cladding": Vector4(0.30, 0.78, 0.026, 2.0)}
## Plain surfaces are not perfectly even either: [strength, metres] of the dents.
const DENTS := {"painted_metal": [0.10, 2.0], "floodlit": [0.10, 2.0], "gold": [0.35, 5.0]}

var _materials := {}
var _solids := Solids.new()
var lamps := Lamps.new()
var _ranged: Array[Dictionary] = []  # nodes that are seen between two distances
var _thin: Array[Dictionary] = []  # nodes that throw a shadow only close by
var _seasonal: Array[MeshInstance3D] = []  # lotus in summer and in winter
var _winter := false
var _next := 0
var _zoom := 1.0  # a long lens brings small things nearer
var triangles := 0
var damp := 0.8  ## of the climate, see wall.gdshaderinc


func _init() -> void:
	add_child(lamps)


func build(package: ScenePackage) -> void:
	add_to_group("night")
	for entry: Dictionary in package.info.get("models", []):
		var near := read(package.folder.path_join(entry.file))
		if near == null:
			continue
		add_child(near)
		_light_up(near, float(entry.get("floodlight", 0.0)))
		var far: Node3D = read(package.folder.path_join(entry.far)) if entry.has("far") else null
		if far != null:
			add_child(far)
			_light_up(far, float(entry.get("floodlight", 0.0)))
		_prepare(near, true, float(entry.get("switch", 0.0)) if far != null else 0.0, 0.0)
		if far != null:
			_prepare(far, false, 0.0, float(entry.switch))


func _process(_delta: float) -> void:
	if _materials.has("water"):
		Lakes.follow_sky(self, [_materials.water])
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var zoom := clampf(tan(deg_to_rad(34.0)) / tan(deg_to_rad(camera.fov) / 2.0), 1.0, 12.0)
	if absf(zoom / _zoom - 1.0) > 0.1:
		_zoom = zoom
		_ranged.map(_set_range)
	for i in mini(_thin.size(), 100):
		_next = (_next + 1) % _thin.size()
		var entry := _thin[_next]
		var near: bool = camera.global_position.distance_to(entry.node.global_transform * entry.middle) < entry.shaded * _zoom
		entry.node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if near else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _set_range(entry: Dictionary) -> void:
	entry.node.visibility_range_end = entry.until * _zoom
	entry.node.visibility_range_begin = entry.from * _zoom


## Show a model that read() has loaded. It is seen between two distances, 0 for no limit.
func put(model: Node3D, at: Vector3, until: float, from: float, floodlight: float) -> Node3D:
	add_child(model)
	model.position = at
	_light_up(model, floodlight)
	_prepare(model, from == 0.0, until, from)
	return model


func take_away(model: Node3D) -> void:
	_solids.take_away(model)
	lamps.take_away(model)
	_ranged = _ranged.filter(func(entry: Dictionary) -> bool: return not model.is_ancestor_of(entry.node))
	_thin = _thin.filter(func(entry: Dictionary) -> bool: return not model.is_ancestor_of(entry.node))
	_seasonal = _seasonal.filter(func(node: MeshInstance3D) -> bool: return not model.is_ancestor_of(node))
	model.queue_free()


static func read(path: String) -> Node3D:
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	if document.append_from_file(path, state) != OK:
		push_error("Not a readable model: " + path)
		return null
	var scene := document.generate_scene(state)
	Solids.remember(state)
	return scene


func _prepare(root: Node3D, solid: bool, until: float, from: float) -> void:
	for node: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var original := node.mesh.surface_get_material(0)
		node.material_override = _surface(original.resource_name if original != null else "plaster")
		if node.name.begins_with("lotus"):
			_seasonal.append(node)
			node.visible = node.name.begins_with("lotus_dry") == _winter
		if node.name.begins_with("ramp"):  # carries the feet over steps, for the eye the steps are there
			node.visible = false
		var box := node.mesh.get_aabb()
		var entry := {"node": node, "until": until, "from": from, "middle": box.get_center()}
		for kind: String in SEEN:
			if node.name.contains(kind):
				entry.until = SEEN[kind] + box.size.length() / 2.0
				entry.shaded = SHADED[kind] + box.size.length() / 2.0
				node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				if not node.name.begins_with("wire"):
					_thin.append(entry)
		if node.has_meta("extras"):
			# Distances are measured from the middle of the box. The detailed and the simple model need the same one.
			var written: Array = node.get_meta("extras").middle
			var middle := Vector3(written[0], written[1], written[2])
			var half := (box.position - middle).abs().max((box.end - middle).abs())
			node.custom_aabb = AABB(middle - half, 2.0 * half)
		if entry.until > 0.0 or entry.from > 0.0:
			_ranged.append(entry)
			_set_range(entry)
		triangles += node.mesh.surface_get_array_index_len(0) / 3
		if from == 0.0 and node.mesh.has_meta(Lamps.PLACES):
			lamps.add(node)
		if solid and not node.name.contains("-pass"):
			_solids.add(node)
		else:
			Solids.forget(node)


func _light_up(root: Node3D, strength: float) -> void:
	if strength > 0.0:
		for node: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			node.set_instance_shader_parameter("lit", strength)


func _surface(key: String) -> ShaderMaterial:
	if _materials.has(key):
		return _materials[key]
	if key == "water":
		_materials[key] = Lakes.pond()
		return _materials[key]
	var material := ShaderMaterial.new()
	if key == "wire":
		material.shader = load("res://shaders/wire.gdshader")
		_materials[key] = material
		return material
	material.shader = load("res://shaders/surface.gdshader")
	var kinds := {"facade": 1, "office": 2, "window": 3, "doorway": 4}
	var file := "plaster" if key == "facade" or key == "office" else key
	var folder := "terrain" if key == "grass" else "walls"
	var picture := "res://assets/%s/%s_alb_ht.png" % [folder, file]
	material.set_shader_parameter("windows", kinds.get(key, 0))
	material.set_shader_parameter("floodlight", 1.0 if key == "floodlit" else 0.0)
	material.set_shader_parameter("glazed", key in ["office", "window", "glass", "doorway"])
	material.set_shader_parameter("doorway", key == "doorway")
	if ResourceLoader.exists(picture):
		material.set_shader_parameter("textured", true)
		material.set_shader_parameter("shapeless", file in ["plaster", "stone", "asphalt", "rock", "grass"])
		material.set_shader_parameter("albedo_height", load(picture))
		material.set_shader_parameter("normal_rough", load("res://assets/%s/%s_nrm_rgh.png" % [folder, file]))
		material.set_shader_parameter("tile", _tiles().get(file, 3.0))
		if ResourceLoader.exists("res://assets/walls/%s_stones.png" % file):
			material.set_shader_parameter("paved", true)
			if file == "brick":
				material.set_shader_parameter("mortar", Color(0.30, 0.275, 0.235, 1.0))
			material.set_shader_parameter("stones", load("res://assets/walls/%s_stones.png" % file))
	elif PLAIN.has(key):
		material.set_shader_parameter("roughness", PLAIN[key][0])
		material.set_shader_parameter("metallic", PLAIN[key][1])
		material.set_shader_parameter("glow", PLAIN[key][2])
		if DENTS.has(key):
			material.set_shader_parameter("relief", DENTS[key][0])
			material.set_shader_parameter("tile", DENTS[key][1])
			material.set_shader_parameter("normal_rough", load("res://assets/walls/plaster_nrm_rgh.png"))
	material.set_shader_parameter("weather", load("res://assets/walls/weather.png"))
	material.set_shader_parameter("worn", WORN.get(key, 0.8))
	material.set_shader_parameter("spotty", SPOTTY.get(key, 1.0))
	material.set_shader_parameter("slabs", SLABS.get(key, Vector4.ZERO))
	material.set_shader_parameter("glazed_tiles", TILES.get(key, Vector4.ZERO))
	material.set_shader_parameter("damp", damp)
	material.set_shader_parameter("glass", key == "glass")
	_materials[key] = material
	return material


## Leaves of glass for the doors of houses whose rooms are there, 1 m wide and high before the game stretches them.
static func gate() -> ArrayMesh:
	var sheet := []
	sheet.resize(Mesh.ARRAY_MAX)
	sheet[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.ZERO, Vector3.RIGHT, Vector3(1, 1, 0), Vector3.UP])
	sheet[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.BACK, Vector3.BACK, Vector3.BACK, Vector3.BACK])
	sheet[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2.ZERO, Vector2.RIGHT, Vector2.ONE, Vector2.DOWN])
	sheet[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 2, 1, 0, 3, 2])
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, sheet)
	var material := ShaderMaterial.new()
	material.shader = load("res://shaders/gate.gdshader")
	material.set_shader_parameter("weather", load("res://assets/walls/weather.png"))
	mesh.surface_set_material(0, material)
	return mesh


static func _tiles() -> Dictionary:
	var sizes := {}
	for entry: Dictionary in JSON.parse_string(FileAccess.get_file_as_string("res://assets/terrain/materials.json")):
		sizes[entry.key] = entry.tile
	return sizes


## Counted from midwinter of that half of the world, 0 to 11. Lotus dies back in November and has new leaves in April.
func set_month(after_winter: int, _latitude: float) -> void:
	var winter := after_winter < 3 or after_winter > 9
	if winter != _winter:
		_winter = winter
		for node in _seasonal:
			node.visible = node.name.begins_with("lotus_dry") == winter


func set_night(amount: float) -> void:
	for material: ShaderMaterial in _materials.values():
		material.set_shader_parameter("night", amount)
	lamps.set_dark(amount)


## Make everything near this spot solid, piece by piece or at once. Returns how many pieces were added.
func solidify(spot: Vector3, limit: int = 1000) -> int:
	lamps.follow(spot)
	return _solids.follow(spot, limit >= 1000)
