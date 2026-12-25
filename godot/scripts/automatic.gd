extends Node
## Unattended checks: screenshots, a walk, a frame-rate run and a scene change.
## godot --path godot -- --automatic --scene=skogafoss --out=<folder> --tasks=shots,walk,bench,switch

var options: Dictionary
var main: Node3D
var failures := 0


func _ready() -> void:
	if options.has("quality"):
		Quality.level = int(options.quality)
		Quality.apply(get_viewport(), main.daylight)
	main.photograph.alone = false
	main.album = str(options.get("out", "user://"))
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var scene: String = options.get("scene", "skogafoss")
	var started := Time.get_ticks_msec()
	_check("scene loads", await main.travel(scene))
	print("load time: %d ms, memory %.0f MB, at most %.0f MB" % [Time.get_ticks_msec() - started, OS.get_static_memory_usage() / 1048576.0, OS.get_static_memory_peak_usage() / 1048576.0])
	main.title.get_parent().visible = not options.has("clean")
	print("gpu: ", RenderingServer.get_video_adapter_name(), "  viewport: ", get_viewport().get_visible_rect().size)
	for task: String in str(options.get("tasks", "shots")).split(","):
		print("== ", task)
		main.player.edges.clear()
		main.player.record_edges = true
		await call("_" + task)
		main.player.record_edges = false
		if not main.player.edges.is_empty():
			_check("no edge above 15 cm on the way, found %d" % main.player.edges.size(), false)
			for at: Vector3 in main.player.edges:
				print("  edge at (x, height, z) (%.2f, %.2f, %.2f)" % [at.x, at.y, at.z])
	print("RESULT ", "OK" if failures == 0 else "%d FAILED" % failures)
	get_tree().quit(0 if failures == 0 else 1)


func _check(label: String, passed: bool) -> void:
	print("  ", "ok   " if passed else "FAIL ", label)
	if not passed:
		failures += 1


func _frames(count: int) -> void:
	for i in count:
		await get_tree().process_frame


func _save(name: String) -> void:
	await _frames(24)
	if options.has("measure"):
		await _cost("here")
		var part: Node3D = main.world.get(options.without) if options.has("without") else null
		if part != null:
			part.visible = false
			await _cost("without " + options.without)
			part.visible = true
	await RenderingServer.frame_post_draw
	var path := str(options.get("out", "user://")).path_join(name)
	var picture: Image = await main.photograph.take(get_viewport().size * (2 if options.has("large") else 1), int(options.get("frames", 64))) if Quality.level == 2 else get_viewport().get_texture().get_image()
	_check("saved " + name, (picture.save_jpg(path + ".jpg", 0.93) if options.has("clean") else picture.save_png(path + ".png")) == OK)


## What a frame costs where the camera stands. --measure asks for it with every picture, --without=skyline once more without that part of the world.
func _cost(what: String) -> void:
	var screen := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(screen, true)
	await _frames(30)
	var card := 0.0
	var drawing := 0.0
	var began := Time.get_ticks_usec()
	for i in 150:
		await get_tree().process_frame
		card += RenderingServer.viewport_get_measured_render_time_gpu(screen) / 150.0
		drawing += (RenderingServer.viewport_get_measured_render_time_cpu(screen) + RenderingServer.get_frame_setup_time_cpu()) / 150.0
	print("    %s: %.1f ms a frame, card %.2f, drawing %.2f, triangles %.2f M, draw calls %d" % [what, (Time.get_ticks_usec() - began) / 150000.0, card, drawing,
		Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])


func _view(name: String, from: Vector3, to: Vector3) -> void:
	var player: Player = main.player
	player.set_physics_process(false)
	main.world.follow(from, true)
	var base: float = main.world.ground(from.x, from.z)
	player.position = Vector3(from.x, base + from.y, from.z)
	player.rotation = Vector3.ZERO
	player.camera.look_at(Vector3(to.x, main.world.ground(to.x, to.z) + to.y, to.z))
	main.world.follow(player.camera.global_position, true)
	main.daylight.seen_from(player.camera.global_position.y, main.world.ground(player.position.x, player.position.z), true)
	await _save(name)
	player.camera.rotation = Vector3.ZERO


## Pictures from chosen spots: --at="name,x,height,z,x,height,z[,hour[,weather[,month[,fov]]]];..." from one point to another, heights above
## ground. --clean leaves out the writing on the screen and saves .jpg, for comparing with photographs.
func _look() -> void:
	for spot: String in str(options.get("at", "")).split(";", false):
		var part := spot.split(",")
		var n: Array[float] = []
		for value in part.slice(1):
			n.append(float(value))
		if n.size() > 6:
			main.daylight.hour = n[6]
			main.daylight.weather = int(n[7]) if n.size() > 7 else 0
			main.daylight.month = int(n[8]) if n.size() > 8 else main.daylight.month
			main.daylight.update()
		main.player.camera.fov = n[9] if n.size() > 9 else 68.0
		await _view(part[0], Vector3(n[0], n[1], n[2]), Vector3(n[3], n[4], n[5]))
	main.daylight.arrive(main.daylight.latitude)


