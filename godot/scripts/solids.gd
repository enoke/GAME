extends RefCounted
## Makes walls solid around the player. Asking the graphics card for the corners of a mesh would hold up the picture for 10 to 50 ms, so they
## are kept from the file, and the shapes are made in the background.

const Lamps := preload("res://scripts/lamps.gd")
const RANGE := 140.0  ## metres
const CORNERS := "corners"  ## on a mesh: its places and its index, until it is solid
const AT_WORK := 3
const LOOKS := 250  ## at so many pieces in one step

var _waiting: Array[Dictionary] = []  ## node, and the box around it in the world
var _next := 0
var _made := []  ## node, shape and number of the work in the background, -1 if it was done here
var _busy := 0
var _lock := Mutex.new()


## Keep the corners of all meshes of a file that has just been read.
static func remember(state: GLTFState) -> void:
	for entry: GLTFMesh in state.get_meshes():
		var from := entry.mesh
		if from == null or from.get_surface_count() == 0:
			continue
		var arrays := from.get_surface_arrays(0)
		from.get_mesh().set_meta(CORNERS, [arrays[Mesh.ARRAY_VERTEX], arrays[Mesh.ARRAY_INDEX]])
		var material := from.get_surface_material(0)
		if material != null and material.resource_name == "lamp":
			Lamps.remember(from.get_mesh(), arrays[Mesh.ARRAY_VERTEX], arrays[Mesh.ARRAY_INDEX])


static func forget(node: MeshInstance3D) -> void:
	if node.mesh.has_meta(CORNERS):
		node.mesh.remove_meta(CORNERS)


func add(node: MeshInstance3D) -> void:
	_waiting.append({"node": node, "box": AABB()})


func take_away(model: Node3D) -> void:
	_waiting = _waiting.filter(func(entry: Dictionary) -> bool: return not model.is_ancestor_of(entry.node))


## Called in every step. Returns how many pieces became solid.
func follow(spot: Vector3, at_once := false) -> int:
	for k in _waiting.size() if at_once else mini(LOOKS, _waiting.size()):
		if _waiting.is_empty() or _busy >= AT_WORK and not at_once:
			break
		_next = (_next if _next > 0 else _waiting.size()) - 1
		var entry := _waiting[mini(_next, _waiting.size() - 1)]
		if entry.box.size == Vector3.ZERO:
			entry.box = (entry.node.global_transform * entry.node.get_aabb()).grow(RANGE)
		if entry.box.has_point(Vector3(spot.x, clampf(spot.y, entry.box.position.y, entry.box.end.y), spot.z)):
			_waiting.erase(entry)
			_busy += 1
			var corners: Array = entry.node.mesh.get_meta(CORNERS, [])
			forget(entry.node)
			if at_once:
				_make(entry.node, corners, -1)
			else:
				WorkerThreadPool.add_task(func() -> void: _make(entry.node, corners, WorkerThreadPool.get_caller_task_id()))
	var added := 0
	while true:
		_lock.lock()
		var next: Array = _made.pop_back() if not _made.is_empty() else []
		_lock.unlock()
		if next.is_empty():
			if at_once and _busy > 0:
				OS.delay_msec(1)
				continue
			break
		_busy -= 1
		if next[2] >= 0:
			WorkerThreadPool.wait_for_task_completion(next[2])
		if is_instance_valid(next[0]) and next[1] != null:
			var body := StaticBody3D.new()
			var solid := CollisionShape3D.new()
			solid.shape = next[1]
			body.add_child(solid)
			next[0].add_child(body)
			added += 1
			if not at_once:
				break
	return added


func _make(node: Variant, corners: Array, task: int) -> void:
	var shape: ConcavePolygonShape3D = null
	if not corners.is_empty():
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = corners[0]
		arrays[Mesh.ARRAY_INDEX] = corners[1]
		var tool := SurfaceTool.new()
		tool.create_from_arrays(arrays)
		tool.deindex()
		shape = ConcavePolygonShape3D.new()
		shape.set_faces(tool.commit_to_arrays()[Mesh.ARRAY_VERTEX])
	_lock.lock()
	_made.append([node, shape, task])
	_lock.unlock()
