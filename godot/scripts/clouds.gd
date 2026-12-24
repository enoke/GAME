class_name Clouds
extends MeshInstance3D
## Clouds as a layer above the land, see clouds.gdshader.

const BASE := 1500.0
const THICK := 1100.0

var material := ShaderMaterial.new()


static var _noise: ImageTexture3D


## Waterfalls and spray are cut from the same noise.
static func noise() -> ImageTexture3D:
	if _noise != null:
		return _noise
	var file := LandFile.open("res://assets/sky/clouds.land")
	var size: Array = file.about.size
	var bytes := file.raw("noise")
	var sheet := int(size[0]) * int(size[1]) * 2
	var layers: Array[Image] = []
	for i in int(size[2]):
		layers.append(Image.create_from_data(int(size[0]), int(size[1]), false, Image.FORMAT_RG8, bytes.slice(i * sheet, (i + 1) * sheet)))
	_noise = ImageTexture3D.new()
	_noise.create(Image.FORMAT_RG8, int(size[0]), int(size[1]), int(size[2]), false, layers)
	return _noise


func _ready() -> void:
	material.shader = load("res://shaders/clouds.gdshader")
	material.set_shader_parameter("noise", noise())
	material.set_shader_parameter("base", BASE)
	material.render_priority = -100  # before water and everything else that is seen through
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	mesh = quad
	material_override = material
	cast_shadow = SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3.ONE * -1e6, Vector3.ONE * 2e6)
