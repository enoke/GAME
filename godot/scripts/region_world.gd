class_name RegionWorld
extends World
## A whole city or county. Squares of land come and go around the player while the game runs.

const LOAD := 1250.0  # metres from the player to a square
const DROP := 1900.0
const PART := 512.0  # detailed buildings come in smaller pieces
const PART_LOAD := 620.0
const PART_DROP := 820.0
const SOLID := 64.0
const SOLID_REACH := 70.0
const FAMOUS_LOAD := 1600.0
const SKYLINE := [[2600.0, 0.0], [4500.0, 8.0], [7500.0, 14.0], [12000.0, 24.0], [20000.0, 40.0], [1e9, 70.0]]
const WADE := 1.15
## What stands along the streets: how far it is seen, how strongly its lamps shine after dark.
const STREET := {"lamp": [900.0, 9.0], "pole": [700.0, 9.0], "wire": [420.0, 0.0], "signal": [700.0, 6.0], "scooter": [170.0, 0.6], "car": [380.0, 0.8], "van": [380.0, 0.8], "truck": [380.0, 0.8]}
const LAMPS := 20
const HEADS := {"lamp": Vector3(2.15, 7.9, 0), "pole": Vector3(1.35, 5.8, 0)}

var side: float
var squares := {}  # Vector2i -> entry of scene.json
var distance: Distance
var buildings_shown := 0

var murmur := Murmur.new()
var _loaded := {}  # Vector2i -> {file, nodes, level, parts, ...}
var _waiting := {}  # keys of work that is under way
var _results: Array = []
var _mutex := Mutex.new()
var _jobs: Array[int] = []
var _town: ShaderMaterial
var _boxes: ShaderMaterial
var _road: ShaderMaterial
var _river: ShaderMaterial
var _spare: Array[Vector2i] = []  ## regions of the terrain that wait to be removed
var _furniture := {}
var _paints := {}
var _lamps: Array[SpotLight3D] = []
var _dark := 0.0
var _lit_at := Vector3.INF
var _box: BoxMesh
var _raised: ArrayMesh
var _skyline: Array[Dictionary] = []
var _skyline_at := 0
var _solids := {}  # Vector3i(cell x, cell z, 0) -> StaticBody3D, or null while it is being made
var _famous: Array = []
var _last := Vector3.INF
var _far_size: int
var _far_spacing: float


func build(source: ScenePackage) -> bool:
	package = source
	var about: Dictionary = package.info.region
	side = float(about.side)
	for entry: Dictionary in package.info.squares:
		squares[Vector2i(int(entry.column), int(entry.row))] = entry
	add_to_group("night")
	_make_terrain(package.info.ground, float(about.spacing))
	distance = Distance.new()
	add_child(distance)
	distance.build(package.folder, about)
	_far_size = int(about.far_size)
	_far_spacing = float(about.far_spacing)
	var far := Image.create_from_data(_far_size, _far_size, false, Image.FORMAT_RF, Distance._unpack(package.folder.path_join("far_height.z"), _far_size * _far_size * 4))
	_make_backdrop(far, _far_size, _far_spacing, half_extent(), Distance.packed_picture(package.folder.path_join("far_colour.z"), 2048), Vector2(-100, 4200))
	_make_materials()
	models = Models.new()
	add_child(models)
	models.add_to_group("night")
	trees = Trees.new()
	Trees.reach.z = 3000.0
	add_child(trees)
	add_child(murmur)
	cover = GroundCover.new()
	add_child(cover)
	cover.build(terrain, package.info.ground.materials, absf(package.info.lat) < 38.0)
	terrain.data.maps_changed.connect(func() -> void: cover.refresh())
	_famous = package.info.landmarks.duplicate(true)
	indoors = Indoors.new()
	add_child(indoors)
	for entry: Dictionary in _famous:
		if entry.has("indoors"):
			indoors.add(package.folder.path_join(entry.indoors), Vector3(entry.x, 0, -entry.y))
	var order := squares.keys()
	var spawn := Vector2(package.info.spawn.x, -package.info.spawn.y)
	order.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return _away(a, spawn) < _away(b, spawn))
	for i in range(0, order.size(), 12):
		_start("skyline %d" % i, _read_skyline.bind(order.slice(i, i + 12)))
	return true


