class_name Streams
extends Node3D
## Running water of a single scene: rivers that follow the slope, waterfalls, and what they sound like.

const WADE := 1.15

var _river: ShaderMaterial
var _level := PackedFloat32Array()
var _count := 0
var _half := 0.0
var _brook := Murmur.new()


func build(package: ScenePackage, heights: Texture2D, colours: Texture2D) -> void:
	var file := LandFile.open(package.folder.path_join(package.info.water.file))
	_half = float(package.info.near.size) * float(package.info.near.spacing) / 2.0
	if file.has("level"):
		_level = file.raw("level").to_float32_array()
		_count = int(sqrt(float(_level.size())))
	if file.has("water.vertex"):
		_river = ShaderMaterial.new()
		_river.shader = load("res://shaders/river.gdshader")
		_river.set_shader_parameter("ripples", Lakes._ripple_texture())
		_river.set_shader_parameter("heights", heights)
		if package.info.water.has("colour"):
			var tone: Array = package.info.water.colour
			_river.set_shader_parameter("water_colour", Vector3(tone[0], tone[1], tone[2]))
		_river.set_shader_parameter("colours", colours)
		_river.set_shader_parameter("has_colours", colours != null)
		_river.set_shader_parameter("grid_size", float(package.info.far.size))
		_river.set_shader_parameter("grid_spacing", float(package.info.far.spacing))
		_show(file.sheet("water", {Mesh.ARRAY_TEX_UV: "foam", Mesh.ARRAY_TEX_UV2: "flow"}), _river)
	if not package.info.water.falls.is_empty():
		add_child(Waterfalls.new(Waterfalls.curtain(file), package.info.water.falls))
	add_child(_brook)
	if file.has("course"):
		_brook.add("all", file.raw("course").to_vector3_array())


func _show(mesh: ArrayMesh, material: Material) -> void:
	var sheet := MeshInstance3D.new()
	sheet.mesh = mesh
	sheet.material_override = material
	sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sheet)


## The lowest a walker sinks into the water at a place.
func wade(x: float, z: float) -> float:
	if _count == 0 or absf(x) >= _half or absf(z) >= _half:
		return -INF
	var cell := Vector2i(((Vector2(x, z) + Vector2.ONE * _half) / (2.0 * _half) * _count).floor()).clampi(0, _count - 1)
	var level := _level[cell.y * _count + cell.x]
	return level - WADE if level > -9e4 else -INF


func follow(spot: Vector3) -> void:
	_brook.follow(spot)


func _process(_delta: float) -> void:
	var lights := get_tree().get_nodes_in_group("sun")
	if _river != null and not lights.is_empty():
		var sun: DirectionalLight3D = lights[0]
		_river.set_shader_parameter("land_light", sun.light_energy * clampf(sun.global_basis.z.y, 0.0, 1.0) * 0.5 + 0.08)
