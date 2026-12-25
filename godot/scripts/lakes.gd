class_name Lakes
extends Node3D
## Draws the lakes of a scene package, and gives a floor on which a walker wades instead of sinking.

## What the mirror has to know about the clouds, see clouds.gdshaderinc.
const SKY := ["ice", "map_a", "map_b", "kind", "base", "thick", "icy", "to_sun", "sunlight", "skylight", "groundlight", "moved", "eye_a", "eye_b", "moved_a", "moved_b", "newer", "sight"]

static var _patterns := {}

var _entries: Array[Dictionary] = []
var _maps: Array[Image] = []
var _materials: Array[ShaderMaterial] = []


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
	follow_sky(self, _materials)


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
	var water := material("lake", heights, colours, float(far.size), float(far.spacing), lake.colour)
	water.set_shader_parameter("depth_map", ImageTexture.create_from_image(map))
	water.set_shader_parameter("origin", Vector2(lake.x, lake.z))
	water.set_shader_parameter("cell", float(lake.cell))
	water.set_shader_parameter("deepest", float(lake.deepest))
	if float(lake.area) < 60000.0:  # algae and mud: the bed of a pond is lost within half a metre
		water.set_shader_parameter("murk", 3.0 * float(water.get_shader_parameter("murk")))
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


## The look of water, for lakes and for rivers. heights and colours show the land around, in case it is mirrored.
static func material(kind: String, heights: Texture2D, colours: Texture2D, size: float, spacing: float, tone: Array) -> ShaderMaterial:
	var water := ShaderMaterial.new()
	water.shader = load("res://shaders/%s.gdshader" % kind)
	water.set_shader_parameter("wind_waves", pattern("wind"))
	water.set_shader_parameter("stirred", pattern("stir"))
	water.set_shader_parameter("patches", pattern("patches"))
	water.set_shader_parameter("heights", heights)
	water.set_shader_parameter("has_colours", colours != null)
	if colours != null:
		water.set_shader_parameter("colours", colours)
	water.set_shader_parameter("grid_size", size)
	water.set_shader_parameter("grid_spacing", spacing)
	water.set_shader_parameter("water_colour", Vector3(tone[0], tone[1], tone[2]))
	water.set_shader_parameter("murk", 0.35 + 14.0 * (tone[0] * 0.2 + tone[1] * 0.7 + tone[2] * 0.1))  # what makes water bright makes it cloudy as well
	return water


## The water of ponds that are part of a model. It has no maps: the bed is seen through it, and trees stand around.
static func pond() -> ShaderMaterial:
	var water := material("lake", null, null, 1.0, 60.0, [0.050, 0.066, 0.036])
	water.set_shader_parameter("mapped", false)
	water.set_shader_parameter("murk", 3.5)
	water.set_shader_parameter("fringe", 0.5)
	return water


## Water mirrors the clouds that the sky shows in other mirrors. Mornings and evenings are calm, afternoons windy.
## Clouds are slow and a campus has dozens of ponds, so every frame tells only some of them.
static func follow_sky(from: Node, materials: Array[ShaderMaterial]) -> void:
	var lights := from.get_tree().get_nodes_in_group("sun")
	if materials.is_empty() or lights.is_empty() or not lights[0].get_parent() is Daylight:
		return
	var daylight: Daylight = lights[0].get_parent()
	var wind := (0.35 + 0.65 * smoothstep(6.5, 12.0, daylight.hour) * smoothstep(19.5, 16.5, daylight.hour)) * (0.4 if daylight.weather == 4 else 1.0)
	var count := materials.size() if materials[-1].get_shader_parameter("map_a") == null else ceili(materials.size() / 8.0)
	var first := Engine.get_process_frames() * count
	for i in count:
		var water := materials[(first + i) % materials.size()]
		water.set_shader_parameter("breeze", wind)
		water.set_shader_parameter("search", [16, 26, 48][Quality.level])
		water.set_shader_parameter("taps", [3, 8, 20][Quality.level])
		for name: String in SKY:
			var value: Variant = daylight.clouds.mirror.get_shader_parameter(name)
			if value != null and value != water.get_shader_parameter(name):
				water.set_shader_parameter(name, value)


## A picture of worldgen/waves.py by its name.
static func pattern(name: String) -> ImageTexture:
	if not _patterns.has(name):
		var file := LandFile.open("res://assets/water/water.land")
		var side := int(file.about.fall if name == "fall" else file.about.size)
		var picture := Image.create_from_data(side, side, false, Image.FORMAT_RGBA8, file.raw(name))
		picture.generate_mipmaps()
		_patterns[name] = ImageTexture.create_from_image(picture)
	return _patterns[name]
