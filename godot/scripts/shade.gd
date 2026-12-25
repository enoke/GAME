class_name Shade
extends Node3D
## How much of the sky a place sees. Now and then the land around the player is looked at from straight above; from the heights in this picture
## follows for every place how high trees and houses rise around it. sky_share() in shade.gdshaderinc reads the result, so light from the sky
## gets weaker under trees, in lanes and at the foot of walls, over distances that the usual ambient occlusion does not reach.

const SPAN := 384.0  ## metres
const SIZE := 768
const STEP := 32.0  ## the player may go so far before the next picture
const AGE := 4.0  ## seconds, because land and trees arrive bit by bit; five times as many for who stands still
const CELLS := 48  ## the bare ground is asked for at the corners of so many cells
const ROWS := 3  ## in one frame
const DEEP := 500.0  ## metres above and below the player that count

var ground := Callable()  ## height of the land, from x and z
var _heights := Image.create_empty(CELLS + 1, CELLS + 1, false, Image.FORMAT_RF)
var _ground: ImageTexture
var _camera := Camera3D.new()
var _above := SubViewport.new()
var _map := SubViewport.new()
var _paint := ShaderMaterial.new()
var _next := Vector3.INF  ## middle of the picture that is being made
var _age := 0.0
var _row := -1  ## of the ground that is asked for next


func _ready() -> void:
	_above.size = Vector2i.ONE * SIZE
	_above.use_hdr_2d = true
	_above.positional_shadow_atlas_size = 0
	_above.debug_draw = Viewport.DEBUG_DRAW_UNSHADED
	_above.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_above)
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	_camera.cull_mask = Daylight.LAND | Daylight.FROM_ABOVE
	_camera.environment = Environment.new()
	_camera.rotation.x = -PI / 2.0
	_above.add_child(_camera)
	# It hangs where the player is and also sees what is behind it, because trees show different models by their distance to the camera.
	RenderingServer.camera_set_orthogonal(_camera.get_camera_rid(), SPAN, -DEEP, DEEP)
	var sheet := MeshInstance3D.new()
	Clouds.cover_screen(sheet, load("res://shaders/heights.gdshader"), 100)
	sheet.layers = Daylight.FROM_ABOVE
	_camera.add_child(sheet)
	_map.size = Vector2i.ONE * SIZE
	_map.use_hdr_2d = true
	_map.disable_3d = true
	_map.transparent_bg = true  # or else the fourth number of every place is lost
	_map.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_paint.shader = load("res://shaders/shade_paint.gdshader")
	_paint.set_shader_parameter("heights", _above.get_texture())
	_ground = ImageTexture.create_from_image(_heights)
	_paint.set_shader_parameter("ground", _ground)
	_paint.set_shader_parameter("pixel", SPAN / SIZE)
	var paper := ColorRect.new()
	paper.size = _map.size
	paper.material = _paint
	_map.add_child(paper)
	add_child(_map)
	RenderingServer.global_shader_parameter_set("shade_map", _map.get_texture())


## The picture is taken in one frame and worked out in the next.
func _process(delta: float) -> void:
	_age += delta
	var camera := get_viewport().get_camera_3d()
	if camera == null or not ground.is_valid():
		return
	if _row < 0:
		var spot := camera.global_position
		var gone := spot.distance_to(_next)
		if gone < STEP and (_age < AGE or gone < 5.0 and _age < 5.0 * AGE):
			return
		var jump := not _next.is_finite()
		_next = spot.snapped(Vector3.ONE * SPAN / SIZE)
		_age = 0.0
		_row = 0
		if not jump:
			return
		_ask(CELLS + 1)
	if _row <= CELLS:
		_ask(ROWS)
		if _row <= CELLS:
			return
	if _row == CELLS + 1:
		_ground.update(_heights)
		_camera.global_position = _next
		_above.render_target_update_mode = SubViewport.UPDATE_ONCE
		_row += 1
	else:
		_map.render_target_update_mode = SubViewport.UPDATE_ONCE
		RenderingServer.global_shader_parameter_set("shade_place", Vector4(_next.x, _next.y, _next.z, 1.0 / SPAN))
		_row = -1


func _ask(rows: int) -> void:
	for row in range(_row, mini(_row + rows, CELLS + 1)):
		for column in CELLS + 1:
			_heights.set_pixel(column, row, Color(ground.call(_next.x + (column / float(CELLS) - 0.5) * SPAN, _next.z + (row / float(CELLS) - 0.5) * SPAN) - _next.y, 0, 0))
	_row = mini(_row + rows, CELLS + 1)


## Look again at once: after a jump to another place.
func hurry() -> void:
	_next = Vector3.INF
	_row = -1