## Pictures inside houses: --inside="name,house,floor,x,y,height,direction,pitch[,hour[,weather]];..." in metres and degrees of the house.
func _inside() -> void:
	var player: Player = main.player
	player.set_physics_process(false)
	for shot: String in str(options.get("inside", "")).split(";", false):
		var part := shot.split(",")
		var house := _house(part[1])
		if house.is_empty():
			_check("house " + part[1], false)
			continue
		var n: Array[float] = []
		for value in part.slice(2):
			n.append(float(value))
		if n.size() > 6:
			main.daylight.hour = n[6]
			main.daylight.weather = int(n[7]) if n.size() > 7 else 0
			main.daylight.update()
		var about: Dictionary = LandFile.open(house.path).about
		var z := 0.0
		for storey: Dictionary in about.levels:
			if int(storey.floor) == int(n[0]):
				z = storey.z
		var eye: Vector3 = house.place * Vector3(n[1], z + n[3], -n[2])
		var ahead: Vector3 = house.place.basis * Vector3(cos(deg_to_rad(n[4])), tan(deg_to_rad(n[5])), -sin(deg_to_rad(n[4])))
		player.position = eye - Vector3.UP * Player.EYE
		player.rotation = Vector3.ZERO
		player.camera.look_at(eye + ahead)
		main.world.follow(eye, true)
		main.daylight.seen_from(eye.y, main.world.ground(eye.x, eye.z), true)
		await _save(part[0])
		print("    ", main.world.indoors.where())
		player.camera.rotation = Vector3.ZERO
	main.daylight.arrive(main.daylight.latitude)


func _house(name: String) -> Dictionary:
	for house: Dictionary in main.world.indoors.houses:
		if house.entry.name == name or house.entry.key == name:
			return house
	return {}


## Frame rate on the way through houses, from the street to the top storey. --houses=name,name
func _visit() -> void:
	for name in str(options.get("houses", "")).split(",", false):
		var house := _house(name)
		if house.is_empty():
			_check("house " + name, false)
			continue
		var tour: Array = LandFile.open(house.path).about.tour
		var way := Curve3D.new()
		var first: Vector3 = house.place * Vector3(tour[0][0], tour[0][2], -tour[0][1])
		var second: Vector3 = house.place * Vector3(tour[1][0], tour[1][2], -tour[1][1])
		way.add_point(first + (first - second).normalized() * 45.0)
		for step: Array in tour:
			way.add_point(house.place * Vector3(step[0], step[2], -step[1]))
		var long := way.get_baked_length()
		await _time_way("%s, %d m" % [name, long], long / 3.0, func(t: float) -> Array:
			var at := way.sample_baked(t * long)
			var ahead := way.sample_baked(minf(t * long + 0.8, long)) - at
			return [Vector2(at.x, at.z), atan2(-ahead.x, -ahead.z), at.y])


## Takes every lift of a house from its lowest storey to its highest and steps out there. Returns how many did not work.
func _lifts(house: Dictionary) -> int:
	var player: Player = main.player
	var indoors: Indoors = main.world.indoors
	var about: Dictionary = LandFile.open(house.path).about
	var bad := 0
	for lift: Dictionary in about.get("lifts", []):
		var out := Vector3(cos(lift.face), 0, -sin(lift.face))
		var door := Vector3(lift.at[0], about.levels[int(lift.stops[0])].z, -lift.at[1])
		player.position = house.place * (door - out * 1.0 + Vector3.UP * 0.05)
		player.velocity = Vector3.ZERO
		main.world.follow(player.position + Vector3.UP * Player.EYE, true)
		for i in 60:
			await get_tree().physics_frame
		indoors.call_lift(int(lift.stops[-1]))
		if options.has("trace"):
			print("    lift of %s: %s" % [house.entry.name, "called" if not indoors.ride.lift.is_empty() else "player is not in it: %s in %s, storey %d" % [house.back * player.position, indoors.here.get("entry", {}).get("name", "no house"), indoors.storey]])
		for i in 480 * 30:
			await get_tree().physics_frame
			if indoors.ride.is_empty():
				break
		for i in 240:  # the door opens with the next frame
			await get_tree().physics_frame
		var goal: Vector3 = house.place.basis * out
		player.rotation.y = atan2(-goal.x, -goal.z)
		_press(KEY_W, true)
		for i in 200:
			await get_tree().physics_frame
			if options.has("trace") and i % 12 == 0:
				var spot: Vector3 = house.back * player.position
				var touch := player.get_last_slide_collision()
				print("    out of the lift: (%.2f, %.2f) height %.2f, storeys %s, touching %s" % [spot.x, -spot.z, spot.y, house.storeys.keys(), touch.get_collider().get_path() if touch != null and touch.get_collider() != null else "nothing"])
		_press(KEY_W, false)
		for i in 3:
			await get_tree().process_frame
		var at: Vector3 = house.back * player.position
		if absf(at.y - float(about.levels[int(lift.stops[-1])].z)) > 0.5 or (at - door).dot(out) < 0.4:
			bad += 1
			print("  %s: the lift at (%.1f, %.1f) ends at (%.1f, %.1f) height %.2f instead of %.2f" % [house.entry.name, lift.at[0], lift.at[1], at.x, -at.z, at.y, about.levels[int(lift.stops[-1])].z])
	return bad


