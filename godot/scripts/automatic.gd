extends Node
## Unattended checks: screenshots, a walk, a frame-rate run and a scene change.
## godot --path godot -- --automatic --scene=skogafoss --out=<folder> --tasks=shots,walk,bench,switch

var options: Dictionary
var main: Node3D
var failures := 0


func _ready() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var scene: String = options.get("scene", "skogafoss")
	var started := Time.get_ticks_msec()
	_check("scene loads", await main.travel(scene))
	print("load time: %d ms" % (Time.get_ticks_msec() - started))
	print("gpu: ", RenderingServer.get_video_adapter_name(), "  viewport: ", get_viewport().get_visible_rect().size)
	for task: String in str(options.get("tasks", "shots")).split(","):
		print("== ", task)
		await call("_" + task)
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
	await RenderingServer.frame_post_draw
	var path := str(options.get("out", "user://")).path_join(name + ".png")
	_check("saved " + name, get_viewport().get_texture().get_image().save_png(path) == OK)


func _view(name: String, from: Vector3, to: Vector3) -> void:
	var player: Player = main.player
	player.set_physics_process(false)
	var base: float = main.world.ground(from.x, from.z)
	player.position = Vector3(from.x, base + from.y, from.z)
	player.rotation = Vector3.ZERO
	player.camera.look_at(Vector3(to.x, main.world.ground(to.x, to.z) + to.y, to.z))
	await _save(name)
	player.camera.rotation = Vector3.ZERO


func _shots() -> void:
	var spawn: Dictionary = main.world.package.info.spawn
	await _save("1_spawn")
	await _view("2_overview", Vector3(spawn.x * 3.0, 140, -spawn.y * 3.0), Vector3.ZERO)
	await _view("3_top", Vector3(40, 3, 60), Vector3(-300, 0, 1500))
	await _view("4_inland", Vector3(-200, 60, 500), Vector3(600, 0, -1900))
	main.player.place(spawn.x, -spawn.y, spawn.heading)
	main.player.set_physics_process(true)


func _walk() -> void:
	var player: Player = main.player
	var spawn: Dictionary = main.world.package.info.spawn
	player.place(spawn.x, -spawn.y, spawn.heading)
	Engine.time_scale = 4.0
	Engine.physics_ticks_per_second = 240
	Engine.max_physics_steps_per_frame = 32
	player.rescues = 0
	var worst := 0.0
	var worst_note := ""
	var start := Vector2(spawn.x, -spawn.y)
	var away := start.normalized() * 120.0
	for goal: Vector2 in [start * 0.5, start + away, start + away.rotated(1.2), start]:
		player.walk_to = goal
		var here := Vector2.ZERO
		for i in 240 * 60:
			await get_tree().physics_frame
			var spot := player.position
			var depth: float = spot.y - main.world.ground(spot.x, spot.z)
			if depth < worst:
				worst = depth
				var query := PhysicsRayQueryParameters3D.create(spot + Vector3.UP * 20, spot + Vector3.DOWN * 20)
				query.exclude = [player.get_rid()]
				var hit := player.get_world_3d().direct_space_state.intersect_ray(query)
				worst_note = "at (%.1f, %.1f): body %.2f, ground() %.2f, collision surface %.2f, floor angle %.0f" % [
					spot.x, spot.z, spot.y, spot.y - depth, hit.position.y if hit else NAN, rad_to_deg(player.get_floor_angle())]
			here = Vector2(player.position.x, player.position.z)
			if here.distance_to(goal) < 1.5:
				break
		_check("walked to (%d, %d), stopped %.1f m away" % [goal.x, goal.y, here.distance_to(goal)], here.distance_to(goal) < 4.0)
	player.walk_to = null
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 60
	print("  deepest ", worst_note)
	_check("never fell through (deepest %.2f m, rescues %d)" % [worst, player.rescues], worst > -0.15 and player.rescues == 0)


func _bench() -> void:
	var player: Player = main.player
	player.set_physics_process(false)
	var spawn: Dictionary = main.world.package.info.spawn
	var times: Array[float] = []
	var centre := Vector2(spawn.x, -spawn.y)
	await _frames(60)
	var last := Time.get_ticks_usec()
	var began := last
	while last - began < 12_000_000:
		var t := (last - began) / 12_000_000.0
		var at := centre + Vector2.from_angle(t * TAU) * 60.0
		player.position = Vector3(at.x, main.world.ground(at.x, at.y), at.y)
		player.rotation = Vector3(0, t * TAU * 2.0, 0)
		await get_tree().process_frame
		var now := Time.get_ticks_usec()
		times.append((now - last) / 1000.0)
		last = now
	times.sort()
	var total := 0.0
	for value in times:
		total += value
	print("  average %.1f fps, slowest 1%% %.1f fps, frames %d" % [1000.0 * times.size() / total, 1000.0 / times[int(times.size() * 0.99)], times.size()])
	print("  video memory %.0f MB, triangles %.1f M, draw calls %d" % [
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
