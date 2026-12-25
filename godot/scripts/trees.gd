class_name Trees
extends Node3D
## Shows the trees of the loaded squares of land: grown models close by, simpler ones further off, pictures beyond.
## The two finest models are picked tree by tree around the player, and so is the one that throws the shadows. The third stands in cells of land.

const TILE := 1024.0
const FAR_CELL := 256.0
const MEAN := [Vector2(0, 27), Vector2(15, 27), Vector2(25, 22.5), Vector2(35, 15.5), Vector2(45, 11), Vector2(55, 7), Vector2(63, 4), Vector2(70, -7), Vector2(90, -18)]  # temperature of the year at the sea by latitude, as in planting.py
const SWING := [Vector2(0, 1), Vector2(15, 3), Vector2(25, 6.5), Vector2(36, 11), Vector2(45, 11), Vector2(56, 13), Vector2(63, 6), Vector2(90, 15)]  # half of the way from winter to summer
const PLOTS := 1024  # more than looks and their models
const NEAR_CELL := 64.0
const TALLEST := 60.0
const BLOCK := 12  # bytes per tree, see planting.py
const SOLID_RANGE := 22.0
const PACE := 3.0  # metres to go until the trees around are sorted again
const FADE := 3.0  # metres over which the finest model gives way to the second
const SPARE := 5.0  # metres that they reach further than needed, for the way until then
const PLOT := 32.0  # the trees around stand in squares of this size, so that those behind the player need not be drawn
const SHADE := 45.0  # up to here a grown model throws the shadows, beyond it the picture of a tree does

## Up to here every leaf has its true size.
static var close := 15.0
## Where the second model ends, where the simplest one ends, and where trees end altogether.
static var reach := Vector3(42.0, 120.0, 3000.0)

static var _squares := {}
static var _materials: Array[ShaderMaterial] = []  # one for each model

var count := 0
var _library: PlantLibrary
var _tiles := {}  # number -> Dictionary
var _cells := {}  # tile number * 256 + cell -> Node3D, or null while it is being built
var _finished: Array = []
var _mutex := Mutex.new()
var _jobs: Array[int] = []
var _last := Vector3.INF
var _body: RID
var _solid_at := Vector3.INF
var _shapes: Array[RID] = []
var _around := {}  # plot * PLOTS + look * 4 + model -> MultiMeshInstance3D
var _sorted: Variant = null  # what the job found: the same keys -> places and the room they take
var _month := Vector2(6, 0)  # after midwinter, latitude
var _season := Vector3(0, 1, 0)  # how far leaves have turned, how many are left, how many are new
var _autumn: PackedVector4Array = []  # by kind: colour against the green, 1 for those that fall
var _sorting := -1
var _centre := Vector3.INF


func _ready() -> void:
	_library = PlantLibrary.shared()
	if _library == null:
		push_warning("No plants. Run python -m worldgen plants")
	add_to_group("night")  # hears of the month from daylight.gd


func _exit_tree() -> void:
	for job in _jobs:
		WorkerThreadPool.wait_for_task_completion(job)
	_jobs.clear()
	if _sorting >= 0:
		WorkerThreadPool.wait_for_task_completion(_sorting)
	if _body.is_valid():
		PhysicsServer3D.free_rid(_body)
	for shape in _shapes:
		PhysicsServer3D.free_rid(shape)


