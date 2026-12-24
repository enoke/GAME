class_name Lakes
extends Node3D
## Draws the lakes of a scene package, and gives a floor on which a walker wades instead of sinking.

static var _ripples: ImageTexture

var _entries: Array[Dictionary] = []
var _maps: Array[Image] = []
var _materials: Array[ShaderMaterial] = []
var _sun: DirectionalLight3D


func build(package: ScenePackage) -> void:
	var lakes: Array = package.info.get("lakes", [])
	if lakes.is_empty():
		return
	var heights := ImageTexture.create_from_image(package.height_image("far"))
	var colours: Texture2D = null
	if package.info.has("ground"):
		var picture := Image.load_from_file(package.folder.path_join(package.info.ground.far_colour))
		picture.generate_mipmaps()
		colours = ImageTexture.create_from_image(picture)
	for lake: Dictionary in lakes:
		var map := Image.load_from_file(package.folder.path_join(lake.map))
		if map == null:
			push_error("Lake map is missing: " + str(lake.map))
			continue
		map.convert(Image.FORMAT_L8)
		_add_surface(lake, map, heights, colours, package.info.far)
		if lake.walkable:
			_entries.append(lake)
			_maps.append(map)
			_add_floor(lake)


func _process(_delta: float) -> void:
	if _materials.is_empty():
		return
	if not is_instance_valid(_sun):
		var lights := get_tree().root.find_children("*", "DirectionalLight3D", true, false)
		if lights.is_empty():
			return
		_sun = lights[0]
	# Mirrored land is drawn by the water, so it has to follow the sun by hand.
	var strength := _sun.light_energy * clampf(_sun.global_basis.z.y, 0.0, 1.0) if _sun.visible else 0.0
	for material in _materials:
		material.set_shader_parameter("land_light", strength * 0.5 + 0.08)


## Height of the water surface at a place, or NAN where it is dry.
func level_at(x: float, z: float) -> float:
	for i in _entries.size():
		if _depth(i, x, z) > 0.0:
			return _entries[i].level
	return NAN


## The deepest a walker stands in the water at a place, or -INF where it is dry or shallow.
func floor_at(x: float, z: float) -> float:
	for i in _entries.size():
		if _depth(i, x, z) > float(_entries[i].wade):
			return float(_entries[i].level) - float(_entries[i].wade)
	return -INF


func _depth(index: int, x: float, z: float) -> float:
	var lake := _entries[index]
	var pixel := Vector2i(roundi((x - float(lake.x)) / float(lake.cell)), roundi((z - float(lake.z)) / float(lake.cell)))
	if pixel.x < 0 or pixel.y < 0 or pixel.x >= int(lake.width) or pixel.y >= int(lake.length):
		return 0.0
	var code := _maps[index].get_pixelv(pixel).r
	return code * code * float(lake.deepest)


func _add_surface(lake: Dictionary, map: Image, heights: Texture2D, colours: Texture2D, far: Dictionary) -> void:
	var size := Vector2(lake.width, lake.length) * float(lake.cell)
	var water := ShaderMaterial.new()
	water.shader = load("res://shaders/lake.gdshader")
	water.set_shader_parameter("depth_map", ImageTexture.create_from_image(map))
	water.set_shader_parameter("ripples", _ripple_texture())
	water.set_shader_parameter("heights", heights)
	water.set_shader_parameter("has_colours", colours != null)
	if colours != null:
		water.set_shader_parameter("colours", colours)
	water.set_shader_parameter("origin", Vector2(lake.x, lake.z))
	water.set_shader_parameter("cell", float(lake.cell))
	water.set_shader_parameter("deepest", float(lake.deepest))
	water.set_shader_parameter("water_colour", Vector3(lake.colour[0], lake.colour[1], lake.colour[2]))
	water.set_shader_parameter("grid_size", float(far.size))
	water.set_shader_parameter("grid_spacing", float(far.spacing))
	var plane := PlaneMesh.new()
	plane.size = size
	plane.material = water
	_materials.append(water)
	var surface := MeshInstance3D.new()
	surface.name = "Water"
	surface.mesh = plane
	surface.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	surface.position = Vector3(float(lake.x) + (size.x - float(lake.cell)) / 2.0, float(lake.level), float(lake.z) + (size.y - float(lake.cell)) / 2.0)
	add_child(surface)


func _add_floor(lake: Dictionary) -> void:
	var faces := PackedVector3Array()
	var y := float(lake.level) - float(lake.wade)
	for part: Array in lake.floor:
		var a := Vector3(part[0], y, part[1])
		var b := a + Vector3(part[2], 0, 0)
		var c := a + Vector3(part[2], 0, part[3])
		var d := a + Vector3(0, 0, part[3])
		faces.append_array([a, b, c, a, c, d])
	if faces.is_empty():
		return
	var shape := ConcavePolygonShape3D.new()
	shape.backface_collision = true
	shape.set_faces(faces)
	var holder := CollisionShape3D.new()
	holder.shape = shape
	var body := StaticBody3D.new()
	body.name = "Wading"
	body.add_child(holder)
	add_child(body)


static func _ripple_texture() -> ImageTexture:
	if _ripples == null:
		var noise := FastNoiseLite.new()
		noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		noise.frequency = 0.022
		noise.fractal_octaves = 4
		var image := noise.get_seamless_image(256, 256)
		image.convert(Image.FORMAT_RGBA8)
		image.bump_map_to_normal_map(6.0)
		image.generate_mipmaps(true)
		_ripples = ImageTexture.create_from_image(image)
	return _ripples