## Walks through houses with the key for forward held down: in at the door, into a room, up all stairs, and with --back down again and out. --houses=name,name or nothing for all.
## --tours=file.json gives longer ways: {key: {tour, from: where to start outside, rooms: steps that enter a room, jumps: steps that no way leads to}}.
func _indoors() -> void:
	var player: Player = main.player
	var chosen: Array = main.world.indoors.houses
	if options.has("houses"):
		chosen = chosen.filter(func(house: Dictionary) -> bool: return house.entry.name in str(options.houses).split(","))
	var routes: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(options.tours)) if options.has("tours") else {}
	if options.has("tours"):
		chosen = chosen.filter(func(house: Dictionary) -> bool: return routes.has(house.entry.key))
	Engine.time_scale = 6.0
	Engine.physics_ticks_per_second = 480
	Engine.max_physics_steps_per_frame = 48
	player.set_physics_process(true)  # the pictures taken before may have stopped it
	var bad := 0
	var metres := 0.0
	var tops := 0
	for house: Dictionary in chosen:
		var route: Dictionary = routes.get(house.entry.key, {"tour": LandFile.open(house.path).about.tour, "rooms": [], "jumps": []})
		var tour: Array = route.tour
		if tour.is_empty():
			bad += 1
			print("  no way into ", house.entry.name)
			continue
		var first: Vector3 = house.place * Vector3(tour[0][0], tour[0][2], -tour[0][1])
		var outside: Variant = route.get("from")
		if outside != null:
			first = Vector3(outside[0], main.world.ground(outside[0], -outside[1]), -outside[1])
		main.world.follow(first + Vector3.UP * Player.EYE, true)
		player.place(first.x, first.z, 0.0)
		player.position.y = maxf(player.position.y, first.y + 0.2)
		var stuck := 0
		for i in 30:
			await get_tree().physics_frame
		_press(KEY_W, true)
		var before := player.position
		var steps: Array = tour.slice(1 if outside == null else 0)
		var entered := 0
		var top: float = steps.map(func(step: Array) -> float: return step[2]).max()
		var climbed := false
		if options.has("back"):
			var home: Array = tour.slice(0, -1)
			home.reverse()
			steps.append_array(home)
		for number in steps.size():
			var step: Array = steps[number]
			if not Input.is_action_pressed("forward"):
				_press(KEY_W, true)  # all keys are let go when another window takes the focus; twice in a row would mean running
			var here := float(number + tour.size() - steps.size())  # which step of the way, for ways without --back
			var goal: Vector3 = house.place * Vector3(step[0], step[2], -step[1])
			if here in route.jumps:
				main.world.follow(goal + Vector3.UP * Player.EYE, true)
				for wait in 2:
					await get_tree().physics_frame  # until the floor of the other storey carries
				player.position = goal + Vector3.UP * 0.05
				player.velocity = Vector3.ZERO
			var budget := int(480.0 / 6.0 * (Vector2(goal.x - player.position.x, goal.z - player.position.z).length() / 2.4 + 1.6))
			var there := false
			for i in budget:
				var way := goal - player.position
				if Vector2(way.x, way.z).length() < 0.22 and absf(way.y) < 1.0:
					there = true
					break
				player.rotation.y = atan2(-way.x, -way.z)
				await get_tree().physics_frame
				if options.has("trace") and i % 12 == 0:  # to find out why somebody gets stuck
					print("    (%.2f, %.2f) height %.2f, to (%.2f, %.2f, %.2f), storeys %s" % [player.position.x, -player.position.z, player.position.y, goal.x, -goal.z, goal.y, house.storeys.keys()])
			metres += before.distance_to(goal)
			before = goal
			entered += 1 if there and here in route.rooms else 0
			if there and stuck == 0 and step[2] > top - 0.1 and not climbed:
				climbed = true
				tops += 1
			if not there:
				stuck += 1
				var at: Vector3 = house.back * player.position
				if stuck < 4 or not route.rooms.is_empty():
					print("  %s: stuck at (%.1f, %.1f) height %.2f before (%.1f, %.1f) height %.2f" % [house.entry.name, at.x, -at.z, at.y, step[0], step[1], step[2]])
				player.position = goal + Vector3.UP * 0.05
				player.velocity = Vector3.ZERO
		if not route.rooms.is_empty():
			print("  %s %s: entered %d of %d rooms, stuck %d times" % [house.entry.name, house.entry.key.left(4), entered, int(route.there), stuck])
		_press(KEY_W, false)
		for i in 3:
			await get_tree().process_frame  # the key is up with the next frame, that is many steps later here
		stuck += await _lifts(house)
		bad += 1 if stuck > 0 else 0
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 120
	_check("walked %.0f m through %d houses, the highest storey reached on foot in %d, stuck in %d" % [metres, chosen.size(), tops, bad], bad == 0)


func _shots() -> void:
	var spawn: Dictionary = main.world.package.info.spawn
	await _save("1_spawn")
	var limit: float = main.world.half_extent() - 100.0
	await _view("2_overview", Vector3(clampf(spawn.x * 3.0, -limit, limit), 140, clampf(-spawn.y * 3.0, -limit, limit)), Vector3.ZERO)
	await _view("3_top", Vector3(40, 3, 60), Vector3(-300, 0, 1500))
	await _view("4_inland", Vector3(-200, 60, 500), Vector3(600, 0, -1900))
	main.player.place(spawn.x, -spawn.y, spawn.heading)
	main.player.set_physics_process(true)