## data holds 257 start numbers and then the trees. corner is the north-west corner, y the level of the lowest tree.
func add_tile(key: int, corner: Vector3, amount: int, data: PackedByteArray, high := -1.0) -> void:
	if _library == null or amount == 0:
		return
	var starts := data.slice(0, 257 * 4).to_int32_array()
	var records := data.slice(257 * 4)
	var width := 384
	var rows := ceili(amount * 3.0 / width)
	var padded := records.duplicate()
	padded.resize(width * rows * 4)
	var list := ImageTexture.create_from_image(Image.create_from_data(width, rows, false, Image.FORMAT_RGBA8, padded))
	var material := ShaderMaterial.new()
	material.shader = load("res://shaders/plant_far.gdshader")
	if _tiles.is_empty():
		_dress(corner.y)
	material.set_shader_parameter("season", _season)
	material.set_shader_parameter("autumn", _autumn)
	material.set_shader_parameter("trees", list)
	material.set_shader_parameter("pictures", _library.pictures)
	material.set_shader_parameter("shapes", _library.shapes)
	material.set_shader_parameter("frames", _library.frames)
	material.set_shader_parameter("corner", corner)
	material.set_shader_parameter("from", reach.y)
	material.set_shader_parameter("until", reach.z)
	material.set_shader_parameter("casts", SHADE)
	var holder := Node3D.new()
	add_child(holder)
	var highest := int(high * 16.0)
	if high < 0.0:
		for i in range(amount):
			highest = maxi(highest, records.decode_u16(i * BLOCK + 4))
	for cell in 16:
		var first := starts[cell * 16]
		var number := starts[cell * 16 + 16] - first
		if number == 0:
			continue
		var part := MeshInstance3D.new()
		part.mesh = _soup(number)
		part.material_override = material
		# The shader puts every tree where it belongs. The place of the node only tells it which ones: room for numbers of single meshes is scarce.
		part.position = Vector3(first, 0, number)
		var at := corner + Vector3(cell % 4, 0, cell / 4) * FAR_CELL
		part.custom_aabb = AABB(at - part.position - Vector3(12, 2, 12), Vector3(FAR_CELL + 24, highest / 16.0 + 48.0, FAR_CELL + 24))
		part.visibility_range_end = reach.z + FAR_CELL
		holder.add_child(part)
	_tiles[key] = {"corner": corner, "starts": starts, "records": records, "holder": holder, "material": material, "count": amount}
	count += amount


func remove_tile(key: int) -> void:
	if not _tiles.has(key):
		return
	var tile: Dictionary = _tiles[key]
	count -= int(tile.count)
	tile.holder.queue_free()
	_tiles.erase(key)
	for cell: int in _cells.keys():
		if cell / 256 == key:
			if _cells[cell] != null:
				_cells[cell].queue_free()
			_cells.erase(cell)


func clear() -> void:
	for key: int in _tiles.keys():
		remove_tile(key)


func set_reach(near: float, middle: float, far: float) -> void:
	reach = Vector3(near, middle, far)
	for tile: Dictionary in _tiles.values():
		tile.material.set_shader_parameter("from", middle)
		tile.material.set_shader_parameter("until", far)
		for part: MeshInstance3D in tile.holder.get_children():
			part.visibility_range_end = far + FAR_CELL
	_spans()
	for cell: int in _cells.keys():
		if _cells[cell] != null:
			_cells[cell].queue_free()
	_cells.clear()
	_last = Vector3.INF
	_centre = Vector3.INF


## Many squares in one mesh. The shader moves each to its tree and hides the rest.
static func _soup(number: int) -> ArrayMesh:
	var size := 64
	while size < number:
		size *= 2
	if _squares.has(size):
		return _squares[size]
	var points := PackedVector3Array()
	var uvs := PackedVector2Array()
	var order := PackedInt32Array()
	points.resize(size * 4)
	uvs.resize(size * 4)
	order.resize(size * 6)
	const CORNERS: Array[Vector2] = [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]
	const PATH: Array[int] = [0, 1, 2, 0, 2, 3]
	for i in size:
		for k in 4:
			uvs[i * 4 + k] = CORNERS[k]
		for k in 6:
			order[i * 6 + k] = i * 4 + PATH[k]
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = order
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_squares[size] = mesh
	return mesh


