class_name World
extends Node3D
## Builds the landscape of one scene package.

const BACKDROP_CHUNKS := 8
const Town := preload("res://scripts/town.gd")

var package: ScenePackage
var terrain: Terrain3D
var models: Models
var lakes: Lakes
var streams: Streams
var streets: Streets
var skyline: Skyline
var town: Town  # ordinary houses, where they have been surveyed
var trees: Trees
var cover: GroundCover
var rock_look := {}  # what stones need to look like the walls, see rock_skin.gdshaderinc
var indoors: Indoors
var backdrop: ShaderMaterial
var _far: Image
var _borders: ImageTexture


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
	if package.info.has("streets"):
		streets = Streets.new()
		add_child(streets)
		streets.put(streets.read(LandFile.open(package.folder.path_join(package.info.streets.file))), streets)
		_draw_borders(package.picture(package.info.streets.borders))
	if package.info.has("skyline"):
		var houses := LandFile.open(package.folder.path_join(package.info.skyline.file))
		var reach := float(houses.about.reach)
		var part := float(houses.about.cell)
		skyline = Skyline.new()
		add_child(skyline)
		skyline.put(Skyline.cells({"far": houses.raw("far"), "far.starts": houses.raw("far.starts")}, int(2.0 * reach / part), Vector2.ONE * -reach, part))
	if package.info.has("town"):
		town = Town.new()
		add_child(town)
		town.build(package.folder.path_join(package.info.town.file))
	models = Models.new()
	models.lamps.ground = ground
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
		cover.build(terrain, package.info.ground.materials, package.info.lat, package.info.lon, rock_look)
	return true


## Everything that depends on where the player is.
func follow(spot: Vector3, at_once := false) -> void:
	models.solidify(spot, 1000 if at_once else 1)
	indoors.follow(spot, at_once)
	trees.follow(spot, at_once)
	trees.solidify(spot)
	if streams != null:
		streams.follow(spot)
	if streets != null:
		streets.follow(spot)
	if skyline != null:
		skyline.follow(Vector2(spot.x, spot.z), 100000 if at_once else 20)
	if town != null:
		town.follow(spot, at_once)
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
	RenderingServer.global_shader_parameter_set("land_borders_half", 0.0)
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
	if ground.is_empty():
		# A package from before the ground analysis: grass on flat land, rock on slopes.
		terrain.material.projection_enabled = true
		terrain.material.set_shader_param("auto_slope", 1.6)
		terrain.assets.set_texture_asset(0, _texture("rock"))
		terrain.assets.set_texture_asset(1, _texture("grass"))
		return
	_lay_materials(ground.materials)


