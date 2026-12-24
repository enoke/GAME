class_name Indoors
extends Node3D
## The insides of buildings. A house is read when the player comes near one of its doors, and only the storeys that can
## be seen are there: the one the player is on and its neighbours. See worldgen/indoors/store.py for the files.

const LOAD := 55.0  # metres from the walls
const DROP := 90.0
const LEAF := ["leaf_plain", "leaf_steel", "leaf_wood", "leaf_glazed"]
const SWING := 1.75  # radians that a door opens
const SIGNS := 10
const QUIET := {"panel_lamp": true, "bay_lamp": true, "notice_board": true, "computer": true, "extinguisher": true, "projector": true, "whiteboard": true, "blackboard": true, "picture": true}  # throw no shadow
const ACCENTS := [Color(0.45, 0.58, 0.55), Color(0.46, 0.53, 0.64), Color(0.66, 0.58, 0.44), Color(0.55, 0.60, 0.46), Color(0.62, 0.48, 0.42), Color(0.52, 0.53, 0.55)]  # the band along the walls

static var _pieces := {}
static var _solid := {}

var houses: Array[Dictionary] = []
var here: Dictionary = {}  ## the house that the player is in, empty outside
var storey := 0
var loading := 0

var _near: Array[Dictionary] = []
var _checked := Vector3.INF
var _mutex := Mutex.new()
var _results: Array = []
var _jobs: Array[int] = []
var _furniture: ShaderMaterial
var _boards: Array[Label3D] = []


func _ready() -> void:
	_furniture = ShaderMaterial.new()
	_furniture.shader = load("res://shaders/indoors.gdshader")
	_furniture.set_shader_parameter("furniture", true)
	if _pieces.is_empty():
		var file := LandFile.open("res://assets/indoors/pieces.land")
		for kind: String in file.about.pieces:
			_pieces[kind] = _sheet(file, kind)
	for i in SIGNS:
		var board := Label3D.new()
		board.pixel_size = 0.0011
		board.font_size = 64
		board.outline_size = 0
		board.modulate = Color(0.92, 0.92, 0.90)
		board.shaded = false
		board.visible = false
		add_child(board)
		_boards.append(board)
	RenderingServer.global_shader_parameter_set("room_size", Vector4.ZERO)


func _exit_tree() -> void:
	for job in _jobs:
		WorkerThreadPool.wait_for_task_completion(job)
	RenderingServer.global_shader_parameter_set("room_size", Vector4.ZERO)


## Take in the houses of one landmark. at is where the landmark stands.
func add(folder: String, at: Vector3) -> void:
	var list: Variant = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("index.json")))
	if not list is Array:
		return
	for entry: Dictionary in list:
		var place := Transform3D(Basis(Vector3.UP, entry.turn), at + Vector3(entry.at[0], entry.z, -entry.at[1]))
		var box := Rect2(entry.box[0], -entry.box[3], entry.box[2] - entry.box[0], entry.box[3] - entry.box[1])
		var outline := PackedVector2Array()
		for p: Array in entry.outline:
			outline.append(Vector2(p[0], -p[1]))
		houses.append({"entry": entry, "path": folder.path_join(entry.key + ".land"), "place": place, "back": place.affine_inverse(), "box": box, "outline": outline, "middle": place * Vector3(box.get_center().x, 0, box.get_center().y),
			"reach": box.size.length() / 2.0, "plans": {}, "storeys": {}, "file": null, "node": null, "waiting": {}})


func _away(house: Dictionary, spot: Vector3) -> float:
	var at: Vector3 = house.back * spot
	var flat := Vector2(at.x, at.z)
	var box: Rect2 = house.box
	return Vector2(flat.distance_to(flat.clamp(box.position, box.end)), maxf(0.0, maxf(-at.y - 8.0, at.y - float(house.entry.high)))).length()


func follow(spot: Vector3, at_once := false) -> void:
	if houses.is_empty():
		return
	if at_once or spot.distance_squared_to(_checked) > 16.0:
		_checked = spot
		_near = houses.filter(func(house: Dictionary) -> bool: return house.node != null or house.file != null or (house.middle as Vector3).distance_to(spot) < house.reach + DROP + house.entry.high)
	for round in (8 if at_once else 1):
		for house in _near:
			_plan(house, spot)
		if at_once:
			for job in _jobs:
				WorkerThreadPool.wait_for_task_completion(job)
			_jobs.clear()
		_collect(1000 if at_once else 1)
	_enter(spot)
	for house in _near:
		if house.node != null:
			_open_doors(house, spot)
	_read_signs(spot)


