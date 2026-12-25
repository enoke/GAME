class_name Quality
extends RefCounted
## Three settings: smooth on this kind of computer, good, and as good as it gets for still pictures.

const NAMES := ["流暢", "高", "截圖"]

static var level := 1


static func apply(viewport: Viewport, daylight: Daylight) -> void:
	viewport.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if level == 0 else Viewport.SCALING_3D_MODE_BILINEAR
	viewport.scaling_3d_scale = [0.72, 1.0, 1.0][level]
	viewport.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X][level]
	viewport.screen_space_aa = Viewport.SCREEN_SPACE_AA_SMAA
	viewport.mesh_lod_threshold = [2.0, 1.0, 0.5][level]
	furnish(daylight)


## What belongs to the world and not to one picture of it.
static func furnish(daylight: Daylight) -> void:
	var look := daylight.look
	look.ssao_enabled = level > 1
	look.ssil_enabled = level > 1
	daylight.darken_corners()
	daylight.shadow_reach = [420.0, 700.0, 1000.0][level]
	RenderingServer.directional_shadow_atlas_set_size([2048, 4096, 8192][level], level < 2)
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_ULTRA if level == 2 else RenderingServer.SHADOW_QUALITY_SOFT_LOW)  # a step more costs 0.8 ms and is hardly seen
	daylight.clouds.material.set_shader_parameter("steps", [60, 90, 220][level])
	daylight.clouds.material.set_shader_parameter("direct", level == 2)


static func next(viewport: Viewport, daylight: Daylight) -> void:
	level = (level + 1) % NAMES.size()
	apply(viewport, daylight)