func _exit_tree() -> void:
	for job in _jobs:
		WorkerThreadPool.wait_for_task_completion(job)
	_jobs.clear()


func half_extent() -> float:
	return distance.size * distance.spacing / 2.0


func backdrop_extent() -> float:
	return half_extent()


func ground(x: float, z: float) -> float:
	var key := _square_at(x, z)
	if _loaded.has(key):
		var level := terrain.data.get_surface_height(Vector3(x, 0, z))
		if not is_nan(level):  # as on the last metres before a square that is not there
			return maxf(level, wade(x, z))
	return maxf(distance.height(x, z), 0.0)


## The lowest a walker sinks in deep water at a place, or -INF where there is none.
func wade(x: float, z: float) -> float:
	var square: Dictionary = _loaded.get(_square_at(x, z), {})
	if square.is_empty() or square.level.is_empty():
		return -INF
	var count := int(sqrt(float(square.level.size())))
	var corner: Vector2 = square.corner
	var cell := (Vector2(x, z) - corner) / (side / count)
	var level: float = square.level[clampi(int(cell.y), 0, count - 1) * count + clampi(int(cell.x), 0, count - 1)]
	return level - WADE if level > -9e4 else -INF


## Walkers stay on the squares that exist, flyers may cross all of the land in sight.
func keep_inside(spot: Vector3, flying: bool) -> Vector3:
	if flying:
		var limit := half_extent() - 1500.0
		return Vector3(clampf(spot.x, -limit, limit), spot.y, clampf(spot.z, -limit, limit))
	if squares.has(_square_at(spot.x, spot.z)):
		return spot
	var best := Vector2.INF
	var flat := Vector2(spot.x, spot.z)
	for key: Vector2i in squares:
		var box := Rect2(Vector2(key) * side, Vector2.ONE * side).grow(-3.0)
		var inside := flat.clamp(box.position, box.end)
		if inside.distance_squared_to(flat) < best.distance_squared_to(flat):
			best = inside
	return Vector3(best.x, spot.y, best.y)


func _square_at(x: float, z: float) -> Vector2i:
	return Vector2i(floori(x / side), floori(z / side))


func _away(key: Vector2i, flat: Vector2) -> float:
	var corner := Vector2(key) * side
	return flat.distance_to(flat.clamp(corner, corner + Vector2.ONE * side))


func set_night(amount: float) -> void:
	_town.set_shader_parameter("night", amount)
	_boxes.set_shader_parameter("night", amount)
	for paint: ShaderMaterial in _paints.values():
		paint.set_shader_parameter("night", amount)
	_dark = amount
	_lit_at = Vector3.INF


func _make_materials() -> void:
	_town = ShaderMaterial.new()
	_town.shader = load("res://shaders/town.gdshader")
	for entry: Array in [["plaster", "walls/plaster_alb_ht"], ["plaster_bump", "walls/plaster_nrm_rgh"], ["brick", "walls/brick_alb_ht"], ["brick_bump", "walls/brick_nrm_rgh"], ["signs", "town/signs"], ["signs_upright", "town/signs_upright"]]:
		_town.set_shader_parameter(entry[0], load("res://assets/%s.png" % entry[1]))
	_boxes = ShaderMaterial.new()
	_boxes.shader = load("res://shaders/box.gdshader")
	_box = BoxMesh.new()
	_box.size = Vector3.ONE
	_road = ShaderMaterial.new()
	_road.shader = load("res://shaders/road.gdshader")
	_road.set_shader_parameter("albedo_height", load("res://assets/terrain/asphalt_alb_ht.png"))
	_road.set_shader_parameter("normal_rough", load("res://assets/terrain/asphalt_nrm_rgh.png"))
	_road.set_shader_parameter("slabs", load("res://assets/terrain/sidewalk_alb_ht.png"))
	_road.set_shader_parameter("slabs_bump", load("res://assets/terrain/sidewalk_nrm_rgh.png"))
	_road.set_shader_parameter("stones", load("res://assets/terrain/gravel_alb_ht.png"))
	var furniture := LandFile.open("res://assets/town/props.land")
	for kind: String in STREET:
		_furniture[kind] = furniture.sheet(kind, {Mesh.ARRAY_NORMAL: "normal", Mesh.ARRAY_COLOR: "colour"})
		var paint := ShaderMaterial.new()
		paint.shader = load("res://shaders/prop.gdshader")
		paint.set_shader_parameter("shine", STREET[kind][1])
		_paints[kind] = paint
	_river = ShaderMaterial.new()
	_river.shader = load("res://shaders/river.gdshader")
	_river.set_shader_parameter("ripples", Lakes._ripple_texture())
	_river.set_shader_parameter("heights", distance.height_map)
	_river.set_shader_parameter("colours", distance.colours)
	_river.set_shader_parameter("has_colours", true)
	_river.set_shader_parameter("grid_size", float(distance.size))
	_river.set_shader_parameter("grid_spacing", distance.spacing)
	var tone: Array = package.info.region.get("water_colour", [0.015, 0.04, 0.04])
	_river.set_shader_parameter("water_colour", Vector3(tone[0], tone[1], tone[2]))


