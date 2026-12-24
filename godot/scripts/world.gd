class_name World
extends Node3D
## Builds the landscape of one scene package.

const BACKDROP_CHUNKS := 8

var package: ScenePackage
var terrain: Terrain3D
var models: Models
var lakes: Lakes
var streams: Streams
var trees: Trees
var cover: GroundCover
var indoors: Indoors
var backdrop: ShaderMaterial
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
	lakes = Lakes.new()
	add_child(lakes)
	lakes.build(package)
	if package.info.has("water"):
		streams = Streams.new()
		add_child(streams)
		var picture := package.picture(package.info.ground.far_colour)
		picture.generate_mipmaps()
		streams.build(package, ImageTexture.create_from_image(far), ImageTexture.create_from_image(picture))
	models = Models.new()
	add_child(models)
	models.build(package)
	indoors = Indoors.new()
	add_child(indoors)
	for entry: Dictionary in package.info.get("models", []):
		if entry.has("indoors"):
			indoors.add(package.folder.path_join(entry.indoors), Vector3.ZERO)
	trees = Trees.new()
	Trees.reach.z = 6000.0  # the whole square, or the far shore would show bare ground
	add_child(trees)
	var woods: Dictionary = package.info.get("woods", {})
	if not woods.is_empty():
		var file := FileAccess.open(package.folder.path_join(woods.file), FileAccess.READ)
		for i in woods.tiles.size():
			var tile: Dictionary = woods.tiles[i]
			file.seek(int(tile.at))
			trees.add_tile(i, Vector3(tile.x, tile.low, tile.z), int(tile.count), file.get_buffer(257 * 4 + int(tile.count) * Trees.BLOCK))
	if package.info.has("ground"):
		cover = GroundCover.new()
		add_child(cover)
		cover.build(terrain, package.info.ground.materials, absf(package.info.lat) < 38.0)
	return true


## Everything that depends on where the player is.
func follow(spot: Vector3, at_once := false) -> void:
	models.solidify(spot, 1000 if at_once else 1)
	indoors.follow(spot, at_once)
	trees.follow(spot, at_once)
	trees.solidify(spot)
	if streams != null:
		streams.follow(spot)
	if cover != null:
		cover.follow(spot, ground(spot.x, spot.z))


func ground(x: float, z: float) -> float:
	var edge := half_extent() - 4.0
	if absf(x) > edge or absf(z) > edge:
		return _backdrop_height(x, z)
	# get_height() snaps to the corner of a cell; this one follows the slope.
	return maxf(maxf(terrain.data.get_surface_height(Vector3(x, 0, z)), lakes.floor_at(x, z) if lakes != null else -INF), wade(x, z))


func _backdrop_height(x: float, z: float) -> float:
	var side := int(package.info.far.size)
	var at := Vector2(x, z) / float(package.info.far.spacing) + Vector2.ONE * (side / 2)
	var cell := Vector2i(at.floor()).clampi(0, side - 2)
	var part := at - Vector2(cell)
	var top := lerpf(_far.get_pixel(cell.x, cell.y).r, _far.get_pixel(cell.x + 1, cell.y).r, part.x)
	var bottom := lerpf(_far.get_pixel(cell.x, cell.y + 1).r, _far.get_pixel(cell.x + 1, cell.y + 1).r, part.x)
	return maxf(lerpf(top, bottom, part.y), 0.0 if package.info.get("sea", false) else -INF)


## Where a player who left the map is put back.
func keep_inside(spot: Vector3, flying: bool) -> Vector3:
	var limit := backdrop_extent() - 2000.0 if flying else half_extent() - 60.0
	return Vector3(clampf(spot.x, -limit, limit), spot.y, clampf(spot.z, -limit, limit))


## The lowest a walker sinks in water that has no floor of its own.
func wade(x: float, z: float) -> float:
	return streams.wade(x, z) if streams != null else -INF


func half_extent() -> float:
	return package.info.near.size * package.info.near.spacing / 2.0


func backdrop_extent() -> float:
	return (package.info.far.size - 1) * package.info.far.spacing / 2.0


func _build_terrain(near: Image) -> void:
	var ground: Dictionary = package.info.get("ground", {})
	_make_terrain(ground, package.info.near.spacing)
	var corner := -half_extent()
	if ground.is_empty():
		terrain.data.import_images([near, null, null], Vector3(corner, 0, corner), 0.0, 1.0)
		return
	var tint := package.picture(ground.tint)
	terrain.data.import_images([near, package.raw_image(ground.control, int(package.info.near.size)), tint], Vector3(corner, 0, corner), 0.0, 1.0)