## Out and back in the three directions that can be walked furthest, up to 120 m, and lie apart from each other.
func _routes(start: Vector2) -> Array:
	var space := get_viewport().find_world_3d().direct_space_state
	main.world.follow(Vector3(start.x, main.world.ground(start.x, start.y), start.y), true)
	await get_tree().physics_frame
	await get_tree().physics_frame
	var options := []
	var ball := SphereShape3D.new()
	ball.radius = 0.4  # low walls stop a walker as well
	for i in 36:
		var way := Vector2.from_angle(i * TAU / 36)
		var steepest := 0.0
		var reach := 0.0
		for d in range(0, 120, 2):
			var a := start + way * d
			var b := a + way * 2.0
			if d % 16 == 0:  # only trees around the player are solid
				main.world.trees.solidify(Vector3(a.x, 0.0, a.y))
				await get_tree().physics_frame
			var steep := absf(main.world.ground(b.x, b.y) - main.world.ground(a.x, a.y)) / 2.0
			for side: float in [-0.55, 0.0, 0.55]:  # as wide as a walker who turned round half a metre too early
				var shift := way.orthogonal() * side
				var path := PhysicsShapeQueryParameters3D.new()
				path.shape = ball
				path.exclude = [main.player.get_rid()]
				path.transform.origin = Vector3(a.x + shift.x, main.world.ground(a.x, a.y) + 0.95, a.y + shift.y)
				path.motion = Vector3(b.x + shift.x, main.world.ground(b.x, b.y) + 0.95, b.y + shift.y) - path.transform.origin
				if space.cast_motion(path)[0] < 1.0:
					steep = 9.0  # a wall, a trunk or a lamp is in the way
			# The player climbs 52 degrees. A path across a steeper side is no path either.
			var aside := way.orthogonal() * 1.0
			var across := absf(main.world.ground(b.x + aside.x, b.y + aside.y) - main.world.ground(b.x - aside.x, b.y - aside.y)) / 2.0
			if steep > 0.75 or Vector2(steep, across).length() > 1.0:
				reach -= 4.0
				break
			steepest = maxf(steepest, steep)
			reach = d + 2.0
		options.append([reach, steepest, way])
	options.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0] or (a[0] == b[0] and a[1] < b[1]))
	var goals: Array[Vector2] = []
	var chosen: Array[Vector2] = []
	for option: Array in options:
		var way: Vector2 = option[2]
		if chosen.size() < 3 and option[0] >= 10.0 and chosen.all(func(c: Vector2) -> bool: return absf(c.angle_to(way)) > 0.6):
			chosen.append(way)
			goals.append_array([start + way * option[0], start])
			print("  route of %.0f m towards %.0f degrees, steepest %.0f degrees" % [option[0], rad_to_deg(way.angle()), rad_to_deg(atan(option[1]))])
	_check("there is somewhere to walk", not goals.is_empty())
	return goals


func _walk() -> void:
	var player: Player = main.player
	var spawn: Dictionary = main.world.package.info.spawn
	player.place(spawn.x, -spawn.y, spawn.heading)
	Engine.time_scale = 4.0
	Engine.physics_ticks_per_second = 360
	Engine.max_physics_steps_per_frame = 32
	player.rescues = 0
	var worst := 0.0
	var worst_note := ""
	var start := Vector2(spawn.x, -spawn.y)
	for goal: Vector2 in await _routes(start):
		player.walk_to = goal
		var here := Vector2.ZERO
		for i in 360 * 60:
			await get_tree().physics_frame
			var spot := player.position
			var depth: float = spot.y - main.world.ground(spot.x, spot.z)
			if depth < worst:
				var query := PhysicsRayQueryParameters3D.create(spot + Vector3.UP * 20, spot + Vector3.DOWN * 20)
				query.exclude = [player.get_rid()]
				var hit := player.get_world_3d().direct_space_state.intersect_ray(query)
				# On a sharp edge ground() and the triangles of the terrain differ. What counts is the solid surface.
				if hit:
					depth = maxf(depth, spot.y - hit.position.y)
				if depth >= worst:
					continue
				worst = depth
				worst_note = "at (%.1f, %.1f): body %.2f, ground() %.2f, collision surface %.2f, floor angle %.0f" % [
					spot.x, spot.z, spot.y, spot.y - depth, hit.position.y if hit else NAN, rad_to_deg(player.get_floor_angle())]
			here = Vector2(player.position.x, player.position.z)
			if here.distance_to(goal) < 0.5:
				break
		_check("walked to (%d, %d), stopped %.1f m away" % [goal.x, goal.y, here.distance_to(goal)], here.distance_to(goal) < 4.0)
		if here.distance_to(goal) >= 4.0:
			print("  stands at (%.1f, %.1f, %.1f), ground %.1f" % [here.x, player.position.y, here.y, main.world.ground(here.x, here.y)])
			for i in player.get_slide_collision_count():
				var hit := player.get_slide_collision(i)
				print("    against ", hit.get_collider(), " at ", hit.get_position(), " facing ", hit.get_normal(), " part of ", hit.get_collider().get_parent().name if hit.get_collider() is Node else "")
			break
	player.walk_to = null
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 120
	print("  deepest ", worst_note)
	_check("never fell through (deepest %.2f m, rescues %d)" % [worst, player.rescues], worst > -0.15 and player.rescues <= (1 if main.world is RegionWorld else 0))


