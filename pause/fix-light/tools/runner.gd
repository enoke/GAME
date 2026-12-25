extends "res://scripts/main.gd"
## --scene --at (as in look) --variants=a,b --out ; test pictures with several settings in one run

var o: Dictionary
var cards: Array[MeshInstance3D] = []
var probe: Script
var exact := {}  ## place and aim of a camera in a house, whatever the ground does

func _ready() -> void:
	o = _options()
	probe = load("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light/variants.gd")
	Quality.level = int(o.get("quality", 1))
	add_child(daylight)
	Quality.apply(get_viewport(), daylight)
	Lens.scatter(daylight.look)
	add_child(player)
	if not o.has("nolens"):
		add_child(lens)
	photograph.player = player
	photograph.daylight = daylight
	photograph.alone = false
	add_child(photograph)
	_add_hud()
	title.get_parent().visible = false
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var held := []
	if o.has("fresh"):  # as on a computer that has never seen these shaders
		for name: String in str(o.fresh).split(","):
			var made: Shader = load("res://shaders/%s.gdshader" % name)
			var at := made.code.rfind("ROUGHNESS =")
			made.code = made.code.substr(0, at) + "ALBEDO *= 0.9999%d;\n\t" % (randi() % 100000) + made.code.substr(at)
			held.append(made)
	if o.has("weigh"):
		weigh("start")
		await get_tree().create_timer(3.0).timeout
		weigh("title")
	print("loaded ", await travel(o.scene))
	if o.has("weigh"):
		player.set_physics_process(false)
		weigh("loaded")
		await get_tree().create_timer(4.0).timeout
		weigh("4 s later")
	var counts := func() -> Array: return range(5).map(func(i: int) -> int: return RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_CANVAS + i))
	print("pipelines ", counts.call())
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	if o.at == "auto":  # from where a visit starts, twelve times of day, both seasons, all kinds of weather
		var way := -player.camera.global_basis.z
		var list := []
		for i in 12:
			list.append("%s%02d,%.1f,1.7,%.1f,%.1f,3,%.1f,%.1f,%d,%d,60" % [o.scene, i, player.position.x, player.position.z, player.position.x + way.x * 100.0, player.position.z + way.z * 100.0, [6.0, 9.0, 12.0, 17.0, 18.5, 22.0][i % 6], [0, 1, 2, 3, 4, 0, 1, 2, 3, 0, 1, 2][i], 7 if i < 6 else 1])
		o.at = ";".join(list)
	for spot: String in str(o.at).split(";", false):
		var part := spot.split(",")
		if part[1].begins_with("@"):  # name,@house,metres before its door,metres to the side,hour,weather,month,fov
			for house: Dictionary in world.indoors.houses:
				if house.entry.name == part[1].substr(1):
					var tour: Array = LandFile.open(house.path).about.tour
					var door: Vector3 = house.place * Vector3(tour[0][0], tour[0][2], -tour[0][1])
					var inner: Vector3 = house.place * Vector3(tour[1][0], tour[1][2], -tour[1][1])
					var out := Vector3(door.x - inner.x, 0, door.z - inner.z).normalized()
					var at := door + out * float(part[2]) + out.cross(Vector3.UP) * float(part[3])
					spot = "%s,%f,1.7,%f,%f,2.5,%f,%s" % [part[0], at.x, at.z, inner.x, inner.z, ",".join(part.slice(4))]
					print(spot)
			part = spot.split(",")
		if part[1].begins_with("#"):  # name,#house,floor,x,y,height,direction,pitch,hour,weather,month,fov
			for house: Dictionary in world.indoors.houses:
				if house.entry.key == part[1].substr(1):
					var about: Dictionary = LandFile.open(house.path).about
					var z := 0.0
					for storey: Dictionary in about.levels:
						if int(storey.floor) == int(part[2]):
							z = storey.z
					var eye: Vector3 = house.place * Vector3(float(part[3]), z + float(part[5]), -float(part[4]))
					var way := deg_to_rad(float(part[6]))
					var to: Vector3 = eye + house.place.basis * Vector3(cos(way), tan(deg_to_rad(float(part[7]))), -sin(way)) * 10.0
					exact[part[0]] = [eye, to]
					spot = "%s,%f,%f,%f,%f,%f,%f,%s" % [part[0], eye.x, eye.y - world.ground(eye.x, eye.z), eye.z, to.x, to.y - world.ground(to.x, to.z), to.z, ",".join(part.slice(8))]
			part = spot.split(",")
		var n: Array[float] = []
		for v in part.slice(1):
			n.append(float(v))
		daylight.indoors = o.has("rooms")
		player.camera.fov = n[9] if n.size() > 9 else 68.0
		for variant: String in str(o.get("variants", "now")).split(","):
			daylight.hour = n[6]
			daylight.weather = int(n[7]) if n.size() > 7 else 0
			daylight.month = int(n[8]) if n.size() > 8 else 7
			await view(part[0], variant, Vector3(n[0], n[1], n[2]), Vector3(n[3], n[4], n[5]))
	quit_now()

