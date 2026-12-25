extends "res://scripts/main.gd"
## Walks along a line with 60 pictures a second and keeps every picture, half size and grey, for flicker.py. One spot may be seen at several hours and in several weathers.

var o: Dictionary

func _ready() -> void:
	o = _options()
	Quality.level = 1
	add_child(daylight)
	Quality.apply(get_viewport(), daylight)
	Lens.scatter(daylight.look)
	add_child(player)
	add_child(lens)
	photograph.player = player
	photograph.daylight = daylight
	add_child(photograph)
	_add_hud()
	title.get_parent().visible = false
	print("loaded ", await travel(o.scene))
	player.set_physics_process(false)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	for spot: String in str(o.at).split(";", false):
		var part := spot.split(",")
		var n: Array[float] = []
		for v in part.slice(1):
			n.append(float(v))
		await stroll(part[0], Vector3(n[0], n[1], n[2]), Vector3(n[3], n[4], n[5]), n[6], int(n[7]), int(n[8]), n[9])
	get_tree().quit()

func _physics_process(_d: float) -> void:
	pass

func _process(_d: float) -> void:
	pass

func put(from: Vector3, to: Vector3) -> void:
	player.position = Vector3(from.x, world.ground(from.x, from.z) + from.y, from.z)
	player.camera.look_at(Vector3(to.x, world.ground(to.x, to.z) + to.y, to.z))
	world.follow(player.camera.global_position)

## speed in metres per second; 0 stands still
func stroll(name: String, from: Vector3, to: Vector3, hour: float, weather: int, month: int, speed: float) -> void:
	player.camera.fov = 60.0
	daylight.hour = hour
	daylight.weather = weather
	daylight.month = month
	world.follow(from, true)
	player.rotation = Vector3.ZERO
	put(from, to)
	daylight.seen_from(player.camera.global_position.y, world.ground(from.x, from.z), true)
	daylight.update()
	for i in 70:
		await get_tree().process_frame
	var way := Vector3(to.x - from.x, 0.0, to.z - from.z).normalized()
	var file := FileAccess.open(str(o.out).path_join(name + ".grey"), FileAccess.WRITE)
	var gpu := 0.0
	for i in 90:
		put(from + way * speed * i / 60.0, to + way * speed * i / 60.0)
		await RenderingServer.frame_post_draw
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
		var picture := get_viewport().get_texture().get_image()
		if i == 45:
			picture.save_jpg(str(o.out).path_join(name + ".jpg"), 0.9)
		picture.convert(Image.FORMAT_L8)
		picture.resize(960, 540, Image.INTERPOLATE_BILINEAR)
		file.store_buffer(picture.get_data())
		await get_tree().process_frame
	file.close()
	print("%s  alt %.1f  gpu %.2f ms" % [name, daylight.altitude, gpu / 90.0])
