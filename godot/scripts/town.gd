extends Node3D
## The ordinary houses of a scene whose town has been surveyed. Pieces of it come and go around the player, further away
## stand plain boxes. See write() in worldgen/compose/town.py.

const LOAD := 620.0  # metres from the player to a piece
const DROP := 820.0
const SOLID_REACH := 70.0

var _file: LandFile
var _look := look()
var _boxes := Skyline.new()
var _pieces := {}  # Vector2i -> MeshInstance3D
var _solids := {}  # Vector2i -> StaticBody3D, or null where nothing stands
var _starts: PackedInt32Array
var _faces: PackedVector3Array
var _jobs := {}  # [kind, cell] -> [number of the task, list for its result]
var _last := Vector3.INF


func build(path: String) -> void:
	_file = LandFile.open(path)
	_starts = _file.raw("solid.starts").to_int32_array()
	_faces = _file.raw("solid").to_vector3_array()
	add_to_group("night")
	add_child(_boxes)
	_boxes.hidden = func(cell: Dictionary) -> bool: return _pieces.has(cell.cell)
	if _file.has("far"):
		var half := float(_file.about.half)
		var part := float(_file.about.cell)
		_boxes.put(Skyline.cells({"far": _file.raw("far"), "far.starts": _file.raw("far.starts")}, int(2.0 * half / part), Vector2.ONE * -half, part))


func _exit_tree() -> void:
	for job: Array in _jobs.values():
		WorkerThreadPool.wait_for_task_completion(job[0])


func follow(spot: Vector3, at_once := false) -> void:
	_collect(at_once)
	if at_once or spot.distance_squared_to(_last) > 25.0:
		_last = spot
		_plan(spot)
		if at_once:
			_collect(true)
	_boxes.follow(Vector2(spot.x, spot.z), 1000 if at_once else 4)


func _plan(spot: Vector3) -> void:
	var flat := Vector2(spot.x, spot.z)
	var part := float(_file.about.cell)
	var half := float(_file.about.half)
	for place: Array in _file.about.parts:
		var cell := Vector2i(int(place[0]), int(place[1]))
		var corner := Vector2(cell) * part - Vector2.ONE * half
		var away := flat.distance_to(flat.clamp(corner, corner + Vector2.ONE * part))
		if away > DROP and _pieces.has(cell):
			_pieces[cell].queue_free()
			_pieces.erase(cell)
		elif away < LOAD and not _pieces.has(cell):
			_start(["piece", cell], piece.bind(_file, "%d_%d" % [cell.x, cell.y]))
	# Houses stop the player. Only those close by need a solid shape.
	var fine := float(_file.about.solid)
	var across := int(2.0 * half / fine)
	var near := Rect2(flat + Vector2.ONE * half, Vector2.ZERO).grow(SOLID_REACH)
	var low := Vector2i((near.position / fine).floor()).clampi(0, across - 1)
	var high := Vector2i((near.end / fine).floor()).clampi(0, across - 1)
	for cell: Vector2i in _solids.keys():
		if not Rect2i(low, high - low + Vector2i.ONE).grow(1).has_point(cell):
			if _solids[cell] != null:
				_solids[cell].queue_free()
			_solids.erase(cell)
	for y in range(low.y, high.y + 1):
		for x in range(low.x, high.x + 1):
			var first := _starts[y * across + x] * 3
			var last := _starts[y * across + x + 1] * 3
			if last > first and not _solids.has(Vector2i(x, y)):
				_solids[Vector2i(x, y)] = null
				_start(["solid", Vector2i(x, y)], shape.bind(_faces.slice(first, last)))


func _start(key: Array, work: Callable) -> void:
	if _jobs.has(key):
		return
	var result := []
	_jobs[key] = [WorkerThreadPool.add_task(func() -> void: result.append(work.call())), result]


## Puts up what has been made ready beside the game, one thing in a frame.
func _collect(all: bool) -> void:
	for key: Array in _jobs.keys():
		if not all and not WorkerThreadPool.is_task_completed(_jobs[key][0]):
			continue
		WorkerThreadPool.wait_for_task_completion(_jobs[key][0])
		var made: Resource = _jobs[key][1][0]
		_jobs.erase(key)
		if key[0] == "piece":
			var node := MeshInstance3D.new()
			node.mesh = made
			node.material_override = _look
			add_child(node)
			_pieces[key[1]] = node
		elif _solids.has(key[1]):  # or it is out of reach again
			var body := StaticBody3D.new()
			var holder := CollisionShape3D.new()
			holder.shape = made
			body.add_child(holder)
			add_child(body)
			_solids[key[1]] = body
		if not all:
			return


func set_night(amount: float) -> void:
	_look.set_shader_parameter("night", amount)


# ---------------------------------------------------------------- also for the squares of a region

static func look() -> ShaderMaterial:
	var result := ShaderMaterial.new()
	result.shader = load("res://shaders/town.gdshader")
	for entry: Array in [["plaster", "walls/plaster_alb_ht"], ["plaster_bump", "walls/plaster_nrm_rgh"], ["brick", "walls/brick_alb_ht"], ["brick_bump", "walls/brick_nrm_rgh"], ["signs", "town/signs"], ["signs_upright", "town/signs_upright"], ["weather", "walls/weather"]]:
		result.set_shader_parameter(entry[0], load("res://assets/%s.png" % entry[1]))
	return result


## Detailed houses of one cell of 512 m.
static func piece(file: LandFile, part: String) -> ArrayMesh:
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


static func shape(faces: PackedVector3Array) -> ConcavePolygonShape3D:
	var result := ConcavePolygonShape3D.new()
	result.backface_collision = true
	result.set_faces(faces)
	return result