# ---------------------------------------------------------------- work beside the game

func _start(key: Variant, work: Callable) -> void:
	_waiting[key] = true
	_jobs.append(WorkerThreadPool.add_task(func() -> void:
		var result: Variant = work.call()
		_mutex.lock()
		_results.append([key, result])
		_mutex.unlock()))


func _finish_all() -> void:
	for job in _jobs:
		WorkerThreadPool.wait_for_task_completion(job)
	_jobs.clear()


## Everything of a square that can be made ready without stopping the game.
func _read_square(key: Vector2i) -> Dictionary:
	var entry: Dictionary = squares[key]
	var folder := package.folder.path_join("squares")
	var name := "%d_%d" % [key.x, key.y]
	var file := LandFile.open(folder.path_join(name + ".land"))
	var cells := int(package.info.region.cells)
	var land := Terrain3DRegion.new()
	land.region_size = cells
	land.vertex_spacing = terrain.vertex_spacing
	land.location = key
	var tint := Image.new()
	tint.load_webp_from_buffer(file.raw("tint"))
	tint.convert(Image.FORMAT_RGBA8)
	tint.resize(cells, cells, Image.INTERPOLATE_BILINEAR)
	tint.generate_mipmaps()
	land.set_maps([Image.create_from_data(cells, cells, false, Image.FORMAT_RF, file.raw("height")), Image.create_from_data(cells, cells, false, Image.FORMAT_RF, file.raw("control")), tint])
	land.calc_height_range()
	var result := {"file": file, "land": land, "corner": Vector2(key) * side, "level": PackedFloat32Array(), "parts": {}, "solid": {}, "models": []}
	if file.has("level"):
		result.level = file.raw("level").to_float32_array()
	if file.has("water.vertex"):
		result.water = file.sheet("water", {Mesh.ARRAY_TEX_UV: "foam", Mesh.ARRAY_TEX_UV2: "flow"})
		result.course = Murmur.along(file.raw("water.vertex").to_vector3_array(), file.raw("water.flow").to_vector2_array(), Vector3((key.x + 0.5) * side, 0, (key.y + 0.5) * side))
	result.curtain = Waterfalls.curtain(file)
	if file.has("road.vertex"):
		result.road = file.sheet("road", {Mesh.ARRAY_TEX_UV: "place", Mesh.ARRAY_CUSTOM0: "look"})
	if file.has("solid"):
		result.starts = file.raw("solid.starts").to_int32_array()
		result.faces = file.raw("solid").to_vector3_array()
	result.street = _read_street(file)
	var woods := FileAccess.open(folder.path_join(name + ".wood"), FileAccess.READ)
	result.woods = []
	for tile: Dictionary in entry.woods:
		woods.seek(int(tile.at))
		result.woods.append([tile, woods.get_buffer(257 * 4 + int(tile.count) * Trees.BLOCK)])
	for kind: String in ["houses", "bridges"]:
		if entry.has(kind):
			result.models.append(Models.read(folder.path_join(entry[kind])))
	return result