## Walks along the places in --trail and says where it got stuck. A little to the side is tried before giving up.
func _trail() -> void:
	var player: Player = main.player
	var goals := []
	for spot: String in str(options.get("trail", "")).split(";", false):
		goals.append(Vector2(float(spot.split(",")[0]), float(spot.split(",")[1])))
	main.world.follow(Vector3(goals[0].x, 0, goals[0].y), true)
	player.place(goals[0].x, goals[0].y, 0.0)
	Engine.time_scale = 3.0
	Engine.physics_ticks_per_second = 360
	Engine.max_physics_steps_per_frame = 32
	var stuck := 0
	var walked := 0.0
	for goal: Vector2 in goals:
		var here := Vector2(player.position.x, player.position.z)
		walked += here.distance_to(goal)
		var budget := int(360 * (here.distance_to(goal) / 6.0 + 1.5))
		for aside: float in [0.0, 2.5, -2.5]:
			var way := (goal - here).normalized().orthogonal() * aside
			if aside != 0.0:
				player.walk_to = Vector2(player.position.x, player.position.z) + way
				for i in 150:
					await get_tree().physics_frame
			player.walk_to = goal
			for i in budget:
				await get_tree().physics_frame
				if Vector2(player.position.x, player.position.z).distance_to(goal) < 1.5:
					break
			if Vector2(player.position.x, player.position.z).distance_to(goal) < 3.0:
				break
		here = Vector2(player.position.x, player.position.z)
		if here.distance_to(goal) >= 3.0:
			stuck += 1
			print("  stuck at (%.1f, %.1f, %.1f), %.1f m before (%.1f, %.1f)" % [here.x, player.position.y, here.y, here.distance_to(goal), goal.x, goal.y])
			for i in player.get_slide_collision_count():
				print("    against ", player.get_slide_collision(i).get_collider(), " facing ", player.get_slide_collision(i).get_normal())
			player.place(goal.x, goal.y, 0.0)
	player.walk_to = null
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 120
	_check("walked the trail of %.0f m, stuck %d times" % [walked, stuck], stuck == 0)


## Whether a person gets from each door to its road past everything that stands there: trees, cars, fences, lamps. Same file as for "doors".
## It searches the solid world itself from the door outwards, in steps of 40 cm.
func _reach() -> void:
	var ways: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(str(options.get("doors", ""))))
	var reached := 0
	for key: String in ways:
		var way: Array = ways[key].way
		var door := Vector3(way[-1][0], way[-1][2], -way[-1][1])
		var road := Vector3(way[0][0], way[0][2], -way[0][1])
		var found: Dictionary = await _way_out(door, road)
		reached += int(found.free)
		if not found.free:
			print("  shut %s %s door (%.1f, %.1f, %.1f) road (%.1f, %.1f, %.1f): %d spots reached, the nearest (%.1f, %.1f, %.1f) against %s" % [ways[key].name, key.left(4),
					door.x, door.y, door.z, road.x, road.y, road.z, found.spots, found.nearest.x, found.nearest.y, found.nearest.z, found.against])
	_check("%d of %d doors can be reached from a road" % [reached, ways.size()], reached == ways.size())


func _way_out(door: Vector3, road: Vector3) -> Dictionary:
	const CELL := 0.4
	var space: PhysicsDirectSpaceState3D = main.player.get_world_3d().direct_space_state
	var body := CapsuleShape3D.new()
	body.radius = 0.33
	body.height = 1.8 - Player.KERB
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = body
	query.exclude = [main.player.get_rid()]
	var floor_at := func(x: float, z: float, from: float) -> float:
		var ray := PhysicsRayQueryParameters3D.create(Vector3(x, from + 0.75, z), Vector3(x, from - 0.75, z))
		ray.exclude = query.exclude
		var hit := space.intersect_ray(ray)
		return hit.position.y if not hit.is_empty() and hit.normal.y > cos(deg_to_rad(52.0)) else INF
	var middle := door
	main.player.set_physics_process(false)
	main.player.position = door + Vector3.UP * 60.0
	main.world.follow(door + Vector3.UP * Player.EYE, true)
	for i in 6:
		await get_tree().physics_frame
	var height := {}
	var open := {}  # place -> length of the way so far
	var closed := {}
	var against := {}
	for x in range(-2, 3):
		for y in range(-2, 3):
			var at: float = floor_at.call(door.x + x * CELL, door.z + y * CELL, door.y)
			if at != INF:
				height[Vector2i(x, y)] = at
				open[Vector2i(x, y)] = 0.0
	var heap := []
	for spot: Vector2i in open:
		heap.append([Vector2(door.x + spot.x * CELL - road.x, door.z + spot.y * CELL - road.z).length(), spot])
	var nearest := door
	while not heap.is_empty() and closed.size() < 12000:
		var top: Array = heap[0]
		var last: Array = heap.pop_back()
		if not heap.is_empty():
			heap[0] = last
			_sift(heap)
		var spot: Vector2i = top[1]
		if closed.has(spot):
			continue
		closed[spot] = true
		var here := Vector3(door.x + spot.x * CELL, height[spot], door.z + spot.y * CELL)
		if Vector2(here.x - road.x, here.z - road.z).length() < Vector2(nearest.x - road.x, nearest.z - road.z).length():
			nearest = here
		if Vector2(here.x - road.x, here.z - road.z).length() < 1.5 and absf(here.y - road.y) < 0.7:
			main.player.set_physics_process(true)
			return {"free": true, "spots": closed.size(), "nearest": here, "against": {}}
		if Vector2(here.x - middle.x, here.z - middle.z).length() > 14.0:  # trees are solid only around the player
			middle = here
			main.world.follow(here + Vector3.UP * Player.EYE, true)
			for i in 3:
				await get_tree().physics_frame
		for step: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(-1, -1)]:
			var next := spot + step
			if closed.has(next):
				continue
			var x := door.x + next.x * CELL
			var z := door.z + next.y * CELL
			var half: float = floor_at.call((here.x + x) / 2, (here.z + z) / 2, here.y)
			if half == INF or absf(half - here.y) > Player.KERB:
				continue
			var at: float = floor_at.call(x, z, half)
			if at == INF or absf(at - half) > Player.KERB:
				continue
			query.transform = Transform3D(Basis.IDENTITY, Vector3(x, at + Player.KERB + 0.01 + body.height / 2, z))
			var hits := space.intersect_shape(query, 1)
			if not hits.is_empty():
				var what := str(hits[0].collider.get_parent().name) if hits[0].collider != null else "ground"
				against[what] = against.get(what, 0) + 1
				continue
			var cost: float = open[spot] + step.length() * CELL
			if not open.has(next) or cost < open[next] - 0.001:
				open[next] = cost
				height[next] = at
				heap.append([cost + 1.5 * Vector2(x - road.x, z - road.z).length(), next])
				var i := heap.size() - 1
				while i > 0 and heap[i][0] < heap[(i - 1) / 2][0]:
					var up: Array = heap[(i - 1) / 2]
					heap[(i - 1) / 2] = heap[i]
					heap[i] = up
					i = (i - 1) / 2
	main.player.set_physics_process(true)
	return {"free": false, "spots": closed.size(), "nearest": nearest, "against": against}


