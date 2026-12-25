extends Node3D

const KEYS := {
	"forward": [KEY_W, KEY_UP], "back": [KEY_S, KEY_DOWN], "left": [KEY_A, KEY_LEFT], "right": [KEY_D, KEY_RIGHT],
	"run": [KEY_SHIFT], "jump": [KEY_SPACE], "sink": [KEY_CTRL], "fly": [KEY_F], "places": [KEY_TAB], "release": [KEY_ESCAPE],
	"earlier": [KEY_Q], "later": [KEY_E], "month_back": [KEY_Z], "month_on": [KEY_X], "darker": [KEY_MINUS, KEY_KP_SUBTRACT], "brighter": [KEY_EQUAL, KEY_KP_ADD], "daylight_reset": [KEY_R], "weather": [KEY_C], "quality": [KEY_V], "photograph": [KEY_P],
}

var world: World
var player := Player.new()
var daylight := Daylight.new()
var title := Label.new()
var status := Label.new()
var places := ItemList.new()
var air := AudioStreamPlayer.new()
var lens := Lens.new()
var photograph := Photograph.new()
var note := Label.new()  ## a short line at the lower edge
var album := OS.get_system_dir(OS.SYSTEM_DIR_PICTURES).path_join("世界風景")
var _heading := ["", ""]


func _ready() -> void:
	_add_keys()
	add_child(daylight)
	Quality.apply(get_viewport(), daylight)
	Lens.scatter(daylight.look)
	add_child(player)
	add_child(lens)
	photograph.player = player
	photograph.daylight = daylight
	add_child(photograph)
	air.stream = Murmur.loop("wind")
	air.volume_db = -60.0
	add_child(air)
	_add_hud()
	var options := _options()
	if options.has("bake-plants"):
		var library := PlantLibrary.new()
		var done: bool = await library.bake(self)
		print("BAKED " if done else "FAIL ", library.frames.size(), " trees")
		get_tree().quit(0 if done else 1)
		return
	if options.has("automatic"):
		var runner: Node = load("res://scripts/automatic.gd").new()
		runner.set("options", options)
		runner.set("main", self)
		add_child(runner)
		return
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	var names := ScenePackage.list_names()
	var first: String = options.get("scene", names[0] if names.size() > 0 else "")
	if first == "" or not await travel(first):
		title.text = "找不到場景。請先執行 python -m worldgen build \"地名\""


## Replace the current landscape while the game keeps running.
func travel(scene: String, place := "") -> bool:
	var package := ScenePackage.open(scene)
	if package == null:
		return false
	title.text = "載入中…"
	await get_tree().process_frame
	await get_tree().process_frame
	player.world = null
	if not (world is RegionWorld and world.package.info.name == package.info.name):  # a place in the same region needs no new world
		if world != null:
			world.free()
		world = RegionWorld.new() if package.info.get("kind", "") == "region" else World.new()
		add_child(world)
		if not world.build(package):
			return false
	var spawn: Dictionary = package.info.spawn
	for entry: Dictionary in package.info.get("places", []):
		if entry.name == place:
			spawn = entry
	world.follow(Vector3(spawn.x, 0, -spawn.y), true)
	player.world = world
	daylight.shade.ground = world.ground
	daylight.town = 0.7 if world is RegionWorld else minf(sqrt(package.houses() / 8000.0), 0.7 if package.info.has("town") else 1.0)  # the survey counts every part of a house
	daylight.arrive(package.info.lat)
	player.place(spawn.x, -spawn.y, spawn.heading)
	world.follow(player.position, true)
	player.camera.make_current()
	player.set_physics_process(false)
	for i in 3:
		await get_tree().physics_frame
	player.place(spawn.x, -spawn.y, spawn.heading)
	player.set_physics_process(true)
	_heading = [package.info.name, place if place != "" else package.info.label]
	return true


func _options() -> Dictionary:
	var options := {}
	for argument in OS.get_cmdline_user_args():
		var parts := argument.trim_prefix("--").split("=", true, 1)
		options[parts[0]] = parts[1] if parts.size() > 1 else true
	return options


func _add_keys() -> void:
	for action: String in KEYS:
		InputMap.add_action(action)
		for code: Key in KEYS[action]:
			var key := InputEventKey.new()
			key.physical_keycode = code
			InputMap.action_add_event(action, key)


func _add_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	for label: Label in [title, status, note]:
		label.add_theme_font_size_override("font_size", 20)
		label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
		layer.add_child(label)
	title.position = Vector2(24, 18)
	status.position = Vector2(24, 82)
	note.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE, Control.PRESET_MODE_MINSIZE, 24)
	note.grow_vertical = Control.GROW_DIRECTION_BEGIN
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	places.position = Vector2(24, 230)
	places.custom_minimum_size = Vector2(460, 320)
	places.visible = false
	places.item_activated.connect(func(index: int) -> void:
		_show_places(false)
		var goal: Array = places.get_item_metadata(index)
		travel(goal[0], goal[1]))
	layer.add_child(places)