## Which storeys of a house should be there, and getting them.
func _plan(house: Dictionary, spot: Vector3) -> void:
	var away := _away(house, spot)
	if away > DROP:
		if house.node != null:
			house.node.queue_free()
		house.node = null
		house.file = null
		house.plans = {}
		house.storeys = {}
		house.erase("gates")
		return
	if away > LOAD and house.node == null:
		return
	if house.file == null:
		if not house.waiting.has("file"):
			_start(house, "file", LandFile.open.bind(house.path))
		return
	var about: Array = house.file.about.levels
	var wanted := {}
	var at: Vector3 = house.back * spot
	if _inside(house, at):
		var k := _level(about, at.y - 0.9)
		wanted = {k: 2}
		for j: int in [k - 1, k + 1]:
			if j >= 0 and j < about.size():
				wanted[j] = 1
	else:
		for door: Dictionary in house.entry.doors:
			wanted[_level(about, float(door.z) + 0.5)] = 2
	for k: int in house.storeys.keys():
		if not wanted.has(k):
			house.storeys[k].node.queue_free()
			house.storeys.erase(k)
	for k: int in wanted:
		var plan := int(about[k].plan)
		if not house.plans.has(plan):
			if not house.waiting.has(plan):
				_start(house, plan, _read.bind(house.file, plan))
		elif not house.storeys.has(k):
			_put(house, k, wanted[k])
			return  # one storey per step
		elif house.storeys[k].full != (wanted[k] == 2):
			house.storeys[k].full = wanted[k] == 2
			house.storeys[k].furniture.visible = wanted[k] == 2


static func _level(about: Array, height: float) -> int:
	var best := 0
	for k in about.size():
		if float(about[k].z) <= height:
			best = k
	return best


func _inside(house: Dictionary, at: Vector3) -> bool:
	if at.y < -0.6 or at.y > float(house.entry.high) + 0.5 or not (house.box as Rect2).grow(0.6).has_point(Vector2(at.x, at.z)):
		return false
	return true


func _enter(spot: Vector3) -> void:
	var found := {}
	for house in _near:
		if house.node == null:
			continue
		var at: Vector3 = house.back * spot
		if _inside(house, at) and at.y < float(house.entry.high) and Geometry2D.is_point_in_polygon(Vector2(at.x, at.z), house.outline):
			found = house
			storey = _level(house.file.about.levels, at.y - 0.9)
	if found.is_empty() != here.is_empty() or not found.is_empty() and found.path != here.path:
		var size := Vector4.ZERO
		var place := Vector4.ZERO
		if not found.is_empty():
			var box: Rect2 = found.box
			var middle: Vector3 = found.middle
			place = Vector4(middle.x, middle.z, cos(found.entry.turn), sin(found.entry.turn))
			size = Vector4(box.size.x / 2.0 + 2.5, box.size.y / 2.0 + 2.5, middle.y - 1.0, middle.y + float(found.entry.high) + 1.0)
		RenderingServer.global_shader_parameter_set("room_place", place)
		RenderingServer.global_shader_parameter_set("room_size", size)
	here = found


## Name of the house and the storey for the text on the screen.
func where() -> String:
	return "" if here.is_empty() else "%s　%dF" % [here.entry.name, int(here.file.about.levels[storey].floor)]


# ---------------------------------------------------------------- reading beside the game

func _start(house: Dictionary, key: Variant, work: Callable) -> void:
	house.waiting[key] = true
	loading += 1
	_jobs.append(WorkerThreadPool.add_task(func() -> void:
		var result: Variant = work.call()
		_mutex.lock()
		_results.append([house, key, result])
		_mutex.unlock()))


func _collect(limit: int) -> void:
	for i in limit:
		_mutex.lock()
		var next: Variant = _results.pop_front()
		_mutex.unlock()
		if next == null:
			break
		loading -= 1
		var house: Dictionary = next[0]
		house.waiting.erase(next[1])
		if next[1] is String:
			house.file = next[2]
		elif house.file != null:
			house.plans[next[1]] = next[2]
	_jobs = _jobs.filter(func(job: int) -> bool:
		if WorkerThreadPool.is_task_completed(job):
			WorkerThreadPool.wait_for_task_completion(job)
			return false
		return true)