func _sift(heap: Array) -> void:
	var i := 0
	while true:
		var small := i
		for child in [2 * i + 1, 2 * i + 2]:
			if child < heap.size() and heap[child][0] < heap[small][0]:
				small = child
		if small == i:
			return
		var keep: Array = heap[i]
		heap[i] = heap[small]
		heap[small] = keep
		i = small


## From a road to the door of each house. The file holds {key: {name, way: [[x, north, height], ...]}}, the last place is the door.
func _doors() -> void:
	var player: Player = main.player
	var ways: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(str(options.get("doors", ""))))
	Engine.time_scale = 3.0
	Engine.physics_ticks_per_second = 360
	Engine.max_physics_steps_per_frame = 32
	var reached := 0
	for key: String in ways:
		var way: Array = ways[key].way
		var first := Vector3(way[0][0], way[0][2], -way[0][1])
		main.world.follow(first + Vector3.UP * Player.EYE, true)
		player.place(first.x, first.z, 0.0)
		player.position = first + Vector3.UP * 0.1
		player.velocity = Vector3.ZERO
		for i in 40:
			await get_tree().physics_frame
		var free := true
		for number in range(1, way.size()):
			var goal := Vector2(way[number][0], -way[number][1])
			if await _walk_near(goal, 0.3):
				continue
			var against := []
			for i in player.get_slide_collision_count():
				var hit := player.get_slide_collision(i)
				if hit.get_normal().y < 0.6 and hit.get_collider() != null:
					against.append("%s %.2f m up" % [hit.get_collider().name, hit.get_position().y - player.position.y])
			# As a person does: a step aside, then on to this place or to the one after it.
			var from := Vector2(player.position.x, player.position.z)
			var over := false
			for aside: float in [0.8, -0.8, 1.6, -1.6, 2.6, -2.6]:
				await _walk_near(from + (goal - from).normalized().orthogonal() * aside, 0.2)
				for next in range(number, mini(number + 3, way.size())):
					if await _walk_near(Vector2(way[next][0], -way[next][1]), 0.6):
						over = true
						break
				if over:
					break
			if not over:
				free = false
				print("  stuck %s %s at (%.1f, %.1f, %.1f) before (%.1f, %.1f, %.1f), %d places before the door, against %s" % [ways[key].name, key.left(4), from.x, player.position.y, from.y, goal.x, way[number][2], goal.y, way.size() - 1 - number, against])
				break
		if free and absf(player.position.y - way[-1][2]) > 0.7:
			free = false
			print("  wrong height %s %s: %.1f instead of %.1f" % [ways[key].name, key.left(4), player.position.y, way[-1][2]])
		reached += int(free)
	player.walk_to = null
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 120
	_check("came from a road to %d of %d doors" % [reached, ways.size()], reached == ways.size())


## Whether the player gets there on foot, a good deal of time given.
func _walk_near(goal: Vector2, close: float) -> bool:
	var player: Player = main.player
	player.walk_to = goal
	var best := INF
	var idle := 0
	while idle < 200:
		var left := Vector2(player.position.x, player.position.z).distance_to(goal)
		if left <= close:
			return true
		idle = 0 if left < best - 0.02 else idle + 1
		best = minf(best, left)
		await get_tree().physics_frame
	return false


func _press(code: Key, down: bool) -> void:
	var key := InputEventKey.new()
	key.physical_keycode = code
	key.keycode = code
	key.pressed = down
	Input.parse_input_event(key)
	Input.flush_buffered_events()  # at once, not with the next picture: who asks for the key now must see it


func _speed_after(seconds: float) -> float:
	for i in int(seconds * 120):
		await get_tree().physics_frame
	return main.player.speed


