class_name Photograph
extends Node
## Adds up many frames of one view, each with the camera moved a little: inside the pixel, across the opening of the lens, and with light from
## another point of the sun's disc and from another place of the sky. That gives clean edges, soft shadows, depth of field as a real camera has it,
## and light of the sky that really comes around trees and houses instead of an estimate. Dither patterns average out.

const FRAMES := 96
const WARM := 3  ## frames that are thrown away while the graphics card settles
const LATE := 2000  ## milliseconds without a new program for the graphics card until all are taken to be ready
const MARGIN := 12  ## pixels around the picture, so that a frame can be moved by whole pixels as well
const SHUTTER := 0.006  ## seconds that pass for wind and water
const STOP := 8.0  ## f-number
const FILM := 0.024  ## height of the sensor in metres
const DOME := 0.55  ## share of the sky's light that is followed from every place of the sky; the rest is as in the game, for what leaves, walls and soil pass on
const PATIENCE := 0.4  ## seconds without movement until 截圖 starts to add up by itself

var player: Player
var daylight: Daylight
var alone := true  ## start without being asked when the view rests
var busy := false

var _stage := SubViewport.new()
var _camera := Camera3D.new()
var _sum := SubViewport.new()
var _adding := ShaderMaterial.new()
var _showing := ShaderMaterial.new()
var _print := SubViewport.new()
var _finish := ShaderMaterial.new()
var _screen := CanvasLayer.new()
var _look: Environment  ## light and haze as in the game, but the curve of the film comes after the sum
var _dome := DirectionalLight3D.new()  ## light from one place of the sky
var _step := 0
var _frames := 0
var _last := 0
var _eye: Transform3D
var _size: Vector2i
var _focus := INF
var _opening := 0.0
var _sun_at: Basis
var _sun_width := 0.5
var _view := []
var _rest := 0.0
var _programs := 0
var _changed := -LATE  ## when the last of them was begun


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	_adding.shader = load("res://shaders/exposure.gdshader")
	_showing.shader = load("res://shaders/develop.gdshader")
	_finish.shader = load("res://shaders/lens.gdshader")
	_stage.use_hdr_2d = true
	_stage.world_3d = get_viewport().find_world_3d()
	_stage.texture_mipmap_bias = -1.0
	_stage.mesh_lod_threshold = 0.5
	_stage.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_stage.positional_shadow_atlas_size = 4096
	_stage.add_child(_camera)
	_sum.use_hdr_2d = true
	_sum.transparent_bg = true
	_sum.disable_3d = true
	_sum.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_sum.add_child(_stage)  # inside, because then it is drawn first
	_sum.add_child(Lens.pane(_adding))
	add_child(_sum)
	_print.disable_3d = true
	_print.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_print.add_child(Lens.pane(_showing))
	_print.add_child(Lens.pane(_finish))
	add_child(_print)
	_screen.layer = -1  # below the lens
	_screen.visible = false
	_screen.add_child(Lens.pane(_showing))
	add_child(_screen)
	_dome.visible = false
	_dome.shadow_enabled = true
	_dome.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	_dome.light_specular = 0.0
	_dome.light_angular_distance = 8.0
	_dome.directional_shadow_max_distance = 600.0
	_dome.directional_shadow_split_1 = 0.04
	_dome.directional_shadow_split_2 = 0.13
	_dome.directional_shadow_split_3 = 0.4
	_dome.directional_shadow_pancake_size = 90.0
	_dome.layers = Daylight.LIGHT
	add_child(_dome)
	_adding.set_shader_parameter("frame", _stage.get_texture())
	_showing.set_shader_parameter("sum", _sum.get_texture())


func exposing() -> bool:
	return _frames > 0


func share() -> float:
	return clampf(float(_step) / maxi(_frames, 1), 0.0, 1.0)


## A finished picture of what the camera sees. The game stands still meanwhile.
func take(size: Vector2i, frames := FRAMES) -> Image:
	if busy:
		return null
	busy = true
	get_tree().paused = true
	var level := Quality.level
	Quality.level = 2
	Quality.furnish(daylight)
	_begin(size, frames)
	while _step < _frames:
		await get_tree().process_frame
	_finish.set_shader_parameter("lines", float(size.y))
	_finish.set_shader_parameter("moment", randf())
	_print.size = size
	_print.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	var picture := _print.get_texture().get_image()
	picture.convert(Image.FORMAT_RGB8)
	_print.size = Vector2i(2, 2)
	_end()
	Quality.level = level
	Quality.furnish(daylight)
	get_tree().paused = false
	busy = false
	return picture


func _begin(size: Vector2i, frames: int) -> void:
	if exposing():
		_end()
	_size = size
	_frames = frames
	_step = -WARM
	_eye = player.camera.global_transform
	_camera.cull_mask = player.camera.cull_mask
	var length := FILM * 0.5 / tan(deg_to_rad(player.camera.fov) * 0.5)
	_opening = length / STOP
	_focus = _distance(length * length / (STOP * 0.00003))
	_sum.size = size
	_sum.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	_stage.size = size + Vector2i.ONE * MARGIN * 2
	_stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_sun_at = daylight.sun.global_basis
	_sun_width = daylight.sun.light_angular_distance
	daylight.sun.light_angular_distance = 0.0
	_look = daylight.look.duplicate()
	_look.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	_look.adjustment_enabled = false
	_camera.environment = _look
	_showing.set_shader_parameter("film", daylight.look.adjustment_color_correction)
	_showing.set_shader_parameter("white", daylight.look.tonemap_white)
	daylight.clouds.material.set_shader_parameter("steps", 70)
	_programs = _translated()
	_changed = -LATE
	_last = Time.get_ticks_usec()