static func _sheet(file: LandFile, name: String) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = file.raw(name + ".vertex").to_vector3_array()
	arrays[Mesh.ARRAY_CUSTOM0] = file.raw(name + ".colour")
	arrays[Mesh.ARRAY_CUSTOM1] = file.raw(name + ".normal")
	arrays[Mesh.ARRAY_INDEX] = file.raw(name + ".index").to_int32_array()
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT | Mesh.ARRAY_CUSTOM_RGBA8_SNORM << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
	return mesh


static func _many(kind: String, rows: PackedFloat32Array) -> MultiMesh:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true
	many.mesh = _pieces[kind]
	many.instance_count = rows.size() / 16
	many.buffer = rows
	return many


static func _read(file: LandFile, plan: int) -> Dictionary:
	var name := "p%d" % plan
	var shape := ConcavePolygonShape3D.new()
	shape.set_faces(file.raw(name + ".solid").to_vector3_array())
	var pieces := {}
	for kind: String in file.about.plans[plan].pieces:
		pieces[kind] = _many(kind, file.raw("%s.f.%s" % [name, kind]).to_float32_array())
	return {"mesh": _sheet(file, name), "shape": shape, "pieces": pieces, "leaves": file.raw(name + ".leaves").to_float32_array() if file.has(name + ".leaves") else PackedFloat32Array(), "signs": file.about.plans[plan].signs}


# ---------------------------------------------------------------- putting a storey in its place

func _put(house: Dictionary, k: int, wanted: int) -> void:
	if house.node == null:
		house.node = Node3D.new()
		house.node.transform = house.place
		add_child(house.node)
		house.paint = ShaderMaterial.new()
		house.paint.shader = load("res://shaders/indoors.gdshader")
		house.paint.set_shader_parameter("accent", ACCENTS[hash(house.entry.key) % ACCENTS.size()].srgb_to_linear())
		_hang_gates(house)
	var about: Dictionary = house.file.about.levels[k]
	var plan: Dictionary = house.plans[int(about.plan)]
	var node := Node3D.new()
	node.position.y = about.z
	var rooms := MeshInstance3D.new()
	rooms.mesh = plan.mesh
	rooms.material_override = house.paint
	node.add_child(rooms)
	var body := StaticBody3D.new()
	var solid := CollisionShape3D.new()
	solid.shape = plan.shape
	body.add_child(solid)
	node.add_child(body)
	var furniture := Node3D.new()
	furniture.visible = wanted == 2
	node.add_child(furniture)
	for kind: String in plan.pieces:
		var copies := MultiMeshInstance3D.new()
		copies.multimesh = plan.pieces[kind]
		copies.material_override = _furniture
		if QUIET.has(kind):
			copies.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		(node if kind.ends_with("_lamp") else furniture).add_child(copies)
	var doors := []
	var rows := {}
	for i in range(0, plan.leaves.size(), 6):
		var leaf: PackedFloat32Array = plan.leaves.slice(i, i + 6)
		var kind: String = LEAF[int(leaf[5])]
		if not rows.has(kind):
			rows[kind] = PackedFloat32Array()
		doors.append({"kind": kind, "index": rows[kind].size() / 16, "hinge": Vector3(leaf[0], 0.0, -leaf[1]), "angle": leaf[2], "wide": leaf[3], "way": leaf[4], "open": 0.0})
		rows[kind].append_array(_leaf_row(doors[-1]))
	var leaves := {}
	for kind: String in rows:
		var copies := MultiMeshInstance3D.new()
		copies.multimesh = _many(kind, rows[kind])
		copies.material_override = _furniture
		node.add_child(copies)
		leaves[kind] = copies.multimesh
	house.node.add_child(node)
	house.storeys[k] = {"node": node, "furniture": furniture, "full": wanted == 2, "doors": doors, "leaves": leaves, "signs": plan.signs, "words": about.signs}


static func _leaf_transform(door: Dictionary) -> Transform3D:
	var turn: float = door.angle + door.way * door.open * SWING
	return Transform3D(Basis(Vector3.UP, turn).scaled_local(Vector3(door.wide - 0.01, 2.09, 1.0)), door.hinge)