func _show_places(on: bool) -> void:
	places.visible = on
	places.size = Vector2(460, get_viewport().get_visible_rect().size.y - 260)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if on else Input.MOUSE_MODE_CAPTURED
	if on:
		places.clear()
		for entry in ScenePackage.list_names():
			places.add_item(entry)
			places.set_item_metadata(places.item_count - 1, [entry, ""])
			var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(ScenePackage.scenes_dir().path_join(entry).path_join("scene.json")))
			for spot: Dictionary in parsed.get("places", []) if parsed is Dictionary else []:
				places.add_item("　　" + str(spot.name))
				places.set_item_metadata(places.item_count - 1, [entry, spot.name])
		places.grab_focus()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("places"):
		_show_places(not places.visible)
	elif event.is_action_pressed("month_back"):
		daylight.shift(0.0, -1, 0.0)
	elif event.is_action_pressed("month_on"):
		daylight.shift(0.0, 1, 0.0)
	elif event.is_action_pressed("daylight_reset"):
		daylight.arrive(daylight.latitude)
	elif event.is_action_pressed("weather"):
		daylight.change_weather()
	elif event.is_action_pressed("quality"):
		Quality.next(get_viewport(), daylight)
	elif event.is_action_pressed("photograph"):
		_take_photograph()
	elif event.is_action_pressed("release"):
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		else:
			get_tree().quit()
	elif event is InputEventMouseButton and event.pressed and not places.visible:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _physics_process(_delta: float) -> void:
	# One piece per step keeps the frame time even.
	if world != null and player.world != null:
		world.follow(player.camera.global_position)
		var spot := player.camera.global_position
		var level := world.ground(spot.x, spot.z)
		daylight.seen_from(spot.y, level)
		daylight.indoors = not world.indoors.here.is_empty()
		_blow(spot, level)


## Twice as fine as the screen, saved with place, date and time in its name.
func _take_photograph() -> void:
	if photograph.busy or world == null or player.world == null:
		return
	_say("拍照中，請稍候…", 60.0)
	var picture := await photograph.take(get_viewport().size * 2)
	DirAccess.make_dir_recursive_absolute(album)
	var now := Time.get_datetime_string_from_system(false, true).replace(":", ".")
	var file := album.path_join("%s %s.jpg" % [_whereabouts().validate_filename(), now])
	_say("已存到 " + file if picture.save_jpg(file, 0.95) == OK else "照片存不進 " + album, 5.0)


func _whereabouts() -> String:
	var name: String = world.package.info.name
	var nearest := 1000.0
	var found := ""
	for entry: Dictionary in world.package.info.get("places", []):
		var away := Vector2(entry.x, -entry.y).distance_to(Vector2(player.position.x, player.position.z))
		if away < nearest:
			nearest = away
			found = " " + str(entry.name)
	return name + found


func _say(text: String, seconds: float) -> void:
	note.text = text
	await get_tree().create_timer(seconds, true, false, true).timeout
	if note.text == text:
		note.text = ""


## The wind grows with the height above the ground and above the sea, and with the speed of the flight.
func _blow(spot: Vector3, level: float) -> void:
	var free := smoothstep(2.0, 120.0, spot.y - level) * 0.5
	if not world.indoors.here.is_empty():
		free = 0.0
	var share := (0.25 if not world.indoors.here.is_empty() else 1.0) * clampf(0.10 + free + smoothstep(300.0, 3000.0, spot.y) * 0.45 + smoothstep(15.0, 200.0, player.speed) * 0.35, 0.0, 1.0)
	air.volume_db = lerpf(air.volume_db, linear_to_db(share) - 10.0, 0.05)
	if not air.playing:
		air.play()


func _process(delta: float) -> void:
	if world != null and player.world != null:
		var hours := Input.get_axis("earlier", "later") * delta * 1.5
		var bright := Input.get_axis("darker", "brighter") * delta
		if hours != 0.0 or bright != 0.0:
			daylight.shift(hours, 0, bright)
		var mode := ("快速飛行" if player.running else "飛行") if player.flying else ("跑步" if player.running else "步行")
		var inside := world.indoors.where()
		title.text = "%s\n%s" % [_heading[0], inside if inside != "" else _heading[1]]
		status.text = "%d fps   海拔 %d m   %s %d km/h   速度 ×%.1f\n%s\nQ、E 太陽早晚   Z、X 月份   C 天氣   －、＝ 亮度   R 還原光線   V 畫質：%s\nWASD 走   Shift 或連按兩下 W 跑   滾輪 調速度   F 飛行（Space 升、Ctrl 降）   Tab 換地點   Esc 離開\nP 拍照   按住滑鼠右鍵轉滾輪 換焦距：%d mm" % [
			Engine.get_frames_per_second(), int(player.position.y), mode, roundi(player.speed * 3.6), player.pace, daylight.describe(), Quality.NAMES[Quality.level], roundi(player.focal_length())]