func _make_materials() -> void:
	if not _materials.is_empty():
		return
	for level in PlantLibrary.LEVELS:
		var material := ShaderMaterial.new()
		material.shader = load("res://shaders/plant.gdshader")
		for picture: String in ["leaves", "forms", "bark", "crust"]:
			material.set_shader_parameter(picture, _library.get(picture))
		material.set_shader_parameter("fine", level < 2)
		material.set_shader_parameter("casts", SHADE)
		_materials.append(material)
	_spans()


## Which leaves have turned or fallen in this month. after_winter counts from January, in the south from July.
func set_month(after_winter: int, latitude: float) -> void:
	if _month != Vector2(after_winter, latitude) and _library != null:
		_month = Vector2(after_winter, latitude)
		if not _tiles.is_empty():
			_dress(_tiles.values()[0].corner.y)
			for tile: Dictionary in _tiles.values():
				tile.material.set_shader_parameter("season", _season)
				tile.material.set_shader_parameter("autumn", _autumn)


## Works that out from the temperatures of the year. ground: metres above the sea.
func _dress(ground: float) -> void:
	var at := func(table: Array) -> float:
		for i in range(1, table.size()):
			if _month.y <= table[i].x:
				return remap(_month.y, table[i - 1].x, table[i].x, table[i - 1].y, table[i].y)
		return table[-1].y
	var mean: float = at.call(MEAN) - 0.0055 * maxf(ground, 0.0)
	var swing: float = at.call(SWING)
	var now := mean - swing * cos((_month.x - 0.2) / 12.0 * TAU)
	var bare := maxf(5.0, mean - 6.0)
	if _month.x > 6.0:
		var turn := maxf(minf(11.0, 0.72 * (mean + swing)), mean - 3.0)
		_season = Vector3(1.0 - smoothstep(turn - 1.0, turn + 2.0, now), smoothstep(bare - 1.0, bare + 2.5, now), 0.0)
	else:
		var out := smoothstep(bare - 0.5, bare + 2.5, now)
		_season = Vector3(0.0, out, 4.0 * out * (1.0 - out))
	_autumn.resize(48)
	_autumn.fill(Vector4(1, 1, 1, 0))
	var pictures := PackedVector4Array()
	pictures.resize(64)
	pictures.fill(Vector4(1, 1, 1, 0))
	for k in _library.kinds.size():
		var turned: Variant = _library.kinds[k].get("autumn")
		if turned != null and mean - swing < turned[3] and _library.bare >= 0:
			_autumn[k] = Vector4(turned[0], turned[1], turned[2], 1)
			for picture: float in _library.kinds[k].leaf:
				pictures[int(picture)] = _autumn[k]
	_make_materials()
	for material in _materials:
		material.set_shader_parameter("season", _season)
		material.set_shader_parameter("autumn", pictures)
		material.set_shader_parameter("bare", float(_library.bare))


static func _spans() -> void:
	if not _materials.is_empty():
		_materials[0].set_shader_parameter("span", Vector2(-100.0, close))
		_materials[0].set_shader_parameter("soft", Vector2(FADE, FADE))
		_materials[1].set_shader_parameter("soft", Vector2(FADE, 7.0))
		_materials[1].set_shader_parameter("span", Vector2(close, reach.x))
		_materials[2].set_shader_parameter("span", Vector2(reach.x, reach.y))