static func _leaf_row(door: Dictionary) -> PackedFloat32Array:
	var t := _leaf_transform(door)
	return PackedFloat32Array([t.basis.x.x, t.basis.y.x, t.basis.z.x, t.origin.x, t.basis.x.y, t.basis.y.y, t.basis.z.y, t.origin.y, t.basis.x.z, t.basis.y.z, t.basis.z.z, t.origin.z, 1, 1, 1, 0.3])


## The glass doors from outside: two leaves that slide apart.
func _hang_gates(house: Dictionary) -> void:
	house.gates = []
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true
	many.mesh = _pieces["leaf_entrance"]
	many.instance_count = house.entry.doors.size() * 2
	for i: int in house.entry.doors.size():
		var door: Dictionary = house.entry.doors[i]
		var out := Vector3(cos(door.face), 0, -sin(door.face))
		house.gates.append({"door": door, "out": out, "at": Vector3(door.place[0], door.z, -door.place[1]) - out * 0.12, "open": 0.0, "many": many, "index": i * 2})
		many.set_instance_color(i * 2, Color(1, 1, 1, 0.2))
		many.set_instance_color(i * 2 + 1, Color(1, 1, 1, 0.2))
		_slide(house.gates[-1])
	var copies := MultiMeshInstance3D.new()
	copies.multimesh = many
	copies.material_override = _furniture
	copies.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	house.node.add_child(copies)


func _slide(gate: Dictionary) -> void:
	var half: float = gate.door.width / 2.0
	var side := Vector3(gate.out.z, 0, -gate.out.x)
	for s: int in [0, 1]:
		var start: Vector3 = gate.at + side * ((-half if s == 0 else 0.0) + (-1.0 if s == 0 else 1.0) * gate.open * half * 0.94)
		gate.many.set_instance_transform(gate.index + s, Transform3D(Basis(side * half, Vector3.UP * gate.door.high, side.cross(Vector3.UP)), start))


func _open_doors(house: Dictionary, spot: Vector3) -> void:
	var at: Vector3 = house.back * spot
	var feet := at - Vector3.UP * 1.6
	for gate: Dictionary in house.gates:
		var goal := 1.0 if (gate.at as Vector3).distance_to(feet) < 2.6 + gate.door.width / 2.0 else 0.0
		if gate.open != goal:
			gate.open = move_toward(gate.open, goal, 0.045)
			_slide(gate)
	for k: int in house.storeys:
		var floor_: Dictionary = house.storeys[k]
		if absf(floor_.node.position.y - feet.y) > 2.2:
			continue
		for door: Dictionary in floor_.doors:
			var hinge: Vector3 = door.hinge
			var middle: Vector3 = hinge + Vector3(cos(door.angle), 0, -sin(door.angle)) * door.wide * 0.5
			var goal := 1.0 if Vector2(middle.x - at.x, middle.z - at.z).length() < 1.9 else 0.0
			if door.open != goal:
				door.open = move_toward(door.open, goal, 0.05)
				floor_.leaves[door.kind].set_instance_transform(door.index, _leaf_transform(door))


## Words on the plates beside the doors next to the player.
func _read_signs(spot: Vector3) -> void:
	var found := []
	if not here.is_empty() and here.storeys.has(storey):
		var floor_: Dictionary = here.storeys[storey]
		var at: Vector3 = here.back * spot
		for i: int in floor_.signs.size():
			var sign: Array = floor_.signs[i]
			var place := Vector3(sign[0], sign[2] + floor_.node.position.y, -sign[1])
			var away := place.distance_squared_to(at)
			if away < 150.0:
				found.append([away, i, place])
		found.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	for k in SIGNS:
		var board := _boards[k]
		board.visible = k < found.size()
		if not board.visible:
			continue
		var i: int = found[k][1]
		var face: float = here.storeys[storey].signs[i][3]
		var words: Array = here.storeys[storey].words[i]
		var text := str(words[1]) if words[0] == "" else "%s\n%s" % words
		if board.text != text:
			board.text = text
		var out := Vector3(cos(face), 0, -sin(face))
		board.global_transform = here.place * Transform3D(Basis(Vector3.UP.cross(out), Vector3.UP, out), found[k][2] + out * 0.012)