## Presses real key events, so a broken key shows up here.
func _keys() -> void:
	var player: Player = main.player
	var spawn: Dictionary = main.world.package.info.spawn
	player.place(spawn.x, -spawn.y, spawn.heading + 180.0)
	_press(KEY_W, true)
	var walk := await _speed_after(0.8)
	_press(KEY_SHIFT, true)
	var run := await _speed_after(0.8)
	_press(KEY_SHIFT, false)
	_press(KEY_W, false)
	await _speed_after(0.5)
	for down: bool in [true, false, true]:
		_press(KEY_W, down)
		await _speed_after(0.05)
	var tapped := await _speed_after(0.8)
	_press(KEY_F, true)
	_press(KEY_SPACE, true)
	var fly := await _speed_after(1.0)
	_press(KEY_SPACE, false)
	_press(KEY_SHIFT, true)
	var fast := await _speed_after(1.0)
	print("  walk %.1f, Shift %.1f, double tap %.1f, fly %.0f, fast fly %.0f m/s" % [walk, run, tapped, fly, fast])
	_check("speeds", walk > 2 and run > 9 and tapped > 9 and fly > 90 and fast > 550)
	for i in 120 * 6:
		await get_tree().physics_frame
	var out := maxf(absf(player.position.x), absf(player.position.z))
	_check("flew %.1f km out, above the ground" % (out / 1000), out > 3000 and player.position.y >= main.world.ground(player.position.x, player.position.z))
	for code: Key in [KEY_SHIFT, KEY_W, KEY_F]:
		_press(code, false)
	_press(KEY_F, true)
	_press(KEY_F, false)
	await _speed_after(0.5)
	var at := player.position
	var level: float = main.world.ground(at.x, at.z)
	print("  landed at %s, ground %.1f" % [at, level])
	_check("landed back on the map", main.world.keep_inside(at, false).distance_to(at) < 5.0 and at.y > level - 3.0 and player.rescues <= (1 if main.world is RegionWorld else 0))


## Edges on a floor in the air: the low ones are stepped over, and nothing that is as high as a seat or has no room above.
func _kerb() -> void:
	var player: Player = main.player
	var spawn: Dictionary = main.world.package.info.spawn
	var base := Vector3(spawn.x, main.world.ground(spawn.x, -spawn.y) + 80.0, -spawn.y)
	var trials := [[0.1, 9.0, true], [0.28, 9.0, true], [0.30, 9.0, true], [0.28, 1.98, false],
			[0.34, 9.0, false], [0.45, 9.0, false]]
	for trial: Array in trials:
		player.edges.clear()
		var parts := [[Vector3(4, 1, 8), Vector3(0, -0.5, 0)], [Vector3(4, 1, 4), Vector3(0, trial[0] - 0.5, -3.5)], [Vector3(4, 0.2, 4), Vector3(0, trial[1] + 0.1, -3.5)]]
		var bodies := parts.map(func(part: Array) -> StaticBody3D:
			var body := StaticBody3D.new()
			var shape := CollisionShape3D.new()
			shape.shape = BoxShape3D.new()
			shape.shape.size = part[0]
			body.add_child(shape)
			main.add_child(body)
			body.position = base + part[1]
			return body)
		player.place(base.x, base.z, 0.0)
		player.position = base + Vector3.UP * 0.02
		await _speed_after(0.3)
		_press(KEY_W, true)
		await _speed_after(1.2)
		_press(KEY_W, false)
		var over: bool = base.z - player.position.z > 2.0 and player.position.y - base.y > trial[0] - 0.05
		_check("an edge of %.2f m with %.2f m above the floor is %s" % [trial[0], trial[1], "stepped over" if trial[2] else "in the way"], over == trial[2])
		var expected_fault: bool = trial[2] and trial[0] > 0.15
		_check("reports a crossed edge above 15 cm", (not player.edges.is_empty()) == expected_fault)
		for body: StaticBody3D in bodies:
			body.free()
		await _speed_after(0.3)
	main.player.edges.clear()


## The sun must rise in the east, stand in the south at noon (north of the tropics) and set in the west.
func _light() -> void:
	var light: Daylight = main.daylight
	var spots := {}
	for hour: float in [6.0, 12.0, 18.0]:
		light.hour = hour
		light.update()
		spots[hour] = light.sun_direction()
	print("  noon altitude %.1f degrees in month %d at latitude %.1f" % [rad_to_deg(asin(spots[12.0].y)), light.month, light.latitude])
	_check("east in the morning, west in the evening", spots[6.0].x > 0.5 and spots[18.0].x < -0.5)
	_check("noon altitude", absf(rad_to_deg(asin(spots[12.0].y)) - (90.0 - absf(light.latitude - 21.5))) < 1.5)
	_check("noon sun is in the south", light.latitude < 24.0 or spots[12.0].z > 0.0)
	light.arrive(light.latitude)
	var before := light.hour
	_press(KEY_E, true)
	for i in 60:
		await get_tree().process_frame
	_press(KEY_E, false)
	_check("key E moves the sun", light.hour > before)
	_press(KEY_X, true)
	_press(KEY_X, false)
	await _frames(3)
	_check("key X changes the month", light.month == 8 or light.month == 2)
	_press(KEY_EQUAL, true)
	for i in 60:
		await get_tree().process_frame
	_press(KEY_EQUAL, false)
	_check("key = brightens", light.brightness > 1.0)
	for look: Array in [["light_noon", 12.0], ["light_evening", 20.5], ["light_night", 0.5]]:
		light.arrive(light.latitude)
		light.hour = look[1]
		light.update()
		await _save(look[0])
	light.arrive(light.latitude)


