class_name Waterfalls
extends Node3D
## The falling water of a scene or of one square of a region, with its spray and its roar.

const LEAST := 6.0  ## metres of drop below which there is no cloud of spray

static var _water: ShaderMaterial
static var _spray: ShaderMaterial

var _clouds: Array[MeshInstance3D] = []
var _sun_was := Vector3.ZERO


## Can be called beside the running game.
static func curtain(file: LandFile) -> ArrayMesh:
	return file.sheet("fall", {Mesh.ARRAY_NORMAL: "normal", Mesh.ARRAY_TEX_UV: "place", Mesh.ARRAY_TEX_UV2: "look"}) if file.has("fall.vertex") else null


func _init(water: ArrayMesh, falls: Array) -> void:
	if _water == null:
		_water = ShaderMaterial.new()
		_water.shader = load("res://shaders/fall.gdshader")
		_water.set_shader_parameter("pattern", Lakes.pattern("fall"))
		_water.render_priority = 1  # after the river, which ends right behind the curtain
		_spray = ShaderMaterial.new()
		_spray.shader = load("res://shaders/mist.gdshader")
		_spray.set_shader_parameter("noise", Clouds.noise())
		_spray.render_priority = 2
	if water != null:
		var sheet := MeshInstance3D.new()
		sheet.mesh = water
		sheet.material_override = _water
		sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(sheet)
	for fall: Dictionary in falls:
		_add_spray(fall)
		_add_roar(fall)


func _add_roar(fall: Dictionary) -> void:
	var drop := float(fall.drop)
	var player := AudioStreamPlayer3D.new()
	player.stream = Murmur.loop("fall")
	player.position = Vector3(fall.x, float(fall.foot) + 3.0, -fall.y)
	player.attenuation_filter_cutoff_hz = 9000.0
	player.unit_size = clampf(drop * 0.55, 3.0, 40.0)
	player.volume_db = -4.0
	player.max_distance = clampf(drop * 26.0, 150.0, 1600.0)
	player.autoplay = true
	add_child(player)


## The box in which mist.gdshader looks for fine drops.
func _add_spray(fall: Dictionary) -> void:
	var drop := float(fall.drop)
	if drop < LEAST:
		return
	var place := Basis.looking_at(Vector3(fall.ahead[0], 0, -fall.ahead[1]), Vector3.UP)
	var drift := clampf(place.x.dot(Vector3(Clouds.WIND.x, 0, Clouds.WIND.y).normalized()), -1.0, 1.0) * 0.6
	var size := Vector3(float(fall.width) + drop * 2.4, drop * 1.35, drop * 2.6)
	var box := BoxMesh.new()
	box.size = size
	var cloud := MeshInstance3D.new()
	cloud.mesh = box
	cloud.material_override = _spray
	cloud.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	cloud.custom_aabb = AABB(-size, size * 2.0)
	cloud.visibility_range_end = maxf(drop * 60.0, 700.0)
	cloud.position = Vector3(fall.x, float(fall.foot), -fall.y)
	cloud.basis = place
	for name: String in ["drop", "drift", "shade"]:
		cloud.set_instance_shader_parameter(name, {"drop": drop, "drift": drift, "shade": 0.0}[name])
	cloud.set_instance_shader_parameter("box", size)
	cloud.set_instance_shader_parameter("wide", float(fall.width))
	add_child(cloud)
	_clouds.append(cloud)


func _process(_delta: float) -> void:
	var lights := get_tree().get_nodes_in_group("sun")
	if _clouds.is_empty() or lights.is_empty():
		return
	var sun: DirectionalLight3D = lights[0]
	var light := sun.light_color.srgb_to_linear() * (sun.light_energy if sun.visible else 0.0)
	_spray.set_shader_parameter("sunlight", Vector3(light.r, light.g, light.b))
	var way := sun.global_basis.z
	if way.distance_squared_to(_sun_was) > 1e-4:
		_sun_was = way
		for cloud in _clouds:
			cloud.set_instance_shader_parameter("shade", _shade(cloud.global_position, way))


## Height above a place up to which the land in front of the sun keeps it dark.
func _shade(spot: Vector3, way: Vector3) -> float:
	var world := get_parent()
	while world != null and not world.has_method("ground"):
		world = world.get_parent()
	var flat := Vector2(way.x, way.z)
	if world == null or way.y <= 0.0 or flat.length() < 0.01:
		return 0.0 if way.y > 0.0 else 1e4
	var rise := way.y / flat.length()
	flat = flat.normalized()
	var high := 0.0
	var away := 10.0
	while away < 4000.0:
		high = maxf(high, world.ground(spot.x + flat.x * away, spot.z + flat.y * away) - spot.y - rise * away)
		away *= 1.08
	return high