## Copies of street furniture, by cells of 256 m so that most of them can be left out of the picture.
func _read_street(file: LandFile) -> Array:
	var result := []
	for kind: String in STREET:
		if not file.has("street." + kind):
			continue
		var rows := file.raw("street." + kind).to_float32_array()
		var cells := {}
		for i in range(0, rows.size(), 16):
			var cell := Vector2i(floori(rows[i + 3] / 256.0), floori(rows[i + 11] / 256.0))
			if not cells.has(cell):
				cells[cell] = PackedFloat32Array()
			cells[cell].append_array(rows.slice(i, i + 16))
		for cell: Vector2i in cells:
			var many := MultiMesh.new()
			many.transform_format = MultiMesh.TRANSFORM_3D
			many.use_custom_data = true
			many.mesh = _furniture[kind]
			many.instance_count = cells[cell].size() / 16
			many.buffer = cells[cell]
			result.append([kind, many, Vector2(cell) * 256.0 + Vector2.ONE * 128.0])
	return result


## Detailed buildings of one cell of 512 m.
func _read_part(file: LandFile, part: String) -> ArrayMesh:
	var name := "town.%s." % part
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = file.raw(name + "vertex").to_vector3_array()
	arrays[Mesh.ARRAY_NORMAL] = file.raw(name + "normal").to_vector3_array()
	arrays[Mesh.ARRAY_TEX_UV] = file.raw(name + "uv").to_vector2_array()
	arrays[Mesh.ARRAY_COLOR] = file.raw(name + "colour").to_color_array()
	arrays[Mesh.ARRAY_TEX_UV2] = file.raw(name + "size").to_vector2_array()
	arrays[Mesh.ARRAY_INDEX] = file.raw(name + "index").to_int32_array()
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	return mesh


## Simple boxes for the buildings of some squares, for the view from far away.
func _read_skyline(keys: Array) -> Array:
	var result := []
	for key: Vector2i in keys:
		var found := LandFile.peek(package.folder.path_join("squares/%d_%d.land" % [key.x, key.y]), ["far", "far.starts"])
		if not found.has("far") or found.far.is_empty():
			continue
		var starts: PackedInt32Array = found["far.starts"].to_int32_array()
		var across := int(side / PART)
		for cell in starts.size() - 1:
			var amount := starts[cell + 1] - starts[cell]
			if amount == 0:
				continue
			var rows: PackedFloat32Array = found.far.slice(starts[cell] * 64, starts[cell + 1] * 64).to_float32_array()
			var counts := PackedInt32Array()
			for step: Array in SKYLINE:
				var low := 0
				var high := amount
				while low < high:
					var middle := (low + high) / 2
					if rows[middle * 16 + 5] >= step[1]:
						low = middle + 1
					else:
						high = middle
				counts.append(low)
			result.append({"square": key, "cell": Vector2i(cell % across, cell / across), "rows": rows, "counts": counts, "corner": Vector2(key) * side + Vector2(cell % across, cell / across) * PART})
	return result


func _read_solid(faces: PackedVector3Array) -> ConcavePolygonShape3D:
	var shape := ConcavePolygonShape3D.new()
	shape.backface_collision = true
	shape.set_faces(faces)
	return shape


# ---------------------------------------------------------------- around the player

func follow(spot: Vector3, at_once := false) -> void:
	if at_once:
		_settle(spot)
	_collect(1000 if at_once else 1)
	distance.follow(spot)
	_update_skyline(Vector2(spot.x, spot.z), 100000 if at_once else 120)
	if at_once or spot.distance_squared_to(_last) > 100.0:
		_last = spot
		_plan(spot)
	_plan_solid(spot, at_once)
	models.solidify(spot, 1000 if at_once else 1)
	indoors.follow(spot, at_once)
	trees.follow(spot, at_once)
	trees.solidify(spot)
	cover.follow(spot, ground(spot.x, spot.z))
	_light_street(spot)
	murmur.follow(spot)