## Call often. Builds what comes into reach, a few cells at a time.
func follow(spot: Vector3, at_once := false) -> void:
	RenderingServer.global_shader_parameter_set("viewer", spot)
	if _library == null:
		return
	_make_materials()
	_collect(1000 if at_once else 3)
	_surround(spot, at_once)
	if spot.distance_squared_to(_last) < 36.0 and not at_once:
		return
	_last = spot
	var wanted := {}
	var flat := Vector2(spot.x, spot.z)
	for key: int in _tiles:
		var tile: Dictionary = _tiles[key]
		var corner := Vector2(tile.corner.x, tile.corner.z)
		if Rect2(corner, Vector2.ONE * TILE).grow(reach.y).has_point(flat):
			var low := ((flat - corner - Vector2.ONE * reach.y) / NEAR_CELL).floor().clamp(Vector2.ZERO, Vector2.ONE * 15)
			var high := ((flat - corner + Vector2.ONE * reach.y) / NEAR_CELL).floor().clamp(Vector2.ZERO, Vector2.ONE * 15)
			for row in range(int(low.y), int(high.y) + 1):
				for column in range(int(low.x), int(high.x) + 1):
					var box := Rect2(corner + Vector2(column, row) * NEAR_CELL, Vector2.ONE * NEAR_CELL)
					var nearest := flat.clamp(box.position, box.end)
					if nearest.distance_to(flat) < reach.y:
						wanted[key * 256 + (row / 4) * 64 + (column / 4) * 16 + (row % 4) * 4 + column % 4] = true
	for cell: int in _cells.keys():
		if not wanted.has(cell) and _cells[cell] != null:
			_cells[cell].queue_free()
			_cells.erase(cell)
	for cell: int in wanted:
		if _cells.has(cell):
			continue
		var tile: Dictionary = _tiles[cell / 256]
		var first: int = tile.starts[cell % 256]
		var last: int = tile.starts[cell % 256 + 1]
		if first == last:
			continue
		_cells[cell] = null
		var work := _arrange.bind(cell, tile.corner, tile.records, first, last)
		if at_once:
			work.call()
		else:
			_jobs.append(WorkerThreadPool.add_task(work))
	if at_once:
		_collect(1000)


## Keeps the two finest models on the trees next to the player, and shadows under them.
func _surround(spot: Vector3, at_once: bool) -> void:
	if _sorting >= 0 and (at_once or WorkerThreadPool.is_task_completed(_sorting)):
		WorkerThreadPool.wait_for_task_completion(_sorting)
		_sorting = -1
		_place()
	if _sorting >= 0 or spot.distance_squared_to(_centre) < PACE * PACE and not at_once:
		return
	_centre = spot
	var cells := []
	var wide := maxf(reach.x, SHADE) + SPARE
	var flat := Vector2(spot.x, spot.z)
	for tile: Dictionary in _tiles.values():
		var corner := Vector2(tile.corner.x, tile.corner.z)
		if not Rect2(corner, Vector2.ONE * TILE).grow(wide).has_point(flat):
			continue
		var low := ((flat - corner - Vector2.ONE * wide) / NEAR_CELL).floor().clamp(Vector2.ZERO, Vector2.ONE * 15)
		var high := ((flat - corner + Vector2.ONE * wide) / NEAR_CELL).floor().clamp(Vector2.ZERO, Vector2.ONE * 15)
		for row in range(int(low.y), int(high.y) + 1):
			for column in range(int(low.x), int(high.x) + 1):
				var cell := (row / 4) * 64 + (column / 4) * 16 + (row % 4) * 4 + column % 4
				if tile.starts[cell] < tile.starts[cell + 1]:
					cells.append([tile.corner, tile.records, tile.starts[cell], tile.starts[cell + 1]])
	if at_once:
		_sort(cells, spot)
		_place()
	else:
		_sorting = WorkerThreadPool.add_task(_sort.bind(cells, spot))


