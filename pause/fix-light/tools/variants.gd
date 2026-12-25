extends RefCounted

static var _dimmed := {}
static var _rooms: Node

static func apply(v: String, m: Node) -> void:
	var d: Daylight = m.daylight
	var e: Environment = d.look
	d.clouds.visible = true
	d.air.visible = true
	d.sun.shadow_enabled = true
	e.ssao_enabled = false
	d.set_process(true)
	e.ssil_enabled = false
	e.ssr_enabled = v == "ssr" or v == "freshssr"
	e.sdfgi_enabled = false
	d.sun.shadow_contact_shadows_allow = true
	RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_MEDIUM, true, 0.5, 2, 50.0, 300.0)
	e.ssao_radius = 2.0
	e.ssao_intensity = 2.0
	d.eye.auto_exposure_enabled = true
	d._settling = 40
	d.brightness = float(v.trim_prefix("bright")) if v.begins_with("bright") else 1.0
	if _rooms == null:
		_rooms = load("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light/roommeter.gd").new()
		_rooms.d = d
		m.add_child(_rooms)
	_rooms.on = v.begins_with("room")
	if _rooms.on:
		_rooms.middle = float(v.trim_prefix("room"))
		d._settling = 70
	d.update()
	d.shade.set_process(v != "noshade")
	d.shade.hurry()
	if v == "noshade":
		RenderingServer.global_shader_parameter_set("shade_place", Vector4.ZERO)
	e.reflected_light_source = Environment.REFLECTION_SOURCE_BG
	d.sun.visible = true
	d.sun.directional_shadow_max_distance = 700.0
	d.sun.light_angular_distance = 0.5
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_LOW)
	for t: Node in m.world.find_children("*", "GeometryInstance3D", true, false):
		if t.get_parent().get_parent() is Trees:
			t.cast_shadow = 1
	m.get_viewport().msaa_3d = Viewport.MSAA_2X
	m.get_viewport().scaling_3d_scale = 1.0
	d.sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	m.lens.visible = true
	for part: Node in [m.world.trees, m.world.cover, m.world.models, m.world.streets, m.world.terrain, m.world.lakes, m.world.indoors, m.world.skyline]:
		if part != null:
			part.visible = v != "no_" + str(part.get_script().get_global_name() if part.get_script() != null else "land").to_lower()
	if m.world.town != null:
		m.world.town.visible = v != "no_town"
	d.sun.shadow_normal_bias = 2.0
	d.sun.shadow_bias = 0.1
	d.sun.shadow_blur = 1.0
	for t: Variant in _dimmed:
		if is_instance_valid(t):
			t.cast_shadow = _dimmed[t]
	_dimmed.clear()
	m.world.terrain.cast_shadows = 1
	if v.begins_with("cast_"):  # takes parts out of the shadow map
		for name: String in v.trim_prefix("cast_").split("+"):
			if name == "land":
				m.world.terrain.cast_shadows = 0
				continue
			for t: GeometryInstance3D in m.world.get(name).find_children("*", "GeometryInstance3D", true, false):
				if t.cast_shadow != 0:
					_dimmed[t] = t.cast_shadow
					t.cast_shadow = 0
			print(name, " ", _dimmed.size())
	for layer: Dictionary in m.world.cover._layers:
		if layer.material.shader.resource_path.ends_with("turf.gdshader"):
			layer.reach = float(v.trim_prefix("turf")) if v.begins_with("turf") else 110.0
			layer.material.set_shader_parameter("reach", layer.reach)
			m.world.cover._last = Vector2.INF
	if v.begins_with("turf") or v == "now":
		m.world.cover.follow(m.player.position, m.world.ground(m.player.position.x, m.player.position.z))
	for i: int in m.world.cover._layers.size():
		for node: Node3D in m.world.cover._layers[i].nodes.values():
			node.visible = v != "lay%d" % i
	m.get_viewport().mesh_lod_threshold = float(v.trim_prefix("lod")) if v.begins_with("lod") else 1.0
	var atlas := int(v.trim_prefix("atlas")) if v.begins_with("atlas") else 4096
	RenderingServer.directional_shadow_atlas_set_size(atlas, true)
	var cuts := {"wideA": Vector3(0.06, 0.17, 0.45), "wideB": Vector3(0.08, 0.22, 0.5)}
	var cut: Vector3 = cuts.get(v, Vector3(0.08, 0.22, 0.5))
	d.sun.directional_shadow_split_1 = cut.x
	d.sun.directional_shadow_split_2 = cut.y
	d.sun.directional_shadow_split_3 = cut.z
	d.sun.directional_shadow_blend_splits = false
	var pebbles: Dictionary = m.world.cover._layers[4]
	if not _dimmed.has("mesh") and not pebbles.has("was"):
		pebbles.was = pebbles.mesh
		pebbles.light = [GroundCover._stones(600, 10, 5, 9), GroundCover._stones(600, 6, 3, 9), GroundCover._stones(200, 5, 3, 9)]
	pebbles.steps = [7.0, 24.0] if v in ["pebA", "pebB"] else [12.0, 32.0]
	pebbles.mesh = pebbles.light if v == "pebB" else pebbles.was
	m.world.cover._last = Vector2.INF
	m.world.cover.follow(m.player.position, m.world.ground(m.player.position.x, m.player.position.z))
	if v == "bare":
		var stony: Array = m.world.cover._layers[4].material.get_shader_parameter("grows").map(func(g: Vector4) -> bool: return g.w > 0.015)
		var gone := 0
		var nodes: Dictionary = m.world.cover._layers[4].nodes
		for cell: Vector2i in nodes:
			var any := false
			for i in 25:
				var place := Vector3((cell.x + (i % 5) / 4.0) * 16.0, 0, (cell.y + (i / 5) / 4.0) * 16.0)
				for id: int in [m.world.terrain.data.get_control_base_id(place), m.world.terrain.data.get_control_overlay_id(place)]:
					any = any or id < stony.size() and stony[id]
			nodes[cell].visible = any
			gone += int(not any)
		print("bare: ", gone, " of ", nodes.size())
	if v == "now":
		print("layers ", m.world.cover._layers.map(func(l: Dictionary) -> int: return l.nodes.size()))
	m.get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED if v == "nosmaa" else Viewport.SCREEN_SPACE_AA_SMAA
	if v.begins_with("reach"):
		d.shadow_reach = float(v.trim_prefix("reach"))
	else:
		d.shadow_reach = 700.0
	e.adjustment_enabled = v != "nofilm"
	var film := LandFile.open("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light/film_old.land" if v == "oldfilm" else "res://assets/sky/film.land")
	e.adjustment_color_correction = Daylight._block(Daylight._sheets(film.raw("film"), Vector3i.ONE * int(film.about.size)))
	e.glow_enabled = v != "noglow"
	if v == "noair":
		d.air.visible = false
	match v:
		"mirror":
			var one: Shader = load("res://shaders/surface.gdshader")
			if not one.code.contains("stands_before"):
				one.code = one.code.replace("mirror = across(world, way, ground, rough);", "mirror = stands_before(across(world, way, ground, rough), world, out_there, way);")
				one.code = one.code.replace("	vec4 mirror = vec4(0.0);\n", "	vec4 mirror = vec4(0.0);\n	vec3 let_in = open_light * mix(0.2, 1.0, sky_share(world, out_there));\n")
				var at: int = one.code.find("let_in = open_light") + 25
				one.code = one.code.substr(0, at) + one.code.substr(at).replace("open_light", "let_in")
				print("let_in ", one.code.count("let_in"))
				var two: Shader = load("res://shaders/town.gdshader")
				two.code = two.code.replace("vec4 mirror = across(world, (INV_VIEW_MATRIX * vec4(reflect(eye, n), 0.0)).xyz, UV.y, rough);", "vec3 way = (INV_VIEW_MATRIX * vec4(reflect(eye, n), 0.0)).xyz;\n\t\tvec4 mirror = stands_before(across(world, way, UV.y, rough), world, mat3(INV_VIEW_MATRIX) * plain, way);")
				print("patched ", one.code.contains("stands_before("), two.code.contains("stands_before("))
		"quad", "quadbias4", "quadang3", "quadmed", "quadang3bias4", "quadbias6":
			var part := FileAccess.get_file_as_string("res://shaders/sunlight.gdshaderinc")
			for n: String in ["surface", "road", "walk", "town", "prop", "stones", "crags"]:
				_patch(load("res://shaders/%s.gdshader" % n), part)
			_patch(m.world.terrain.material.shader_override, part)
			if v.contains("bias4"):
				d.sun.shadow_normal_bias = 4.0
			if v.contains("bias6"):
				d.sun.shadow_normal_bias = 6.0
			if v.contains("ang3"):
				d.sun.light_angular_distance = 0.3
			if v.contains("med"):
				RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM)
		"far":
			m.world.backdrop.shader.code = FileAccess.get_file_as_string("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light/backdrop.gdshader")
		"pan90":
			d.set_process(false)
			d.sun.directional_shadow_pancake_size = 90.0
		"pan0":
			d.set_process(false)
			d.sun.directional_shadow_pancake_size = 0.0
		"pan20":
			d.sun.directional_shadow_pancake_size = 20.0
		"pan300":
			d.sun.directional_shadow_pancake_size = 300.0
		"pan1000":
			d.sun.directional_shadow_pancake_size = 1000.0
		"ssr", "ssrhalf":
			e.ssr_enabled = true
			e.ssr_max_steps = 64
			e.ssr_fade_in = 0.15
			e.ssr_fade_out = 2.0
			e.ssr_depth_tolerance = 0.5
			if v == "ssrhalf":
				RenderingServer.environment_set_ssr_half_size(true)
		"pond", "nopond":
			load("res://shaders/lake.gdshader").code = FileAccess.get_file_as_string("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light/lake3.gdshader" if v == "pond" else "res://shaders/lake.gdshader")
		"oldlake", "newlake":
			load("res://shaders/lake.gdshader").code = FileAccess.get_file_as_string("C:/Users/enoke/Desktop/Program/GAME/godot/shaders/lake.gdshader" if v == "oldlake" else "res://shaders/lake.gdshader")
		"ice00", "ice15", "ice08":
			d.clouds.put("icy", float(v.trim_prefix("ice")) / 100.0)
		"lamp3":
			load("res://shaders/indoors.gdshader").code = FileAccess.get_file_as_string("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light/indoors3.gdshader")
		"fresh", "freshssr":
			var rooms: Shader = load("res://shaders/indoors.gdshader")
			rooms.code = rooms.code.replace("here.b * 0.85", "here.b * 0.85%d" % (randi() % 100000))
		"split8":
			d.sun.directional_shadow_split_1 = 0.08
		"ang3":
			d.sun.light_angular_distance = 0.3
		"ang3bias4":
			d.sun.light_angular_distance = 0.3
			d.sun.shadow_normal_bias = 4.0
		"ang3med":
			d.sun.light_angular_distance = 0.3
			RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM)
		"med":
			RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM)
		"bias4":
			d.sun.shadow_normal_bias = 4.0
		"blur2":
			d.sun.shadow_blur = 2.0
		"bias2":
			d.sun.shadow_bias = 0.3
		"split":
			d.sun.directional_shadow_split_1 = 0.02
		"dist200":
			d.sun.directional_shadow_max_distance = 200.0
		"sharp":
			d.sun.light_angular_distance = 0.0
		"low":
			RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_VERY_LOW)
		"nosoup":
			for t: Node in m.world.find_children("*", "MeshInstance3D", true, false):
				if t.get_parent().get_parent() is Trees:
					t.cast_shadow = 0
		"nomany":
			for t: Node in m.world.find_children("*", "MultiMeshInstance3D", true, false):
				if t.get_parent().get_parent() is Trees:
					t.cast_shadow = 0
		"noreflect":
			e.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
		"nosun":
			d.sun.visible = false
		"fixed":
			d.eye.auto_exposure_enabled = false
		"ao6":
			e.ssao_radius = 6.0
			e.ssao_intensity = 3.0
		"energy0":
			e.ambient_light_energy = 0.0
		"half":
			e.ambient_light_color = Color.BLACK
			e.ambient_light_sky_contribution = 0.5
		"nocontact":
			d.sun.shadow_contact_shadows_allow = false
		"aofast":
			RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_VERY_LOW, true, 0.5, 1, 50.0, 300.0)
		"aolow":
			RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_LOW, true, 0.5, 2, 50.0, 300.0)
		"sdfgi":
			e.sdfgi_enabled = true
			e.sdfgi_use_occlusion = true
			e.sdfgi_cascades = 5
			e.sdfgi_min_cell_size = 0.3
		"ssil":
			e.ssil_enabled = true
		"noclouds":
			d.clouds.visible = false
			d.clouds.painting = false
		"noair":
			d.air.visible = false
		"noshadow":
			d.sun.shadow_enabled = false
		"nocorner":
			d.set_process(false)
			d.air.material_override.set_shader_parameter("corners", 0.0)
		"nomsaa":
			m.get_viewport().msaa_3d = Viewport.MSAA_DISABLED
		"soft0":
			RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_LOW)
		"noao":
			e.ssao_enabled = false
		"oldao":
			e.ssao_radius = 2.0
			e.ssao_enabled = true
		"scale50":
			m.get_viewport().scaling_3d_scale = 0.5
		"two":
			d.sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
		"nolens":
			m.lens.visible = false
		"nomist":
			d._mist.x = 0.0
			RenderingServer.global_shader_parameter_set("air_mist", d._mist)
		"nofalls":
			for part: Node in m.world.find_children("*", "", true, false):
				if part.get_script() != null and part.get_script().resource_path.get_file() in ["waterfalls.gd", "streams.gd"]:
					part.visible = false
		"mark":
			var code: String = m.world.terrain.material.shader_override.code
			var end := code.rfind("}")
			var fresh := Shader.new()
			fresh.code = code.substr(0, end) + """
	if (any(isnan(colour)) || any(isinf(colour))) { ALBEDO = vec3(0.0); EMISSION = vec3(5.0, 0.0, 0.0); }
	if (any(isnan(NORMAL)) || any(isinf(NORMAL))) { NORMAL = vec3(0.0, 0.0, 1.0); EMISSION = vec3(0.0, 5.0, 0.0); }
	if (isnan(ROUGHNESS) || isnan(AO) || isnan(SPECULAR) || isnan(AO_LIGHT_AFFECT)) { ROUGHNESS = 1.0; AO = 1.0; AO_LIGHT_AFFECT = 0.0; SPECULAR = 0.0; EMISSION = vec3(0.0, 0.0, 5.0); }
}
"""
			m.world.terrain.material.shader_override = fresh


static var _old := {}

static func _patch(sh: Shader, part: String) -> void:
	if not _old.has(sh):
		_old[sh] = sh.code
	var code: String = _old[sh]
	var at := code.find("\nvoid vertex()")
	var end := code.rstrip("\n ").length() - 1
	sh.code = code.substr(0, at) + "\n" + part + "\n" + code.substr(at, end - at) + "\tpolish = SPECULAR;\n}\n"
