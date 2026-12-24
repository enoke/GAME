class_name Lens
extends CanvasLayer
## What a real camera adds after the light: darker, softer corners, a trace of colour fringe, sharpening, grain. And the light that strays between the glasses.

var material := ShaderMaterial.new()


func _ready() -> void:
	layer = 0  # above the picture, below the writing
	material.shader = load("res://shaders/lens.gdshader")
	add_child(pane(material))


static func pane(paint: ShaderMaterial) -> ColorRect:
	var rect := ColorRect.new()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rect.material = paint
	return rect


## No threshold: every lens scatters a few percent of all light widely, which only shows around the sun, lamps and gaps of sky.
static func scatter(look: Environment) -> void:
	look.glow_enabled = true
	look.glow_blend_mode = Environment.GLOW_BLEND_MODE_MIX
	look.glow_mix = 0.035
	look.glow_normalized = true
	look.glow_intensity = 1.0
	look.glow_bloom = 1.0
	look.glow_hdr_threshold = 0.0
	look.glow_hdr_luminance_cap = 60.0
	for level in 7:
		look.set("glow_levels/%d" % (level + 1), [0.0, 1.0, 0.8, 0.7, 0.6, 0.6, 0.5][level])


func _process(_delta: float) -> void:
	material.set_shader_parameter("lines", float(get_viewport().size.y))
	material.set_shader_parameter("moment", randf())