## Real light only comes from the street lamps next to the player.
func _light_street(spot: Vector3) -> void:
	if spot.distance_squared_to(_lit_at) < 64.0:
		return
	_lit_at = spot
	if _lamps.is_empty() and _dark > 0.0:
		for i in LAMPS:
			var lamp := SpotLight3D.new()
			lamp.spot_range = 17.0
			lamp.spot_angle = 68.0
			lamp.spot_attenuation = 0.9
			lamp.light_color = Color(1.0, 0.80, 0.56)
			lamp.rotation.x = -PI / 2.0
			lamp.shadow_enabled = false
			add_child(lamp)
			_lamps.append(lamp)
	var found := []
	if _dark > 0.0:
		for key: Vector2i in _loaded:
			if _away(key, Vector2(spot.x, spot.z)) > 150.0:
				continue
			var holder: Vector3 = _loaded[key].holder.position
			for entry: Array in _loaded[key].street:
				if not HEADS.has(entry[0]) or (entry[2] + Vector2(holder.x, holder.z)).distance_to(Vector2(spot.x, spot.z)) > 330.0:
					continue
				for i: int in entry[1].instance_count:
					var place: Transform3D = entry[1].get_instance_transform(i)
					var head: Vector3 = holder + place * HEADS[entry[0]]
					found.append([head.distance_squared_to(spot), head])
		found.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	for i in _lamps.size():
		_lamps[i].visible = i < found.size()
		if _lamps[i].visible:
			_lamps[i].position = found[i][1]
			_lamps[i].light_energy = 5.0 * _dark


## Load everything around a place while the player waits.
func _settle(spot: Vector3) -> void:
	for round in 3:  # squares first, then the buildings in them, then what they are made solid with
		_plan(spot)
		_plan_solid(spot, true)
		_finish_all()
		_collect(1000)


func _plan(spot: Vector3) -> void:
	_jobs = _jobs.filter(func(job: int) -> bool:
		if WorkerThreadPool.is_task_completed(job):
			WorkerThreadPool.wait_for_task_completion(job)
			return false
		return true)
	var flat := Vector2(spot.x, spot.z)
	for key: Vector2i in _loaded.keys():
		if _away(key, flat) > DROP:
			_drop_square(key)
	var here := _square_at(flat.x, flat.y)
	for row in range(here.y - 1, here.y + 2):
		for column in range(here.x - 1, here.x + 2):
			var key := Vector2i(column, row)
			if squares.has(key) and not _loaded.has(key) and not _waiting.has(key) and _away(key, flat) < LOAD:
				_start(key, _read_square.bind(key))
	for key: Vector2i in _loaded:
		var square: Dictionary = _loaded[key]
		for part: String in square.file.about.get("parts", []):
			var cell := part.split("_")
			var corner: Vector2 = square.corner + Vector2(int(cell[0]), int(cell[1])) * PART
			var away := flat.distance_to(flat.clamp(corner, corner + Vector2.ONE * PART))
			if away > PART_DROP and square.parts.has(part):
				square.parts[part].queue_free()
				square.parts.erase(part)
			elif away < PART_LOAD and not square.parts.has(part) and not _waiting.has([key, part]):
				_start([key, part], _read_part.bind(square.file, part))
	for entry: Dictionary in _famous:
		var away := flat.distance_to(Vector2(entry.x, -entry.y)) - float(entry.reach)
		for kind: String in ["file", "far"]:
			var reach := maxf(FAMOUS_LOAD, float(entry.get("switch", 0.0)) + 200.0) if kind == "file" else 14000.0
			var place := "node_" + kind
			if not entry.has(kind):
				continue
			if entry.has(place) and away > reach * 1.25:
				models.take_away(entry[place])
				entry.erase(place)
			elif not entry.has(place) and away < reach and not _waiting.has([entry.key, kind]):
				_start([entry.key, kind], Models.read.bind(package.folder.path_join(entry[kind])))