## Runs beside the game: which trees are near enough for which model.
func _sort(cells: Array, spot: Vector3) -> void:
	var groups := {}
	var inner := close - FADE - SPARE
	var first := ((Vector2(spot.x, spot.z) - Vector2.ONE * (maxf(reach.x, SHADE) + SPARE)) / PLOT).floor()
	for cell: Array in cells:
		var corner: Vector3 = cell[0]
		var records: PackedByteArray = cell[1]
		for i in range(cell[2], cell[3]):
			var at := i * BLOCK
			var foot := corner + Vector3(records.decode_u16(at) / 64.0, records.decode_u16(at + 4) / 16.0, records.decode_u16(at + 2) / 64.0)
			var away := spot.distance_to(foot)
			if away > maxf(reach.x, SHADE) + SPARE:
				continue
			var place := _stand(_read(records, i, corner))
			var look := int(records[at + 6]) * 4
			for level: int in [0, 1, 3]:
				if away < close + SPARE if level == 0 else away > inner and away < reach.x + SPARE if level == 1 else away < SHADE + SPARE:
					var key := look + level
					if level > 0:
						key += (int(foot.x / PLOT - first.x) + int(foot.z / PLOT - first.y) * 8 + 1) * PLOTS
					if not groups.has(key):
						groups[key] = []
					groups[key].append([away, foot, place])
	# The nearest is drawn first, so that the card need not draw much of what stands behind it.
	for key: int in groups:
		groups[key].sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
		var places := PackedFloat32Array()
		var room := AABB(groups[key][0][1], Vector3.ZERO)
		for tree: Array in groups[key]:
			places.append_array(tree[2])
			room = room.expand(tree[1])
		room = room.grow(12.0)  # half of the widest crown
		room.size.y += TALLEST
		groups[key] = [places, room]
	_sorted = groups


func _place() -> void:
	var groups: Dictionary = _sorted
	for key: int in _around:
		if not groups.has(key):
			_around[key].visible = false
	for key: int in groups:
		var places: PackedFloat32Array = groups[key][0]
		var number := places.size() / 16
		if not _around.has(key):
			var made := MultiMeshInstance3D.new()
			made.multimesh = MultiMesh.new()
			made.multimesh.transform_format = MultiMesh.TRANSFORM_3D
			made.multimesh.use_custom_data = true
			made.multimesh.mesh = _library.mesh(key % PLOTS / 4, key % 4)
			made.material_override = _materials[key % 4]
			made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if key % 4 == 3 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(made)
			_around[key] = made
		var part: MultiMeshInstance3D = _around[key]
		var room := part.multimesh.instance_count
		if room < number or room > number * 4 + 8:
			room = nearest_po2(number)
			part.multimesh.instance_count = room
		places.resize(room * 16)
		part.multimesh.visible_instance_count = number
		part.multimesh.buffer = places
		part.custom_aabb = groups[key][1]
		part.visible = true


## One tree as the graphics card wants it: its place, and in the four spare numbers its tint and, in one, how closed in it stands and how tall it is.
static func _stand(tree: Array) -> PackedFloat32Array:
	var c: float = cos(tree[3]) * tree[2] * tree[6]
	var s: float = sin(tree[3]) * tree[2] * tree[6]
	var foot: Vector3 = tree[0]
	var tint: Vector3 = tree[4]
	return PackedFloat32Array([c, 0.0, s, foot.x, 0.0, tree[2], 0.0, foot.y, -s, 0.0, c, foot.z, tint.x, tint.y, tint.z, tree[5]])


## Runs beside the game: turns the short records into places for the graphics card.
func _arrange(cell: int, corner: Vector3, records: PackedByteArray, first: int, last: int) -> void:
	var groups := {}
	for i in range(first, last):
		var tree := _read(records, i, corner)
		if not groups.has(tree[1]):
			groups[tree[1]] = PackedFloat32Array()
		groups[tree[1]].append_array(_stand(tree))
	_mutex.lock()
	_finished.append([cell, groups])
	_mutex.unlock()


## Foot, look, scale, turn, tint, crowd with height, and width of one tree. The same arithmetic as in plant_far.gdshader.
func _read(records: PackedByteArray, index: int, corner: Vector3) -> Array:
	var at := index * BLOCK
	var foot := corner + Vector3(records.decode_u16(at) / 64.0, records.decode_u16(at + 4) / 16.0, records.decode_u16(at + 2) / 64.0)
	var look := int(records[at + 6])
	var share := records[at + 7] / 255.0
	var tall := share * share * TALLEST
	var hue := records[at + 9] / 255.0 - 0.5
	# Darker and bluer than single leaves are: measured on photographs, a crown shades itself more than cards of leaves do.
	var tint := Vector3(0.61 + hue * 0.46, 0.68 + hue * 0.10, 0.92 - hue * 0.28) * pow(2.0, (records[at + 10] / 255.0 - 0.5) * 1.3)
	var crowd := roundf(records[at + 11] / 255.0 * 31.0) + minf(tall / 64.0, 0.98)
	var wide := (0.86 + 0.28 * ((records[at + 8] * 37) % 256) / 255.0) * (1.0 + 0.14 * records[at + 11] / 255.0)  # crowns of a wood meet
	return [foot, look, tall / float(_library.kinds[look / 2].height), records[at + 8] / 256.0 * TAU, tint, crowd, wide]