## Tells the shader of the ground which picture each material has and how it lies. Its mate takes the place 16 further on.
func _lay_materials(materials: Array) -> void:
	var known := {}
	for entry: Dictionary in JSON.parse_string(FileAccess.get_file_as_string("res://assets/terrain/materials.json")):
		if entry.folder == "terrain":
			known[entry.key] = entry
	var pictures: Array[String] = []
	var number := func(entry: Dictionary) -> int:
		var file: String = entry.texture if entry.texture != "" else entry.key
		if not pictures.has(file):
			pictures.append(file)
		return pictures.find(file)
	var paint := []
	var skin := []
	var habit := []
	for i in 32:
		paint.append(Vector4.ZERO)
		skin.append(Vector4(0, 1, 0, 0))
		habit.append(Vector4(-1, 0, 0, 0))
	var factors := {}
	for material: Dictionary in materials:
		factors[material.key] = material.factor
	var keys := factors.keys()
	for i in materials.size():
		var about: Dictionary = known[materials[i].get("texture", materials[i].key)]
		var factor: Array = materials[i].factor
		# The neutral pictures have this average brightness.
		paint[i] = Vector4(factor[0] * 0.30, factor[1] * 0.30, factor[2] * 0.30, about.alive)
		skin[i] = Vector4(number.call(about), 1.0 / about.tile, about.relief, about.gaps)
		if about.mate != "":
			var mate: Dictionary = known[about.mate]
			factor = factors.get(about.mate, factor)
			paint[i + 16] = Vector4(factor[0] * 0.30, factor[1] * 0.30, factor[2] * 0.30, mate.alive)
			skin[i + 16] = Vector4(number.call(mate), 1.0 / mate.tile, mate.relief, mate.gaps)
		habit[i] = Vector4(i + 16 if about.mate != "" else -1, about.share, about.damp, about.laid)
	var air := PackedInt32Array()
	for key: String in ["hill", "meadow", "cliff"]:
		air.append(number.call(known[key]))
	for i in pictures.size():
		terrain.assets.set_texture_asset(i, _texture(pictures[i]))
	var shader := Shader.new()  # the plugin hands on the bare text, so what it includes has to be put in by hand
	var code := FileAccess.get_file_as_string("res://shaders/ground.gdshader")
	for part: String in ["ground_look", "shade", "fallen", "sunlight"]:
		code = code.replace("#include \"%s.gdshaderinc\"" % part, FileAccess.get_file_as_string("res://shaders/%s.gdshaderinc" % part))
	shader.code = code
	terrain.material.shader_override = shader
	terrain.material.shader_override_enabled = true
	terrain.material.set_shader_param("paint", paint)
	terrain.material.set_shader_param("skin", skin)
	terrain.material.set_shader_param("habit", habit)
	terrain.material.set_shader_param("aerial", air)
	terrain.material.set_shader_param("rock", keys.find("rock"))
	terrain.material.set_shader_param("moss", keys.find("moss"))
	terrain.material.set_shader_param("soil", keys.find("soil"))
	terrain.material.set_shader_param("litter", keys.find("forest"))
	terrain.material.set_shader_param("lawn", maxi(keys.find("lawn"), 0))
	terrain.material.set_shader_param("bamboo_from", GroundCover.bamboo_line(package.info.lat, package.info.lon))
	terrain.material.set_shader_param("litter_pictures", load("res://assets/terrain/turf.png"))
	var green: Vector4 = paint[keys.find("moss")]
	var cushions := smoothstep(0.95, 1.08, green.y / green.x)  # not in dry country
	terrain.material.set_shader_param("cushions", cushions)
	var stone: Dictionary = known["rock"]
	rock_look = {"wall": Vector4(number.call(stone), number.call(known.get(stone.mate, stone)), air[2], stone.tile), "cushions": cushions, "leaves_of_rock": package.info.get("leaves_of_rock", 0.0)}
	terrain.material.set_shader_param("leaves_of_rock", rock_look.leaves_of_rock)


## A map of how far every place is from the edges of paths and from walls, for the ground and for what grows on it.
## One pixel is a metre.
func _draw_borders(picture: Image, middle := Vector2.ZERO) -> void:
	picture.convert(Image.FORMAT_RG8)
	if _borders != null and Vector2i(_borders.get_size()) == picture.get_size():
		_borders.update(picture)
	else:
		_borders = ImageTexture.create_from_image(picture)
	RenderingServer.global_shader_parameter_set("land_borders", _borders)
	RenderingServer.global_shader_parameter_set("land_borders_middle", middle)
	RenderingServer.global_shader_parameter_set("land_borders_half", picture.get_width() / 2.0)


func _texture(file: String) -> Terrain3DTextureAsset:
	var asset := Terrain3DTextureAsset.new()
	asset.name = file
	asset.albedo_texture = load("res://assets/terrain/%s_alb_ht.png" % file)
	asset.normal_texture = load("res://assets/terrain/%s_nrm_rgh.png" % file)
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
	material.set_shader_parameter("housed", float(package.info.has("skyline")))
	material.set_shader_parameter("grown", smoothstep(8000.0, 25000.0, package.info.woods.tiles.reduce(func(sum: float, tile: Dictionary) -> float: return sum + tile.count, 0.0)) if package.info.has("woods") else 1.0)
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