## Buildings stop the player. Only those close by need a solid shape.
func _plan_solid(spot: Vector3, at_once: bool) -> void:
	var low := Vector2i(floori((spot.x - SOLID_REACH) / SOLID), floori((spot.z - SOLID_REACH) / SOLID))
	var high := Vector2i(floori((spot.x + SOLID_REACH) / SOLID), floori((spot.z + SOLID_REACH) / SOLID))
	var across := int(side / SOLID)
	for cell: Vector3i in _solids.keys():
		if cell.x < low.x - 1 or cell.y < low.y - 1 or cell.x > high.x + 1 or cell.y > high.y + 1:
			if _solids[cell] != null:
				_solids[cell].queue_free()
			_solids.erase(cell)
	for y in range(low.y, high.y + 1):
		for x in range(low.x, high.x + 1):
			var cell := Vector3i(x, y, 0)
			var key := Vector2i(floori(float(x) / across), floori(float(y) / across))
			if _solids.has(cell) or not _loaded.has(key) or not _loaded[key].has("starts"):
				continue
			var square: Dictionary = _loaded[key]
			var i := (y - key.y * across) * across + x - key.x * across
			var first: int = square.starts[i] * 3
			var last: int = square.starts[i + 1] * 3
			_solids[cell] = null
			if last > first:
				_start(cell, _read_solid.bind(square.faces.slice(first, last)))


func _collect(limit: int) -> void:
	var lands: Array[Vector2i] = []
	for i in limit:
		_mutex.lock()
		var next: Variant = _results.pop_front()
		_mutex.unlock()
		if next == null:
			break
		var key: Variant = next[0]
		_waiting.erase(key)
		if key is Vector2i:
			_add_square(key, next[1])
			lands.append(key)
		elif key is Vector3i:
			_add_solid(key, next[1])
		elif key is String:
			_add_skyline(next[1])
		elif key[0] is Vector2i:
			_add_part(key[0], key[1], next[1])
		else:
			_add_famous(key[0], key[1], next[1])
	if not lands.is_empty():
		_clear_spare()
		terrain.data.update_maps(Terrain3DRegion.TYPE_MAX, true, false)
		_show_gaps()


func _add_square(key: Vector2i, square: Dictionary) -> void:
	if key in _spare:  # the same place again: the new one takes its seat
		terrain.data.remove_regionl(key, false)
		terrain.data.get_regions_all().erase(key)
		_spare.erase(key)
	terrain.data.add_region(square.land, false)
	var holder := Node3D.new()
	add_child(holder)
	square.holder = holder
	holder.position = Vector3((key.x + 0.5) * side, 0, (key.y + 0.5) * side)
	for kind: String in ["road", "water"]:
		if square.has(kind):
			var sheet := MeshInstance3D.new()
			sheet.mesh = square[kind]
			sheet.material_override = _road if kind == "road" else _river
			sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			holder.add_child(sheet)
	if square.curtain != null:
		holder.add_child(Waterfalls.new(square.curtain, square.file.about.falls))
	for entry: Array in square.street:
		var copies := MultiMeshInstance3D.new()
		copies.multimesh = entry[1]
		copies.material_override = _paints[entry[0]]
		copies.visibility_range_end = STREET[entry[0]][0] + 130.0
		if entry[0] == "wire":
			copies.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.add_child(copies)
	for i in square.models.size():
		if square.models[i] != null:
			square.models[i] = models.put(square.models[i], holder.position, 0.0, 0.0, 0.0)
	for i in square.woods.size():
		var tile: Dictionary = square.woods[i][0]
		trees.add_tile(_tile(key, i), holder.position + Vector3(tile.x, tile.low, tile.z), int(tile.count), square.woods[i][1], float(tile.high))
	if square.has("course"):
		murmur.add(key, square.course)
		square.erase("course")
	square.tiles = square.woods.size()
	square.erase("woods")
	_loaded[key] = square


static func _tile(key: Vector2i, i: int) -> int:
	return ((key.x + 64) * 128 + key.y + 64) * 4 + i


func _drop_square(key: Vector2i) -> void:
	var square: Dictionary = _loaded[key]
	_loaded.erase(key)
	square.erase("land")
	_spare.append(key)
	_clear_spare()
	for i: int in square.tiles:
		trees.remove_tile(_tile(key, i))
	for node: Variant in square.models:
		if node != null:
			models.take_away(node)
	square.holder.queue_free()
	murmur.drop(key)
	_show_gaps()