func weigh(what: String) -> void:
	print("%s %s: memory %.0f MB, video %.0f MB (textures %.0f, buffers %.0f), objects %d, resources %d" % [Time.get_time_string_from_system(), what, OS.get_static_memory_usage() / 1048576.0,
		Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1048576.0,
		Performance.get_monitor(Performance.OBJECT_COUNT), Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT)])

func quit_now() -> void:
	get_tree().quit()

func _physics_process(_d: float) -> void:
	pass

func _process(_d: float) -> void:
	pass

func frames(k: int) -> void:
	for i in k:
		await get_tree().process_frame

func view(name: String, variant: String, from: Vector3, to: Vector3) -> void:
	player.set_physics_process(false)
	world.follow(from, true)
	var base: float = world.ground(from.x, from.z)
	player.position = Vector3(from.x, base + from.y - player.EYE, from.z)
	player.rotation = Vector3.ZERO
	player.camera.look_at(Vector3(to.x, world.ground(to.x, to.z) + to.y, to.z))
	if exact.has(name):
		player.position += exact[name][0] - player.camera.global_position
		player.camera.look_at(exact[name][1])
		print(name, " moved, eye at ", player.camera.global_position, " ground ", base)
	world.follow(player.camera.global_position, true)
	daylight.seen_from(player.camera.global_position.y, base, true)
	daylight.update()
	probe.call("apply", variant, self)
	world.follow(player.camera.global_position)
	if o.has("cards"):
		put_cards()
	await frames(int(o.get("wait", 24)))
	var t := 0.0
	var c := 0.0
	var began_at := Time.get_ticks_usec()
	if o.has("time"):
		for i in 60:
			await get_tree().process_frame
			t += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
			c += RenderingServer.viewport_get_measured_render_time_cpu(get_viewport().get_viewport_rid()) + RenderingServer.get_frame_setup_time_cpu()
	var frame := (Time.get_ticks_usec() - began_at) / 60000.0
	await RenderingServer.frame_post_draw
	print("pipelines ", range(5).map(func(i: int) -> int: return RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_CANVAS + i)))
	if o.has("dump"):
		for part in [["above", daylight.shade._above], ["map", daylight.shade._map]]:
			var im: Image = part[1].get_texture().get_image()
			print(part[0], " format ", im.get_format(), " ", im.get_size())
			var f := FileAccess.open(str(o.out).path_join("%s_%s.raw" % [name, part[0]]), FileAccess.WRITE)
			f.store_buffer(im.get_data())
			f.close()
	var picture := get_viewport().get_texture().get_image()
	if o.has("photo"):
		picture.save_jpg(str(o.out).path_join("%s_%s.jpg" % [name, variant]), 0.93)
		var began := Time.get_ticks_msec()
		picture = await photograph.take(get_viewport().size * int(o.photo), int(o.get("frames", 96)))
		variant += "_photo"
		print("photo took ", Time.get_ticks_msec() - began, " ms ", picture.get_size())
	picture.save_jpg(str(o.out).path_join("%s_%s.jpg" % [name, variant]), 0.93)
	print("%s %s  alt %.1f  gpu %.2f ms  cpu %.2f ms  frame %.2f ms  draws %d" % [name, variant, daylight.altitude, t / 60.0, c / 60.0, frame, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])
	if o.has("cards"):
		read_cards(picture)

## Grey cards of 18 % : up, towards the sun (upright), away from the sun (upright, in the sun's shade), and a white one up.
func put_cards() -> void:
	if cards.is_empty():
		for i in 5:
			var m := MeshInstance3D.new()
			var q := QuadMesh.new()
			q.size = Vector2.ONE * 0.16
			m.mesh = q
			var s := StandardMaterial3D.new()
			var a: float = [0.18, 0.18, 0.18, 0.9, 0.0][i]
			s.albedo_color = Color(a, a, a).linear_to_srgb()
			s.roughness = 1.0
			s.metallic_specular = 0.0
			s.cull_mode = BaseMaterial3D.CULL_DISABLED
			m.material_override = s
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(m)
			cards.append(m)
	var cam := player.camera.global_transform
	var s := daylight.sun.basis.z
	var flat := Vector3(s.x, 0, s.z).normalized()
	for i in 5:
		var at := cam * Vector3((i - 2) * 0.22, -0.36, -1.0)
		var normal: Vector3 = [Vector3.UP, flat, -flat, Vector3.UP, Vector3.UP][i]
		cards[i].global_transform = Transform3D(Basis.looking_at(-normal, Vector3.FORWARD if absf(normal.y) > 0.9 else Vector3.UP), at)

func read_cards(p: Image) -> void:
	var line := "   cards up/sunward/away/white/black:"
	for c in cards:
		var at := player.camera.unproject_position(c.global_position) / get_viewport().get_visible_rect().size * Vector2(p.get_size())
		var sum := Color(0, 0, 0)
		var n := 0
		for y in range(-2, 3):
			for x in range(-2, 3):
				var q := Vector2i(at) + Vector2i(x, y)
				if Rect2i(Vector2i.ZERO, p.get_size()).has_point(q):
					sum += p.get_pixelv(q)
					n += 1
		sum /= maxf(n, 1)
		line += "  %.2f %.2f %.2f |" % [sum.r, sum.g, sum.b]
	print(line)
