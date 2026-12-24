class_name Waterfalls
extends Node3D
## The falling water of a scene or of one square of a region, with its spray and its roar.

static var _material: ShaderMaterial


## Can be called beside the running game.
static func curtain(file: LandFile) -> ArrayMesh:
	return file.sheet("fall", {Mesh.ARRAY_NORMAL: "normal", Mesh.ARRAY_TEX_UV: "place", Mesh.ARRAY_TEX_UV2: "look"}) if file.has("fall.vertex") else null


func _init(water: ArrayMesh, falls: Array) -> void:
	if water != null:
		if _material == null:
			_material = ShaderMaterial.new()
			_material.shader = load("res://shaders/fall.gdshader")
			_material.set_shader_parameter("noise", Clouds.noise())
			_material.render_priority = 1  # after the river, which ends right behind the curtain
		var sheet := MeshInstance3D.new()
		sheet.mesh = water
		sheet.material_override = _material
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