## Terrain3D cannot draw without any region, so the last one stays, hidden under the rings, until another one has come.
## It also keeps what was removed in its list, and trips over it once the maps are gone. So it is taken out there as well.
func _clear_spare() -> void:
	var gone := false
	while _spare.size() > (1 if _loaded.is_empty() else 0):
		var key: Vector2i = _spare.pop_front()
		terrain.data.remove_regionl(key, false)
		terrain.data.get_regions_all().erase(key)
		gone = true
	if gone:
		terrain.data.update_maps(Terrain3DRegion.TYPE_MAX, true, false)


## The rings must not cover the loaded squares.
func _show_gaps() -> void:
	var rows := PackedInt32Array()
	rows.resize(32)
	for key: Vector2i in _loaded:
		rows[key.y + 16] |= 1 << (key.x + 16)
	distance.hide_under(rows)


func _add_part(key: Vector2i, part: String, mesh: ArrayMesh) -> void:
	if not _loaded.has(key):
		return
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = _town
	_loaded[key].holder.add_child(node)
	_loaded[key].parts[part] = node


func _add_solid(cell: Vector3i, shape: ConcavePolygonShape3D) -> void:
	if not _solids.has(cell):
		return  # out of reach again
	var across := int(side / SOLID)
	var body := StaticBody3D.new()
	var holder := CollisionShape3D.new()
	holder.shape = shape
	body.add_child(holder)
	body.position = Vector3((floori(float(cell.x) / across) + 0.5) * side, 0, (floori(float(cell.y) / across) + 0.5) * side)
	add_child(body)
	_solids[cell] = body


func _add_famous(key: String, kind: String, model: Node3D) -> void:
	for entry: Dictionary in _famous:
		if entry.key == key and model != null:
			var switch := float(entry.get("switch", 0.0)) if entry.has("far") else 0.0
			entry["node_" + kind] = models.put(model, Vector3(entry.x, 0, -entry.y), switch if kind == "file" else 0.0, switch if kind == "far" else 0.0, float(entry.get("floodlight", 0.0)))


func _add_skyline(cells: Array) -> void:
	for cell: Dictionary in cells:
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.use_custom_data = true
		many.mesh = _unit_box()
		many.instance_count = cell.rows.size() / 16
		many.buffer = cell.rows
		many.visible_instance_count = 0
		var node := MultiMeshInstance3D.new()
		node.multimesh = many
		node.material_override = _boxes
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)
		_skyline.append({"node": node, "many": many, "counts": cell.counts, "corner": cell.corner, "square": cell.square, "part": "%d_%d" % [cell.cell.x, cell.cell.y]})


func _unit_box() -> ArrayMesh:
	if _raised == null:
		var arrays := _box.get_mesh_arrays()
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		for i in points.size():
			points[i].y += 0.5
		arrays[Mesh.ARRAY_VERTEX] = points
		_raised = ArrayMesh.new()
		_raised.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return _raised


## Boxes give way to the detailed buildings, and low ones are left out far away.
func _update_skyline(flat: Vector2, limit: int) -> void:
	for i in mini(limit, _skyline.size()):
		_skyline_at = (_skyline_at + 1) % _skyline.size()
		var cell := _skyline[_skyline_at]
		var amount := 0
		if not (_loaded.has(cell.square) and _loaded[cell.square].parts.has(cell.part)):
			var away := flat.distance_to(flat.clamp(cell.corner, cell.corner + Vector2.ONE * PART))
			for k in SKYLINE.size():
				if away < SKYLINE[k][0]:
					amount = cell.counts[k]
					break
		cell.node.visible = amount > 0
		if cell.many.visible_instance_count != amount:
			cell.many.visible_instance_count = amount


func _process(_delta: float) -> void:
	# Mirrored land is drawn by the water, so it has to follow the sun by hand.
	var lights := get_tree().get_nodes_in_group("sun")
	if not lights.is_empty():
		var sun: DirectionalLight3D = lights[0]
		_river.set_shader_parameter("land_light", sun.light_energy * clampf(sun.global_basis.z.y, 0.0, 1.0) * 0.5 + 0.08)
