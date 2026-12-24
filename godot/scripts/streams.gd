class_name Streams
extends Node3D
## Running water of a single scene: rivers that follow the slope, waterfalls with spray, and what they sound like.

const WADE := 1.15

var _river: ShaderMaterial
var _level := PackedFloat32Array()
var _count := 0
var _half := 0.0
var _course := PackedVector3Array()  ## places along the water with how loud it is there in y
var _brook: AudioStreamPlayer3D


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
		_river.set_shader_parameter("colours", colours)
		_river.set_shader_parameter("has_colours", colours != null)
		_river.set_shader_parameter("grid_size", float(package.info.far.size))
		_river.set_shader_parameter("grid_spacing", float(package.info.far.spacing))
		_show(file.sheet("water", {Mesh.ARRAY_TEX_UV: "foam", Mesh.ARRAY_TEX_UV2: "flow"}), _river)
	if file.has("fall.vertex"):
		var material := ShaderMaterial.new()
		material.shader = load("res://shaders/fall.gdshader")
		material.set_shader_parameter("noise", Clouds.noise())
		material.render_priority = 1  # after the river, which ends right behind the curtain
		_show(file.sheet("fall", {Mesh.ARRAY_NORMAL: "normal", Mesh.ARRAY_TEX_UV: "place", Mesh.ARRAY_TEX_UV2: "look"}), material)
	for fall: Dictionary in package.info.water.falls:
		_add_spray(fall)
		var roar := _sound("fall", Vector3(fall.x, fall.foot + 3.0, -fall.y))
		roar.unit_size = clampf(float(fall.drop) * 0.55, 3.0, 40.0)
		roar.volume_db = -4.0
		roar.max_distance = clampf(float(fall.drop) * 26.0, 150.0, 1600.0)
		roar.play()
	if file.has("course"):
		_course = file.raw("course").to_vector3_array()
		_brook = _sound("brook", Vector3.ZERO)
		_brook.unit_size = 4.0
		_brook.max_distance = 90.0


func _show(mesh: ArrayMesh, material: Material) -> void:
	var sheet := MeshInstance3D.new()
	sheet.mesh = mesh
	sheet.material_override = material
	sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sheet)


func _sound(name: String, place: Vector3) -> AudioStreamPlayer3D:
	var player := AudioStreamPlayer3D.new()
	var stream: AudioStreamWAV = load("res://assets/sound/%s.wav" % name).duplicate()
	stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
	stream.loop_end = int(stream.get_length() * stream.mix_rate)
	player.stream = stream
	player.position = place
	player.attenuation_filter_cutoff_hz = 9000.0
	add_child(player)
	return player


## Clouds of fine drops that rise from the pool and drift away.
func _add_spray(fall: Dictionary) -> void:
	var drop := float(fall.drop)
	if drop < 6.0:
		return
	var ahead := Vector3(fall.ahead[0], 0, -fall.ahead[1])
	var process := ParticleProcessMaterial.new()
	process.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	process.emission_box_extents = Vector3(float(fall.width) * 0.45, 1.0, 2.0)
	process.direction = Vector3(0, 0.75, -1)
	process.spread = 32.0
	process.initial_velocity_min = sqrt(drop) * 0.30
	process.initial_velocity_max = sqrt(drop) * 0.95
	process.gravity = Vector3(0, -0.12, 0)
	process.damping_min = 0.25
	process.damping_max = 0.6
	process.scale_min = drop * 0.12
	process.scale_max = drop * 0.30
	var grow := Curve.new()
	grow.add_point(Vector2(0, 0.35))
	grow.add_point(Vector2(1, 1.0))
	var growing := CurveTexture.new()
	growing.curve = grow
	process.scale_curve = growing
	var fade := Gradient.new()
	fade.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 1), Color(1, 1, 1, 0.5), Color(1, 1, 1, 0)])
	fade.offsets = PackedFloat32Array([0.0, 0.12, 0.55, 1.0])
	var fading := GradientTexture1D.new()
	fading.gradient = fade
	process.color_ramp = fading
	var puff := QuadMesh.new()
	puff.size = Vector2(2, 2)
	var material := ShaderMaterial.new()
	material.shader = load("res://shaders/mist.gdshader")
	material.set_shader_parameter("noise", Clouds.noise())
	puff.material = material
	var spray := GPUParticles3D.new()
	spray.amount = int(clampf(drop * 2.6, 24, 170))
	spray.lifetime = clampf(sqrt(drop) * 1.15, 3.0, 11.0)
	spray.preprocess = spray.lifetime
	spray.process_material = process
	spray.draw_pass_1 = puff
	spray.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	spray.visibility_aabb = AABB(Vector3(-drop * 2, -drop * 0.5, -drop * 2.5), Vector3(drop * 4, drop * 2.5, drop * 4))
	spray.visibility_range_end = maxf(drop * 40.0, 500.0)
	spray.position = Vector3(fall.x, float(fall.foot) + 0.5, -fall.y)
	spray.basis = Basis.looking_at(ahead, Vector3.UP)
	add_child(spray)


## The lowest a walker sinks into the water at a place.
func wade(x: float, z: float) -> float:
	if _count == 0 or absf(x) >= _half or absf(z) >= _half:
		return -INF
	var cell := Vector2i(((Vector2(x, z) + Vector2.ONE * _half) / (2.0 * _half) * _count).floor()).clampi(0, _count - 1)
	var level := _level[cell.y * _count + cell.x]
	return level - WADE if level > -9e4 else -INF


func follow(spot: Vector3) -> void:
	if _brook == null or _course.is_empty():
		return
	var best := Vector2.INF
	var place := Vector3.ZERO
	for i in _course.size() / 2:
		var here := _course[i * 2]
		var away := here.distance_squared_to(spot)
		if away < best.x:
			best = Vector2(away, _course[i * 2 + 1].x)
			place = here
	_brook.position = place
	_brook.volume_db = lerpf(-14.0, -2.0, clampf(best.y, 0.0, 1.0))
	var near := best.x < 8100.0
	if near != _brook.playing:
		_brook.playing = near


func _process(_delta: float) -> void:
	var lights := get_tree().get_nodes_in_group("sun")
	if _river != null and not lights.is_empty():
		var sun: DirectionalLight3D = lights[0]
		_river.set_shader_parameter("land_light", sun.light_energy * clampf(sun.global_basis.z.y, 0.0, 1.0) * 0.5 + 0.08)
