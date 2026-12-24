class_name World
extends Node3D
## Builds the landscape of one scene package.

const BACKDROP_CHUNKS := 8

var package: ScenePackage
var terrain: Terrain3D
var _far: Image


func build(source: ScenePackage) -> bool:
	package = source
	var near := package.height_image("near")
	var far := package.height_image("far")
	if near == null or far == null:
		return false
	_build_terrain(near)
	_build_backdrop(far)
	if package.info.get("sea", false):
		_build_sea()
	return true


func ground(x: float, z: float) -> float:
	var edge := half_extent() - 4.0
	if absf(x) > edge or absf(z) > edge:
		return _backdrop_height(x, z)
	# get_height() snaps to the corner of a cell; this one follows the slope.
	return terrain.data.get_surface_height(Vector3(x, 0, z))


func _backdrop_height(x: float, z: float) -> float:
	var side := int(package.info.far.size)
	var at := Vector2(x, z) / float(package.info.far.spacing) + Vector2.ONE * (side / 2)
	var cell := Vector2i(at.floor()).clampi(0, side - 2)
	var part := at - Vector2(cell)
	var top := lerpf(_far.get_pixel(cell.x, cell.y).r, _far.get_pixel(cell.x + 1, cell.y).r, part.x)
	var bottom := lerpf(_far.get_pixel(cell.x, cell.y + 1).r, _far.get_pixel(cell.x + 1, cell.y + 1).r, part.x)
	return maxf(lerpf(top, bottom, part.y), 0.0 if package.info.get("sea", false) else -INF)


func half_extent() -> float:
	return package.info.near.size * package.info.near.spacing / 2.0


func backdrop_extent() -> float:
	return (package.info.far.size - 1) * package.info.far.spacing / 2.0


func _build_terrain(near: Image) -> void:
	terrain = Terrain3D.new()
	terrain.name = "Terrain"
	terrain.free_editor_textures = false
	terrain.vertex_spacing = package.info.near.spacing
	terrain.region_size = Terrain3D.SIZE_1024
	terrain.collision_mode = Terrain3DCollision.DYNAMIC_GAME
	add_child(terrain)
	terrain.material.world_background = Terrain3DMaterial.NONE
	terrain.material.auto_shader_enabled = true
	# Project from the side on cliffs, otherwise the pattern stretches.
	terrain.material.projection_enabled = true
	terrain.material.dual_scaling_enabled = true
	terrain.material.macro_variation_enabled = true
	terrain.material.set_shader_param("auto_slope", 1.6)
	terrain.material.set_shader_param("blend_sharpness", 0.9)
	terrain.assets.set_texture_asset(0, _texture("Rock", "rock023", 0.08))
	terrain.assets.set_texture_asset(1, _texture("Grass", "ground037", 0.12))
	var corner := -half_extent()
	terrain.data.import_images([near, null, null], Vector3(corner, 0, corner), 0.0, 1.0)


func _texture(label: String, file: String, uv_scale: float) -> Terrain3DTextureAsset:
	var asset := Terrain3DTextureAsset.new()
	asset.name = label
	asset.albedo_texture = load("res://assets/terrain/%s_alb_ht.png" % file)
	asset.normal_texture = load("res://assets/terrain/%s_nrm_rgh.png" % file)
	asset.uv_scale = uv_scale
	return asset


func _build_backdrop(far: Image) -> void:
	_far = far
	var side := int(package.info.far.size)
	var spacing := float(package.info.far.spacing)
	var material := ShaderMaterial.new()
	material.shader = load("res://shaders/backdrop.gdshader")
	material.set_shader_parameter("heights", ImageTexture.create_from_image(far))
	material.set_shader_parameter("grid_size", side)
	material.set_shader_parameter("spacing", spacing)
	material.set_shader_parameter("near_half", half_extent())
	material.set_shader_parameter("snow_line", _snow_line(package.info.lat))
	var cells := (side - 1) / BACKDROP_CHUNKS
	var width := cells * spacing
	var mesh := PlaneMesh.new()
	mesh.size = Vector2(width, width)
	mesh.subdivide_width = cells - 1
	mesh.subdivide_depth = cells - 1
	mesh.material = material
	var low := float(package.info.far.min) - 20.0
	mesh.custom_aabb = AABB(Vector3(-width / 2, low, -width / 2), Vector3(width, float(package.info.far.max) - low + 20.0, width))
	for row in BACKDROP_CHUNKS:
		for column in BACKDROP_CHUNKS:
			var chunk := MeshInstance3D.new()
			chunk.mesh = mesh
			chunk.position = Vector3(column - BACKDROP_CHUNKS / 2.0 + 0.5, 0, row - BACKDROP_CHUNKS / 2.0 + 0.5) * width
			chunk.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(chunk)


## Rough permanent snow line: about 5000 m in the tropics, 1000 m in Iceland.
func _snow_line(latitude: float) -> float:
	return maxf(0.0, 5200.0 - 66.0 * maxf(0.0, absf(latitude) - 0.0))


func _build_sea() -> void:
	var sea := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * 120000.0
	var water := StandardMaterial3D.new()
	water.albedo_color = Color(0.03, 0.09, 0.13)
	water.roughness = 0.18
	water.metallic_specular = 0.5
	plane.material = water
	sea.mesh = plane
	sea.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sea)