func _make_terrain(ground: Dictionary, spacing: float) -> void:
	terrain = Terrain3D.new()
	terrain.name = "Terrain"
	terrain.free_editor_textures = false
	terrain.vertex_spacing = spacing
	terrain.region_size = Terrain3D.SIZE_1024
	terrain.collision_mode = Terrain3DCollision.DYNAMIC_GAME
	add_child(terrain)
	terrain.region_size = Terrain3D.SIZE_1024  # once more: before it is in the tree, it only takes this for maps that are imported
	terrain.material.world_background = Terrain3DMaterial.NONE
	terrain.material.auto_shader_enabled = ground.is_empty()
	# Project from the side on cliffs, otherwise the pattern stretches.
	terrain.material.projection_enabled = true
	terrain.material.dual_scaling_enabled = true
	terrain.material.macro_variation_enabled = true
	terrain.material.set_shader_param("auto_slope", 1.6)
	terrain.material.set_shader_param("blend_sharpness", 0.9)
	if ground.is_empty():
		# A package from before the ground analysis: grass on flat land, rock on slopes.
		terrain.assets.set_texture_asset(0, _texture("Rock", "rock", 0.11))
		terrain.assets.set_texture_asset(1, _texture("Grass", "grass", 0.25))
		return
	for i in ground.materials.size():
		var material: Dictionary = ground.materials[i]
		var asset := _texture(material.key, material.get("texture", material.key), 1.0 / float(material.tile))
		var factor: Array = material.factor
		# The plugin takes this for a screen colour and makes it linear. The factor is linear already.
		asset.albedo_color = Color(factor[0], factor[1], factor[2]).linear_to_srgb()
		terrain.assets.set_texture_asset(i, asset)


func _texture(label: String, file: String, uv_scale: float) -> Terrain3DTextureAsset:
	var asset := Terrain3DTextureAsset.new()
	asset.name = label
	asset.albedo_texture = load("res://assets/terrain/%s_alb_ht.png" % file)
	asset.normal_texture = load("res://assets/terrain/%s_nrm_rgh.png" % file)
	asset.uv_scale = uv_scale
	# Turn and shift the repeats, so the pattern does not show from far away.
	asset.detiling_rotation = 0.08
	asset.detiling_shift = 0.25
	return asset


func _build_backdrop(far: Image) -> void:
	_far = far
	var picture: Texture2D = null
	if package.info.has("ground"):
		var colours := package.picture(package.info.ground.far_colour)
		colours.generate_mipmaps()
		picture = ImageTexture.create_from_image(colours)
	_make_backdrop(far, int(package.info.far.size), float(package.info.far.spacing), half_extent(), picture, Vector2(package.info.far.min, package.info.far.max))


func _make_backdrop(far: Image, side: int, spacing: float, inner: float, colours: Texture2D, span: Vector2) -> void:
	var material := ShaderMaterial.new()
	material.shader = load("res://shaders/backdrop.gdshader")
	material.set_shader_parameter("heights", ImageTexture.create_from_image(far))
	material.set_shader_parameter("grid_size", side)
	material.set_shader_parameter("spacing", spacing)
	material.set_shader_parameter("near_half", inner)
	material.set_shader_parameter("snow_line", _snow_line(package.info.lat))
	material.set_shader_parameter("has_colours", colours != null)
	if colours != null:
		material.set_shader_parameter("colours", colours)
	var cells := (side - 1) / BACKDROP_CHUNKS
	var width := cells * spacing
	var mesh := PlaneMesh.new()
	mesh.size = Vector2(width, width)
	var fold := 1 if cells <= 128 else 2  # a large backdrop is far away and gets by with every other point
	mesh.subdivide_width = cells / fold - 1
	mesh.subdivide_depth = cells / fold - 1
	mesh.material = material
	backdrop = material
	var low := span.x - 20.0
	mesh.custom_aabb = AABB(Vector3(-width / 2, low, -width / 2), Vector3(width, span.y - low + 20.0, width))
	for row in BACKDROP_CHUNKS:
		for column in BACKDROP_CHUNKS:
			var chunk := MeshInstance3D.new()
			chunk.mesh = mesh
			chunk.position = Vector3(column - BACKDROP_CHUNKS / 2.0 + 0.5, 0, row - BACKDROP_CHUNKS / 2.0 + 0.5) * width
			if maxf(absf(chunk.position.x), absf(chunk.position.z)) + width / 2.0 < inner - 2.0 * spacing:
				chunk.free()
				continue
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