func _collect(limit: int) -> void:
	_jobs = _jobs.filter(func(job: int) -> bool:
		if WorkerThreadPool.is_task_completed(job):
			WorkerThreadPool.wait_for_task_completion(job)
			return false
		return true)
	for i in limit:
		_mutex.lock()
		var next: Variant = _finished.pop_front()
		_mutex.unlock()
		if next == null:
			return
		var cell: int = next[0]
		if not _cells.has(cell) or _cells[cell] != null:
			continue  # out of reach again
		var holder := Node3D.new()
		for look: int in next[1]:
			var places: PackedFloat32Array = next[1][look]
			var many := MultiMesh.new()
			many.transform_format = MultiMesh.TRANSFORM_3D
			many.use_custom_data = true
			many.mesh = _library.mesh(look, 2)
			many.instance_count = places.size() / 16
			many.buffer = places
			var part := MultiMeshInstance3D.new()
			part.multimesh = many
			part.material_override = _materials[2]
			part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			holder.add_child(part)
		add_child(holder)
		_cells[cell] = holder


## Trunks close to the player stop them.
func solidify(spot: Vector3) -> void:
	if _library == null or spot.distance_squared_to(_solid_at) < 25.0:
		return
	_solid_at = spot
	if not _body.is_valid():
		_body = PhysicsServer3D.body_create()
		PhysicsServer3D.body_set_mode(_body, PhysicsServer3D.BODY_MODE_STATIC)
		PhysicsServer3D.body_set_space(_body, get_world_3d().space)
		for i in 5:  # thickness in steps of a doubling, from 8 cm radius
			var shape := PhysicsServer3D.cylinder_shape_create()
			PhysicsServer3D.shape_set_data(shape, {"radius": 0.08 * pow(1.8, i), "height": 6.0})
			_shapes.append(shape)
	PhysicsServer3D.body_clear_shapes(_body)
	for key: int in _tiles:
		var tile: Dictionary = _tiles[key]
		var local := Vector2(spot.x - tile.corner.x, spot.z - tile.corner.z)
		if not Rect2(0, 0, TILE, TILE).grow(SOLID_RANGE).has_point(local):
			continue
		for row in range(clampi(int((local.y - SOLID_RANGE) / NEAR_CELL), 0, 15), clampi(int((local.y + SOLID_RANGE) / NEAR_CELL), 0, 15) + 1):
			for column in range(clampi(int((local.x - SOLID_RANGE) / NEAR_CELL), 0, 15), clampi(int((local.x + SOLID_RANGE) / NEAR_CELL), 0, 15) + 1):
				var cell := (row / 4) * 64 + (column / 4) * 16 + (row % 4) * 4 + column % 4
				for i in range(tile.starts[cell], tile.starts[cell + 1]):
					var tree := _read(tile.records, i, tile.corner)
					var kind: Dictionary = _library.kinds[tree[1] / 2]
					if not kind.solid or Vector2(tree[0].x - spot.x, tree[0].z - spot.z).length() > SOLID_RANGE:
						continue
					var radius: float = float(kind.radius) * tree[2]
					var step := clampi(roundi(log(maxf(radius, 0.05) / 0.08) / log(1.8)), 0, 4)
					PhysicsServer3D.body_add_shape(_body, _shapes[step], Transform3D(Basis(), tree[0] + Vector3.UP * 2.5))
