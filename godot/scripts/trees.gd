class_name Trees
extends Node3D
## Shows the trees of the loaded squares of land: grown models close by, simpler ones further off, pictures beyond.

const TILE := 1024.0
const FAR_CELL := 256.0
const NEAR_CELL := 64.0
const TALLEST := 60.0
const BLOCK := 12  # bytes per tree, see planting.py
const SOLID_RANGE := 22.0

## Where the grown model ends, where the simple one ends, and where trees end altogether.
static var reach := Vector3(48.0, 150.0, 3000.0)

static var _squares := {}
static var _near: ShaderMaterial
static var _middle: ShaderMaterial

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


func _ready() -> void:
	_library = PlantLibrary.shared()
	if _library == null:
		push_warning("No plants. Run python -m worldgen plants")


func _exit_tree() -> void:
	for job in _jobs:
		WorkerThreadPool.wait_for_task_completion(job)
	_jobs.clear()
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
	material.set_shader_parameter("trees", list)
	material.set_shader_parameter("pictures", _library.pictures)
	material.set_shader_parameter("shapes", _library.shapes)
	material.set_shader_parameter("frames", _library.frames)
	material.set_shader_parameter("corner", corner)
	material.set_shader_parameter("from", reach.y)
	material.set_shader_parameter("until", reach.z)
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
		part.set_instance_shader_parameter("first", first)
		part.set_instance_shader_parameter("amount", number)
		var at := corner + Vector3(cell % 4, 0, cell / 4) * FAR_CELL
		part.custom_aabb = AABB(at - Vector3(12, 2, 12), Vector3(FAR_CELL + 24, highest / 16.0 + 48.0, FAR_CELL + 24))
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
	if _near != null:
		_near.set_shader_parameter("span", Vector2(-100.0, near))
		_middle.set_shader_parameter("span", Vector2(near, middle))
	for cell: int in _cells.keys():
		if _cells[cell] != null:
			_cells[cell].queue_free()
	_cells.clear()
	_last = Vector3.INF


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


func _materials() -> void:
	if _near != null:
		return
	for middle in 2:
		var material := ShaderMaterial.new()
		material.shader = load("res://shaders/plant.gdshader")
		material.set_shader_parameter("leaves", _library.leaves)
		material.set_shader_parameter("bark", _library.bark)
		material.set_shader_parameter("span", Vector2(-100.0, reach.x) if middle == 0 else Vector2(reach.x, reach.y))
		if middle == 0:
			_near = material
		else:
			_middle = material


## Call often. Builds what comes into reach, a few cells at a time.
func follow(spot: Vector3, at_once := false) -> void:
	RenderingServer.global_shader_parameter_set("viewer", spot)
	if _library == null:
		return
	_materials()
	_collect(1000 if at_once else 3)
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


## Runs beside the game: turns the short records into places for the graphics card.
func _arrange(cell: int, corner: Vector3, records: PackedByteArray, first: int, last: int) -> void:
	var groups := {}
	for i in range(first, last):
		var tree := _read(records, i, corner)
		var look: int = tree[1]
		var scale: float = tree[2] / float(_library.kinds[look / 2].height)
		var c := cos(tree[3]) * scale
		var s := sin(tree[3]) * scale
		var foot: Vector3 = tree[0]
		var tint: Vector3 = tree[4]
		if not groups.has(look):
			groups[look] = PackedFloat32Array()
		groups[look].append_array(PackedFloat32Array([c, 0.0, s, foot.x, 0.0, scale, 0.0, foot.y, -s, 0.0, c, foot.z, tint.x, tint.y, tint.z, 0.0]))
	_mutex.lock()
	_finished.append([cell, groups])
	_mutex.unlock()


## Foot, look, height, turn and tint of one tree. The same arithmetic as in plant_far.gdshader.
static func _read(records: PackedByteArray, index: int, corner: Vector3) -> Array:
	var at := index * BLOCK
	var foot := corner + Vector3(records.decode_u16(at) / 64.0, records.decode_u16(at + 4) / 16.0, records.decode_u16(at + 2) / 64.0)
	var share := records[at + 7] / 255.0
	var shift := records[at + 9] / 255.0 - 0.5
	var tint := Vector3(1.0 + shift * 0.42, 1.0 + shift * 0.2, 1.0 - shift * 0.1) * (0.82 + 0.36 * records[at + 10] / 255.0)
	return [foot, int(records[at + 6]), share * share * TALLEST, records[at + 8] / 256.0 * TAU, tint]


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
			for middle in 2:
				var many := MultiMesh.new()
				many.transform_format = MultiMesh.TRANSFORM_3D
				many.use_custom_data = true
				many.mesh = _library.mesh(look, middle == 1)
				many.instance_count = places.size() / 16
				many.buffer = places
				var part := MultiMeshInstance3D.new()
				part.multimesh = many
				part.material_override = _near if middle == 0 else _middle
				if middle == 0:
					part.visibility_range_end = reach.x + 60.0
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
					var radius: float = float(kind.radius) * tree[2] / float(kind.height)
					var step := clampi(roundi(log(maxf(radius, 0.05) / 0.08) / log(1.8)), 0, 4)
					PhysicsServer3D.body_add_shape(_body, _shapes[step], Transform3D(Basis(), tree[0] + Vector3.UP * 2.5))
