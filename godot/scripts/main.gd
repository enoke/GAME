extends Node3D

const KEYS := {
	"forward": [KEY_W, KEY_UP], "back": [KEY_S, KEY_DOWN], "left": [KEY_A, KEY_LEFT], "right": [KEY_D, KEY_RIGHT],
	"run": [KEY_SHIFT], "jump": [KEY_SPACE], "sink": [KEY_CTRL], "fly": [KEY_F], "places": [KEY_TAB], "release": [KEY_ESCAPE],
}

var world: World
var player := Player.new()
var sun := DirectionalLight3D.new()
var environment := WorldEnvironment.new()
var title := Label.new()
var status := Label.new()
var places := ItemList.new()


func _ready() -> void:
	_add_keys()
	_add_sky()
	add_child(player)
	_add_hud()
	var options := _options()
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
func travel(scene: String) -> bool:
	var package := ScenePackage.open(scene)
	if package == null:
		return false
	title.text = "載入中…"
	await get_tree().process_frame
	player.world = null
	if world != null:
		world.free()
	world = World.new()
	add_child(world)
	if not world.build(package):
		return false
	var spawn: Dictionary = package.info.spawn
	player.world = world
	player.place(spawn.x, -spawn.y, spawn.heading)
	player.camera.make_current()
	player.set_physics_process(false)
	for i in 3:
		await get_tree().physics_frame
	player.place(spawn.x, -spawn.y, spawn.heading)
	player.set_physics_process(true)
	title.text = "%s\n%s" % [package.info.name, package.info.label]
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


func _add_sky() -> void:
	sun.rotation_degrees = Vector3(-34, 38, 0)
	sun.light_color = Color(1.0, 0.95, 0.87)
	sun.light_energy = 4.2
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 700.0
	sun.directional_shadow_split_1 = 0.04
	sun.directional_shadow_split_2 = 0.13
	sun.directional_shadow_split_3 = 0.4
	sun.light_angular_distance = 0.5
	add_child(sun)
	var sky_material := PhysicalSkyMaterial.new()
	sky_material.turbidity = 3.0
	sky_material.energy_multiplier = 3.2
	sky_material.ground_color = Color(0.22, 0.24, 0.2)
	var sky := Sky.new()
	sky.sky_material = sky_material
	var look := Environment.new()
	look.background_mode = Environment.BG_SKY
	look.sky = sky
	look.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	look.tonemap_mode = Environment.TONE_MAPPER_AGX
	look.tonemap_exposure = 1.7
	# Ground colours are real reflectance (grass is about 0.08), so the light has to be strong.
	look.ambient_light_sky_contribution = 1.0
	look.ssao_enabled = true
	look.ssao_radius = 2.0
	look.fog_enabled = true
	look.fog_density = 0.000035
	look.fog_aerial_perspective = 0.75
	look.fog_sky_affect = 0.0
	environment.environment = look
	add_child(environment)


func _add_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	for label: Label in [title, status]:
		label.add_theme_font_size_override("font_size", 20)
		label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
		layer.add_child(label)
	title.position = Vector2(24, 18)
	status.position = Vector2(24, 82)
	places.position = Vector2(24, 170)
	places.custom_minimum_size = Vector2(420, 320)
	places.visible = false
	places.item_activated.connect(func(index: int) -> void:
		_show_places(false)
		travel(places.get_item_text(index)))
	layer.add_child(places)


func _show_places(on: bool) -> void:
	places.visible = on
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if on else Input.MOUSE_MODE_CAPTURED
	if on:
		places.clear()
		for entry in ScenePackage.list_names():
			places.add_item(entry)
		places.grab_focus()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("places"):
		_show_places(not places.visible)
	elif event.is_action_pressed("release"):
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		else:
			get_tree().quit()
	elif event is InputEventMouseButton and event.pressed and not places.visible:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _process(_delta: float) -> void:
	if world != null and player.world != null:
		var mode := ("快速飛行" if player.running else "飛行") if player.flying else ("跑步" if player.running else "步行")
		status.text = "%d fps   海拔 %d m   %s %d km/h   速度 ×%.1f\nWASD 走   Shift 或連按兩下 W 跑   滾輪 調速度   F 飛行（Space 升、Ctrl 降）   Tab 換地點   Esc 離開" % [
			Engine.get_frames_per_second(), int(player.position.y), mode, roundi(player.speed * 3.6), player.pace]
