extends SubViewport
## Reads how bright the picture is, as a camera does before it takes one. Godot's own meter knows only the mean of all light, so that a strip of
## bright sky keeps the wood below it black. This one takes the middle of all that is not white.

const SPOTS := Vector2i(32, 18)
const EVERY := 5  ## frames from one reading to the next
const WHITE := 225.0

var middle := 0.0  ## of 255, on the screen; 0 when nothing is known
var fresh := false  ## a reading nobody has used yet
var _frame := 0
var _asked := false


func _ready() -> void:
	size = SPOTS
	disable_3d = true
	render_target_update_mode = SubViewport.UPDATE_DISABLED
	var pane := TextureRect.new()
	pane.texture = get_tree().root.get_texture()
	pane.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pane.size = SPOTS
	add_child(pane)


## Asks for a reading now and then. It comes a few frames later, so that the graphics card does not have to wait.
func ask() -> void:
	_frame += 1
	var device := RenderingServer.get_rendering_device()
	if _asked or device == null or _frame % EVERY != 0:
		return
	_asked = true
	render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	if device.texture_get_data_async(RenderingServer.texture_get_rd_texture(get_texture().get_rid()), 0, _read) != OK:
		_asked = false


func _read(bytes: PackedByteArray) -> void:
	var known: Array[float] = []
	for i in range(0, bytes.size() - 3, 4):
		var light := bytes[i] * 0.2126 + bytes[i + 1] * 0.7152 + bytes[i + 2] * 0.0722
		if light < WHITE:
			known.append(light)
	known.sort()
	middle = known[known.size() / 2] if known.size() > SPOTS.x * SPOTS.y / 5 else 0.0
	fresh = true
	_asked = false