func _bench() -> void:
	var spawn: Dictionary = main.world.package.info.spawn
	var centre := Vector2(spawn.x, -spawn.y)
	await _time_way("around the start", 12.0, func(t: float) -> Array:
		return [centre + Vector2.from_angle(t * TAU) * 60.0, t * TAU * 2.0])
	# More places: name,x,z or, in a house, its name or key and x,y,height in its own metres.
	for place: String in str(options.get("around", "")).split(";", false):
		var about := place.split(",")
		var house := _house(about[0])
		var spot := Vector3(float(about[1]), 0, float(about[2])) if house.is_empty() else house.place * Vector3(float(about[1]), float(about[3]), -float(about[2])) as Vector3
		var turn := 12.0 if house.is_empty() else 0.5
		main.world.follow(spot, true)
		await _time_way("around " + (about[0] if house.is_empty() else str(house.entry.name)), 12.0, func(t: float) -> Array:
			return [Vector2(spot.x, spot.z) + Vector2.from_angle(t * TAU) * turn, t * TAU * 2.0] + ([] if house.is_empty() else [spot.y]))


## As fast as one can run, over new land all the time.
func _ride() -> void:
	var spawn: Dictionary = main.world.package.info.spawn
	var centre := Vector2(spawn.x, -spawn.y)
	var length := 1400.0 if main.world is RegionWorld else 700.0
	await _time_way("a run of %d m" % length, length / 40.0, func(t: float) -> Array:
		return [centre + Vector2(1.0, -0.6).normalized() * t * length, -PI / 3.0])


func _time_way(what: String, seconds: float, way: Callable) -> void:
	var player: Player = main.player
	player.set_physics_process(false)
	var times: Array[float] = []
	var slow := []
	var card := 0.0
	var screen := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(screen, true)
	await _frames(60)
	var last := Time.get_ticks_usec()
	var began := last
	while last - began < seconds * 1e6:
		var t := (last - began) / (seconds * 1e6)
		var goal: Array = way.call(t)
		var at: Vector2 = goal[0]
		player.position = Vector3(at.x, goal[2] if goal.size() > 2 else main.world.ground(at.x, at.y), at.y)
		player.rotation = Vector3(0, goal[1], 0)
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		var took := (now - last) / 1000.0
		times.append(took)
		card += RenderingServer.viewport_get_measured_render_time_gpu(screen)
		if took > 25.0:
			slow.append([took, "%.1f s: %.0f ms (physics %.0f, scripts %.0f, drawing %.0f, card %.0f)" % [t * seconds, took, Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0, Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0,
				RenderingServer.viewport_get_measured_render_time_cpu(screen) + RenderingServer.get_frame_setup_time_cpu(), RenderingServer.viewport_get_measured_render_time_gpu(screen)]])
		last = now
	times.sort()
	var total := 0.0
	for value in times:
		total += value
	print("  %s: average %.1f fps, slowest 1%% %.1f fps, card %.1f ms, frames %d" % [what, 1000.0 * times.size() / total, 1000.0 / times[int(times.size() * 0.99)], card / times.size(), times.size()])
	slow.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	for entry: Array in slow.slice(0, 6):
		print("    ", entry[1])
	print("  memory %.0f MB, video memory %.0f MB, triangles %.1f M, draw calls %d" % [
		OS.get_static_memory_usage() / 1048576.0,
		Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0,
		Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1e6,
		int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))])
	player.set_physics_process(true)


func _switch() -> void:
	var before: float = main.world.ground(0, 0)
	for scene: String in str(options.get("switch", "")).split(",", false):
		var started := Time.get_ticks_msec()
		_check("travelled to " + scene, await main.travel(scene))
		var after: float = main.world.ground(0, 0)
		print("  %d ms, centre height %.1f -> %.1f m" % [Time.get_ticks_msec() - started, before, after])
		_check("terrain changed", not is_nan(after) and absf(after - before) > 0.01)
		before = after
		await _save("switch_" + scene)


## Are the detailed and the distant ground equally bright where they meet? Looks straight down on the border.
func _border() -> void:
	var world: World = main.world
	var player: Player = main.player
	player.set_physics_process(false)
	var ratios: Array[float] = []
	for z: float in [-1500.0, -900.0, -300.0, 300.0, 900.0, 1500.0]:
		var edge := world.half_extent()
		player.position = Vector3(edge, world.ground(edge - 20.0, z) + 250.0, z)
		player.rotation = Vector3.ZERO
		player.camera.rotation = Vector3(-PI / 2, 0, 0)
		await _frames(20)
		await RenderingServer.frame_post_draw
		var picture := get_viewport().get_texture().get_image()
		var size := picture.get_size()
		var near := _brightness(picture, Rect2i(int(size.x * 0.32), int(size.y * 0.3), int(size.x * 0.15), int(size.y * 0.6)))
		var far := _brightness(picture, Rect2i(int(size.x * 0.53), int(size.y * 0.3), int(size.x * 0.15), int(size.y * 0.6)))
		ratios.append(near / far)
		print("  z %6d  near %.4f  far %.4f  ratio %.2f" % [z, near, far, near / far])
	picture_out("border")
	ratios.sort()
	_check("both sides alike, median ratio %.2f" % ratios[3], absf(ratios[3] - 1.0) < 0.25)


func picture_out(name: String) -> void:
	get_viewport().get_texture().get_image().save_png(str(options.get("out", "user://")).path_join(name + ".png"))


func _brightness(picture: Image, area: Rect2i) -> float:
	var total := 0.0
	var count := 0
	for y in range(area.position.y, area.end.y, 7):
		for x in range(area.position.x, area.end.x, 7):
			total += picture.get_pixel(x, y).srgb_to_linear().get_luminance()
			count += 1
	return total / count
