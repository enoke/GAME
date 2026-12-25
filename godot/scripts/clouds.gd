class_name Clouds
extends MeshInstance3D
## Clouds as a layer above the land, see clouds.gdshaderinc. A map of all directions holds what is above the player. It is painted strip by strip
## and then takes the place of the one before, so clouds can be fine and still cost little.

const BASE := 1500.0
const THICK := 1100.0
const MAP := Vector2i(2560, 800)
const STRIPS := 100  ## frames until a map is complete
const FADE := 0.8  ## seconds in which a new map replaces the old one
const WIND := Vector2(7.0, 5.2)  ## metres per second

var material: ShaderMaterial
var mirror: ShaderMaterial  ## the sky, which shows clouds only in mirrors and in the light on the land. Renewed with every map.
var land: ShaderMaterial  ## the pass over the land, on which clouds throw their shade
var painting := true
var _maps: Array[SubViewport] = []
var _paints: Array[ShaderMaterial] = []
var _sheets: Array[ColorRect] = []
var _shown := 0
var _strip := 0
var _fade := 1.0
var _moved := Vector2.ZERO
var _hurry := 0

static var _noise: ImageTexture3D
static var _file: LandFile


static func _read() -> LandFile:
	if _file == null:
		_file = LandFile.open("res://assets/sky/clouds.land")
	return _file


static func _block(name: String, size: Vector3i) -> ImageTexture3D:
	var bytes := _read().raw(name)
	var sheet := size.x * size.y * 2
	var layers: Array[Image] = []
	for i in size.z:
		layers.append(Image.create_from_data(size.x, size.y, false, Image.FORMAT_RG8, bytes.slice(i * sheet, (i + 1) * sheet)))
	var block := ImageTexture3D.new()
	block.create(Image.FORMAT_RG8, size.x, size.y, size.z, false, layers)
	return block


static func _picture(name: String, side: int, format: Image.Format) -> ImageTexture:
	var picture := Image.create_from_data(side, side, false, format, _read().raw(name))
	picture.generate_mipmaps()
	return ImageTexture.create_from_image(picture)


## Waterfalls and spray are cut from this.
static func noise() -> ImageTexture3D:
	if _noise == null:
		var size: Array = _read().about.size
		_noise = _block("noise", Vector3i(size[0], size[1], size[2]))
	return _noise


func _ready() -> void:
	material = cover_screen(self, load("res://shaders/clouds.gdshader"), -100)
	for i in 2:
		var map := SubViewport.new()
		map.size = MAP
		map.use_hdr_2d = true
		map.transparent_bg = true
		map.disable_3d = true
		map.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
		map.render_target_update_mode = SubViewport.UPDATE_DISABLED
		var sheet := ColorRect.new()
		var paint := ShaderMaterial.new()
		paint.shader = load("res://shaders/cloud_paint.gdshader")
		paint.set_shader_parameter("map_size", Vector2(MAP))
		sheet.material = paint
		map.add_child(sheet)
		add_child(map)
		_maps.append(map)
		_sheets.append(sheet)
		_paints.append(paint)
	var about := _read().about
	var block := _block("lumps", Vector3i.ONE * int(about.lumps))
	var heaps := _picture("heaps", int(about.map), Image.FORMAT_RGBA8)
	var ice := _picture("ice", int(about.ice), Image.FORMAT_R8)
	for screen: ShaderMaterial in [material, mirror, land] + _paints:
		screen.set_shader_parameter("heaps", heaps)
		screen.set_shader_parameter("thick", THICK)
		screen.set_shader_parameter("span", about.span)
		if screen == land:
			continue
		screen.set_shader_parameter("lumps", block)
		screen.set_shader_parameter("ice", ice)
		if not screen in _paints:
			screen.set_shader_parameter("map_a", _maps[0].get_texture())
			screen.set_shader_parameter("map_b", _maps[1].get_texture())


func put(name: String, value: Variant) -> void:
	material.set_shader_parameter(name, value)
	mirror.set_shader_parameter(name, value)


## Values that change what a map looks like.
func shape(name: String, value: Variant) -> void:
	put(name, value)
	land.set_shader_parameter(name, value)
	for paint in _paints:
		paint.set_shader_parameter(name, value)


## Paint the whole map at once: after a jump to another place, hour or weather.
func hurry() -> void:
	_hurry = 2


func _process(delta: float) -> void:
	_moved += WIND * delta
	material.set_shader_parameter("moved", _moved)
	land.set_shader_parameter("moved", _moved)
	if not painting:
		return
	var eye := get_viewport().get_camera_3d().global_position if get_viewport().get_camera_3d() != null else Vector3.ZERO
	if _hurry > 0:
		_hurry -= 1
		_paint(1 - _shown, 0, STRIPS, eye)
		_strip = STRIPS
		_fade = 1.0
		_swap()
	elif _strip < STRIPS:
		_paint(1 - _shown, _strip, 1, eye)
		_strip += 1
		_fade = 0.0
	else:
		_maps[1 - _shown].render_target_update_mode = SubViewport.UPDATE_DISABLED
		_fade = minf(_fade + delta / FADE, 1.0)
		material.set_shader_parameter("newer", _fade if _shown == 0 else 1.0 - _fade)
		if _fade == 1.0:
			_swap()


func _swap() -> void:
	_shown = 1 - _shown
	_strip = 0
	put("newer", float(_shown))
	var letter := "ab"[_shown]
	for name: String in ["eye_", "moved_"]:
		mirror.set_shader_parameter(name + letter, material.get_shader_parameter(name + letter))
	mirror.set_shader_parameter("moved", material.get_shader_parameter("moved_" + letter))


func _paint(index: int, strip: int, count: int, eye: Vector3) -> void:
	var paint := _paints[index]
	if strip == 0:
		# All strips of a map belong to one moment and one place.
		paint.set_shader_parameter("eye", eye)
		paint.set_shader_parameter("moved", _moved)
		material.set_shader_parameter("eye_" + "ab"[index], eye)
		material.set_shader_parameter("moved_" + "ab"[index], _moved)
	var high := MAP.y / STRIPS
	_sheets[index].position = Vector2(0, strip * high)
	_sheets[index].size = Vector2(MAP.x, high * count)
	_maps[index].render_target_update_mode = SubViewport.UPDATE_ONCE


## A sheet over the finished picture. Its priority puts it before water and everything else that is seen through.
static func cover_screen(sheet: MeshInstance3D, shader: Shader, priority: int) -> ShaderMaterial:
	var paint := ShaderMaterial.new()
	paint.shader = shader
	paint.render_priority = priority
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	sheet.mesh = quad
	sheet.material_override = paint
	sheet.cast_shadow = SHADOW_CASTING_SETTING_OFF
	sheet.custom_aabb = AABB(Vector3.ONE * -1e6, Vector3.ONE * 2e6)
	return paint