func _end() -> void:
	_frames = 0
	_stage.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_sum.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_stage.size = Vector2i(2, 2)  # gives the memory back
	_sum.size = Vector2i(2, 2)
	_dome.visible = false
	daylight.sun.global_basis = _sun_at
	daylight.sun.light_angular_distance = _sun_width
	daylight.sun.visible = true
	daylight.clouds.material.set_shader_parameter("moment", 0.0)
	Quality.furnish(daylight)
	Engine.time_scale = 1.0
	get_viewport().disable_3d = false
	_screen.visible = false


## Where to focus: on what stands in the middle, or so that everything far away is sharp.
func _distance(all_sharp: float) -> float:
	var ahead := -_eye.basis.z
	var ray := PhysicsRayQueryParameters3D.create(_eye.origin, _eye.origin + ahead * all_sharp, 0xFFFFFFFF, [player.get_rid()])
	var hit := get_viewport().find_world_3d().direct_space_state.intersect_ray(ray)
	return maxf(_eye.origin.distance_to(hit.position), 0.25) if hit else all_sharp


func _process(_delta: float) -> void:
	if not exposing():
		_wait()
		return
	if not busy and _view != _seen():
		_end()
		_rest = 0.0
		return
	_step += 1
	# The first picture asks for programs that the game itself has not used. What waits for one is missing until it is ready.
	if _step <= 0:
		if _translated() != _programs:
			_programs = _translated()
			_changed = Time.get_ticks_msec()
		if Time.get_ticks_msec() - _changed < LATE:
			_step = mini(_step, -1)
	if _step == 1:  # now there is something to show
		get_viewport().disable_3d = true
		_screen.visible = true
	_showing.set_shader_parameter("share", maxf(share(), 1.0 / _frames))
	if _step >= _frames:
		_stage.render_target_update_mode = SubViewport.UPDATE_DISABLED
		_sum.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return
	_aim(maxi(_step, 0))
	if _step == 0:
		_sum.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var now := Time.get_ticks_usec()
	Engine.time_scale = clampf(SHUTTER / _frames * 1e6 / maxf(now - _last, 1000.0), 1e-5, 1.0)
	_last = now


func _translated() -> int:
	return RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SURFACE) + RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_DRAW)


func _wait() -> void:
	if not alone or Quality.level != 2 or player.world == null or get_tree().paused:
		return
	var seen := _seen()
	_rest = _rest + get_process_delta_time() if seen == _view else 0.0
	_view = seen
	if _rest > PATIENCE:
		_begin(get_viewport().size, FRAMES)


## Whatever changes the picture. Standing still means less than 2 mm.
func _seen() -> Array:
	var at := player.camera.global_transform
	return [at.origin.snapped(Vector3.ONE * 0.002), at.basis.z.snapped(Vector3.ONE * 0.0002), player.camera.fov, daylight.describe(), daylight.brightness, daylight.month, get_viewport().size, player.world]


func _aim(index: int) -> void:
	# Six numbers that fill their ranges evenly, however many frames there are.
	var dice: Array[float] = []
	for k in 8:
		dice.append(fposmod(0.5 + (index + 1) * pow(1.0 / 1.09698, k + 1), 1.0))
	var pixel := 2.0 * _camera.near * tan(deg_to_rad(player.camera.fov) * 0.5) / _size.y
	var jump := Vector2i(posmod(index * 7, MARGIN * 2 + 1) - MARGIN, posmod(index * 11 + index / 5, MARGIN * 2 + 1) - MARGIN)
	var spot := Vector2.from_angle(dice[2] * TAU) * sqrt(dice[3]) * _opening * 0.5
	var shift := (Vector2(jump) + Vector2(dice[0] - 0.5, dice[1] - 0.5)) * pixel - spot * _camera.near / _focus
	_camera.near = player.camera.near
	_camera.far = player.camera.far
	_camera.global_transform = _eye.translated_local(Vector3(spot.x, spot.y, 0.0))
	_camera.set_frustum(pixel * _stage.size.y, shift, _camera.near, _camera.far)
	var disc := Vector2.from_angle(dice[4] * TAU) * sqrt(dice[5]) * deg_to_rad(_sun_width) * 0.5
	daylight.sun.global_basis = _sun_at * Basis.from_euler(Vector3(disc.x, disc.y, 0.0))
	daylight.clouds.material.set_shader_parameter("moment", dice[6])
	_light_from_sky(Vector2(dice[6], dice[7]))
	_adding.set_shader_parameter("moved", Vector2i(MARGIN - jump.x, MARGIN + jump.y))
	_adding.set_shader_parameter("share", 1.0 / _frames)


## All parts of the sky take turns, those that give more light to the ground more often. The first frames only find the exposure, which then stays.
func _light_from_sky(place: Vector2) -> void:
	daylight.eye.auto_exposure_speed = 18.0 if _step < 0 else 0.0
	_dome.visible = _step >= 0 and not daylight.indoors  # rooms know from their chart what comes through the windows
	if not _dome.visible:
		return
	var up := sqrt(lerpf(0.015, 0.999, place.y))
	var way := Vector3(cos(place.x * TAU) * sqrt(1.0 - up * up), up, sin(place.x * TAU) * sqrt(1.0 - up * up))
	_dome.global_basis = Basis.looking_at(-way, Vector3.UP if up < 0.99 else Vector3.FORWARD)
	daylight.sun.visible = daylight.grey < 0.5  # under a closed layer all of the light comes from the sky
	var light := daylight.sky_towards(way) / up
	var most := maxf(maxf(light.r, light.g), maxf(light.b, 1e-6))
	_dome.light_color = (light / most).linear_to_srgb()
	_dome.light_energy = most * DOME
	_look.ambient_light_sky_contribution = 1.0
	_look.ambient_light_energy = 1.0 - DOME
