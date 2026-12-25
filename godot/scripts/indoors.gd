class_name Indoors
extends Node3D
## The insides of buildings. A house is read when the player comes near one of its doors, and only the storeys that can
## be seen are there: the one the player is on and its neighbours. See worldgen/indoors/store.py for the files.

const LOAD := 24.0  # metres from a door. Nothing inside shows before its leaves open, see "doorway" in surface.gdshader.
const DROP := 45.0
const LEAF := ["leaf_plain", "leaf_steel", "leaf_wood", "leaf_glazed", "leaf_lift", "leaf_cream", "leaf_louvre", "leaf_blue", "leaf_cherry"]
const SWING := 1.75  # radians that a door opens
const SIGNS := 10
const HEAP := 4500  # corners in one piece of what is solid: the physics sorts the triangles when they are added, 60 ms for a whole storey
const WORK := 3000  # microseconds in one step for all houses together, so that nobody notices how a storey is put together
const QUIET := {"panel_lamp": true, "bay_lamp": true, "notice_board": true, "notice_board_b": true, "notice_board_c": true, "computer": true, "extinguisher": true, "projector": true, "whiteboard": true, "blackboard": true, "picture": true, "books": true, "papers": true, "mug": true, "drink": true, "bottle": true, "laptop": true, "desk_lamp": true, "pens": true, "tray": true, "tissue": true}  # throw no shadow
const ACCENTS := [Color(0.45, 0.58, 0.55), Color(0.46, 0.53, 0.64), Color(0.66, 0.58, 0.44), Color(0.55, 0.60, 0.46), Color(0.62, 0.48, 0.42), Color(0.52, 0.53, 0.55)]  # the band along the walls

static var _pieces := {}
static var _quiet := {}  # pieces that throw no shadow

var houses: Array[Dictionary] = []
var here: Dictionary = {}  ## the house that the player is in, empty outside
var storey := 0
var loading := 0
var ride := {}  ## the way of the lift that the player stands in: house, lift, from, goal (storeys counted from the lowest) and the seconds since the button

var _near: Array[Dictionary] = []
var _checked := Vector3.INF
var _mutex := Mutex.new()
var _results: Array = []
var _jobs: Array[int] = []
var _shader: Shader
var _pane: Shader
var _prints: Texture2D  # kept, because it would be read from the disk again for the next house
var _until := 0  # when the work of this step has to stop
var _boards: Array[Label3D] = []
var _hint := Label.new()  # what one can do in a lift
var _barrier := CollisionShape3D.new()  # stands in the door of a lift under way
var _spot := Vector3.ZERO


func _ready() -> void:
	_shader = load("res://shaders/indoors.gdshader")
	_pane = load("res://shaders/pane.gdshader")
	_prints = load("res://assets/indoors/prints.png")
	if _pieces.is_empty():
		var file := LandFile.open("res://assets/indoors/pieces.land")
		for kind: String in file.about.pieces:
			_pieces[kind] = _sheet(file, kind)
			_quiet[kind] = QUIET.has(kind) or file.about.pieces[kind].get("quiet", false)
	for i in SIGNS:
		var board := Label3D.new()
		board.pixel_size = 0.0007  # letters of 4.5 cm
		board.font_size = 64
		board.outline_size = 0
		board.modulate = Color(0.92, 0.92, 0.90)
		board.shaded = false
		board.visible = false
		add_child(board)
		_boards.append(board)
	RenderingServer.global_shader_parameter_set("room_size", Vector4.ZERO)
	var layer := CanvasLayer.new()
	add_child(layer)
	_hint.add_theme_font_size_override("font_size", 22)
	_hint.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE, Control.PRESET_MODE_MINSIZE, 64)
	_hint.grow_vertical = Control.GROW_DIRECTION_BEGIN
	layer.add_child(_hint)
	var box := BoxShape3D.new()
	box.size = Vector3(0.1, 2.2, 1.3)
	_barrier.shape = box
	_barrier.disabled = true
	var body := StaticBody3D.new()
	body.add_child(_barrier)
	add_child(body)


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
		var outline := _ring(entry.outline)
		houses.append({"entry": entry, "path": folder.path_join(entry.key + ".land"), "place": place, "back": place.affine_inverse(), "box": box, "outline": outline, "middle": place * Vector3(box.get_center().x, 0, box.get_center().y),
			"head": _ring(entry.get("head", [])), "halls": entry.get("halls", []).map(func(hall: Array) -> Array: return [hall[0], _ring(hall[1])]), "reach": box.size.length() / 2.0, "plans": {}, "storeys": {}, "file": null, "node": null, "waiting": {}})
	_warm_up()


## The driver of the graphics card needs seconds to translate the shader of the rooms when it sees it for the first time.
## Better now, while the scene loads, than on the threshold of the first house: draw one chair of no size.
func _warm_up() -> void:
	var look := ShaderMaterial.new()
	look.shader = _shader
	var alone := MeshInstance3D.new()
	alone.mesh = _pieces["chair"]
	var many := MultiMeshInstance3D.new()
	many.multimesh = _many("chair", PackedFloat32Array([1e-4, 0, 0, 0, 0, 1e-4, 0, 0, 0, 0, 1e-4, 0, 1, 1, 1, 1]))
	alone.scale = Vector3.ONE * 1e-4
	for thing: GeometryInstance3D in [alone, many]:
		thing.material_override = look
		thing.custom_aabb = AABB(Vector3.ONE * -3e7, Vector3.ONE * 6e7)  # always in view, and 3 km wide after the scale
		add_child(thing)
	await get_tree().create_timer(1.0).timeout
	alone.queue_free()
	many.queue_free()


static func _ring(points: Array) -> PackedVector2Array:
	var ring := PackedVector2Array()
	for p: Array in points:
		ring.append(Vector2(p[0], -p[1]))
	return ring


## Metres to the nearest door, 0 inside.
func _away(house: Dictionary, spot: Vector3) -> float:
	var at: Vector3 = house.back * spot
	if _inside(house, at):
		return 0.0
	var best := INF
	for door: Dictionary in house.entry.doors:
		best = minf(best, at.distance_to(Vector3(door.place[0], float(door.z) + 1.6, -door.place[1])))
	return best


func follow(spot: Vector3, at_once := false) -> void:
	if houses.is_empty():
		return
	if at_once or spot.distance_squared_to(_checked) > 16.0:
		_checked = spot
		_near = houses.filter(func(house: Dictionary) -> bool: return house.node != null or house.file != null or (house.middle as Vector3).distance_to(spot) < house.reach + DROP + house.entry.high)
	_until = Time.get_ticks_usec() + (WORK if not at_once else 1 << 40)
	for round in (8 if at_once else 1):
		for house in _near:
			_plan(house, spot)
		if at_once:
			for job in _jobs:
				WorkerThreadPool.wait_for_task_completion(job)
			_jobs.clear()
		_collect(1000 if at_once else 1)
	_enter(spot)
	_spot = spot
	_run_lift()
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
	var stands := -1
	if _inside(house, at):
		var k := _level(about, at.y - 0.9)
		stands = k
		if not house.storeys.has(k):
			_insist(house, int(about[k].plan))
		wanted = {k: 2}
		for j: int in about[k].get("sees", []):  # through openings into a hall, or from its gallery
			wanted[j] = 2
		for j: int in [k - 1, k + 1]:
			if j >= 0 and j < about.size() and not wanted.has(j):
				wanted[j] = 1
		var ahead := int(about[mini(k + 2, about.size() - 1)].plan)  # read already what comes after the next stair
		if loading == 0 and wanted.keys().all(func(j: int) -> bool: return house.storeys.has(j)) and not house.plans.has(ahead):
			_start(house, ahead, _read.bind(house.file, ahead))
	else:
		for door: Dictionary in house.entry.doors:
			if absf(float(door.z) - at.y) < 12.0:
				wanted[_level(about, float(door.z) + 0.5)] = 2
	if not ride.is_empty() and is_same(ride.house, house):
		wanted[ride.goal] = 2
	for k: int in house.storeys.keys():
		if not wanted.has(k):
			house.storeys[k].node.queue_free()
			house.storeys.erase(k)
	for k: int in wanted:
		var plan := int(about[k].plan)
		if not house.plans.has(plan):
			if not house.waiting.has(plan):
				_start(house, plan, _read.bind(house.file, plan))
			continue
		if not house.storeys.has(k):
			if Time.get_ticks_usec() > _until and k != stands:
				return
			_put(house, k)
		house.storeys[k].furniture.visible = wanted[k] == 2
		_finish(house, k, k == stands)


## Add walls that stop the player, then furniture, as long as there is time. The player needs the floor under his feet in any case.
func _finish(house: Dictionary, k: int, stands: bool) -> void:
	var there: Dictionary = house.storeys[k]
	var plan: Dictionary = house.plans[int(house.file.about.levels[k].plan)]
	while there.solid < plan.heaps.size() and (stands or Time.get_ticks_usec() < _until):
		var body := StaticBody3D.new()
		var solid := CollisionShape3D.new()
		solid.shape = plan.heaps[there.solid]
		body.add_child(solid)
		there.node.add_child(body)
		there.solid += 1
	while not there.missing.is_empty() and Time.get_ticks_usec() < _until:
		_hang(there, there.missing.pop_back(), plan)


## All copies of one piece of furniture on a storey.
func _hang(there: Dictionary, kind: String, plan: Dictionary) -> void:
	var copies := MultiMeshInstance3D.new()
	copies.multimesh = plan.pieces[kind]
	copies.material_override = there.varnish
	copies.layers = Daylight.ROOMS
	if _quiet[kind]:
		copies.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	(there.node if kind.ends_with("_lamp") else there.furniture).add_child(copies)


## The storey on which the player stands cannot wait for its turn: without it there is no floor.
func _insist(house: Dictionary, plan: int) -> void:
	if house.plans.has(plan):
		return
	if not house.waiting.has(plan):
		_start(house, plan, _read.bind(house.file, plan))
	if _jobs.has(house.waiting[plan]):  # otherwise it is done and only needs to be collected
		WorkerThreadPool.wait_for_task_completion(house.waiting[plan])
		_jobs.erase(house.waiting[plan])
	_collect(1000)


static func _level(about: Array, height: float) -> int:
	var best := 0
	for k in about.size():
		if float(about[k].z) <= height:
			best = k
	return best


func _inside(house: Dictionary, at: Vector3) -> bool:
	if at.y < -0.6 or at.y > _top(house, at) + 0.5 or not (house.box as Rect2).grow(0.6).has_point(Vector2(at.x, at.z)):
		return false
	return not on_roof(house, at)


## Up to where the house has rooms at this place: a hall may rise above the storeys around it.
static func _top(house: Dictionary, at: Vector3) -> float:
	for hall: Array in house.halls:
		if Geometry2D.is_point_in_polygon(Vector2(at.x, at.z), hall[1]):
			return hall[0]
	return house.entry.high


## Whether somebody stands on the roof beside the head of the stair. at is in metres of the house.
static func on_roof(house: Dictionary, at: Vector3) -> bool:
	return not (house.head as PackedVector2Array).is_empty() and at.y > float(house.entry.roof) + 0.3 and not Geometry2D.is_point_in_polygon(Vector2(at.x, at.z), house.head)


func _enter(spot: Vector3) -> void:
	var found := {}
	for house in _near:
		if house.node == null:
			continue
		var at: Vector3 = house.back * spot
		if _inside(house, at) and at.y < _top(house, at) and Geometry2D.is_point_in_polygon(Vector2(at.x, at.z), house.outline):
			found = house
			storey = _level(house.file.about.levels, at.y - 0.9)
	if found.is_empty() != here.is_empty() or not found.is_empty() and found.path != here.path:
		var size := Vector4.ZERO
		var place := Vector4.ZERO
		if not found.is_empty():
			var box: Rect2 = found.box
			var middle: Vector3 = found.middle
			place = Vector4(middle.x, middle.z, cos(found.entry.turn), sin(found.entry.turn))
			size = Vector4(box.size.x / 2.0 + 2.5, box.size.y / 2.0 + 2.5, middle.y - 1.0, middle.y + maxf(found.entry.high, found.halls.reduce(func(top: float, hall: Array) -> float: return maxf(top, hall[0]), 0.0)) + 1.0)
		RenderingServer.global_shader_parameter_set("room_place", place)
		RenderingServer.global_shader_parameter_set("room_size", size)
	here = found


## Name of the house and the storey for the text on the screen.
func where() -> String:
	if here.is_empty():
		for house in _near:
			var at: Vector3 = house.back * _spot
			if not (house.head as PackedVector2Array).is_empty() and at.y < float(house.entry.high) + 1.0 and on_roof(house, at) and Geometry2D.is_point_in_polygon(Vector2(at.x, at.z), house.outline):
				return "%s　頂樓" % house.entry.name
		return ""
	return "%s　%s" % [here.entry.name, "頂樓" if here.file.about.levels[storey].has("roof") else "%dF" % int(here.file.about.levels[storey].floor)]


# ---------------------------------------------------------------- lifts

## The lift in whose cabin the player stands, or nothing.
func cabin() -> Dictionary:
	if here.is_empty():
		return {}
	var at: Vector3 = here.back * _spot
	for lift: Dictionary in here.file.about.get("lifts", []):
		var way := Vector2(at.x - lift.at[0], -at.z - lift.at[1]).rotated(-float(lift.face))
		if way.x < -0.12 and way.x > -2.0 and absf(way.y) < 0.95 and lift.stops.has(float(storey)):
			return lift
	return {}


func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo or not ride.is_empty():
		return
	var lift := cabin()
	if lift.is_empty():
		return
	var code: Key = event.physical_keycode
	var goal := -1
	if code == KEY_PAGEUP or code == KEY_PAGEDOWN:
		var next: int = lift.stops.find(float(storey)) + (1 if code == KEY_PAGEUP else -1)
		goal = int(lift.stops[clampi(next, 0, lift.stops.size() - 1)])
	else:
		var digit := code - KEY_0 if code >= KEY_0 and code <= KEY_9 else code - KEY_KP_0 if code >= KEY_KP_0 and code <= KEY_KP_9 else -1
		for k: float in lift.stops:
			if int(here.file.about.levels[int(k)].floor) == (10 if digit == 0 else digit):
				goal = int(k)
	if goal >= 0 and goal != storey:
		call_lift(goal)


## Start the way to a storey, counted from the lowest.
func call_lift(goal: int) -> void:
	ride = {"house": here, "lift": cabin(), "from": storey, "goal": goal, "time": 0.0}


## Doors shut, some seconds pass, and the doors open on another storey. The cabins of all storeys look alike, so the player is moved when nothing of it can be seen.
func _run_lift() -> void:
	var lift := cabin()
	_barrier.disabled = ride.is_empty()
	if ride.is_empty():
		_hint.text = "" if lift.is_empty() else "電梯　%dF　　數字鍵：到那一樓（0 是 10 樓）　　PageUp 往上　PageDown 往下" % int(here.file.about.levels[storey].floor)
		return
	if lift.is_empty() or here.is_empty():
		ride = {}
		return
	ride.time += get_physics_process_delta_time()
	var levels: Array = here.file.about.levels
	var long := 0.7 + 0.6 * absi(ride.goal - ride.from)
	var passed := clampf((ride.time - 0.6) / (long - 0.6), 0.0, 1.0)
	_hint.text = "電梯　%dF　%s　%dF" % [int(levels[roundi(lerpf(ride.from, ride.goal, passed))].floor), "▲" if ride.goal > ride.from else "▼", int(levels[ride.goal].floor)]
	_barrier.global_transform = here.place * Transform3D(Basis(Vector3.UP, lift.face), Vector3(lift.at[0], float(levels[storey].z) + 1.1, -lift.at[1]))
	if ride.time > long and here.storeys.has(ride.goal):
		var rider := get_viewport().get_camera_3d().get_parent() as Player
		if rider != null:
			rider.position.y += float(levels[ride.goal].z) - float(levels[ride.from].z) + 0.02
		ride = {}


# ---------------------------------------------------------------- reading beside the game

func _start(house: Dictionary, key: Variant, work: Callable) -> void:
	loading += 1
	house.waiting[key] = WorkerThreadPool.add_task(func() -> void:
		var result: Variant = work.call()
		_mutex.lock()
		_results.append([house, key, result])
		_mutex.unlock())
	_jobs.append(house.waiting[key])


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
	return _faces(file.raw(name + ".vertex").to_vector3_array(), file.raw(name + ".colour"), file.raw(name + ".normal"), file.raw(name + ".index").to_int32_array())


static func _faces(places: PackedVector3Array, colours: PackedByteArray, normals: PackedByteArray, index: PackedInt32Array) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = places
	arrays[Mesh.ARRAY_CUSTOM0] = colours
	arrays[Mesh.ARRAY_CUSTOM1] = normals
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT | Mesh.ARRAY_CUSTOM_RGBA8_SNORM << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
	return mesh


## Places from their steps, one coordinate after the other. See worldgen/indoors/store.py.
static func _places(steps: PackedInt32Array) -> PackedVector3Array:
	var count := steps.size() / 3
	var result := PackedVector3Array()
	result.resize(count)
	var x := 0
	var y := 0
	var z := 0
	for i in count:
		x += steps[i]
		y += steps[count + i]
		z += steps[2 * count + i]
		result[i] = Vector3(x, y, z) / 512.0
	return result


## The corners of triangles from how far back each point lies. 0 is a new point.
static func _corners(back: PackedInt32Array) -> PackedInt32Array:
	var next := 0
	for i in back.size():
		var step := back[i]
		back[i] = next - step
		if step == 0:
			next += 1
	return back


static func _furniture(counts: Dictionary, steps: PackedInt32Array) -> Dictionary:
	var result := {}
	var count := steps.size() / 8
	var now := PackedInt32Array([0, 0, 0, 0, 0, 0, 0, 0])
	var i := 0
	for kind: String in counts:
		var rows := PackedFloat32Array()
		rows.resize(int(counts[kind]) * 16)
		for at in range(0, rows.size(), 16):
			for k in 8:
				now[k] += steps[k * count + i]
			i += 1
			var c := cos(now[3] / 10000.0) / 1000.0
			var s := sin(now[3] / 10000.0) / 1000.0
			rows[at] = c * now[4]
			rows[at + 2] = s * now[5]
			rows[at + 3] = now[0] / 512.0
			rows[at + 5] = now[6] / 1000.0
			rows[at + 7] = now[1] / 512.0
			rows[at + 8] = -s * now[4]
			rows[at + 10] = c * now[5]
			rows[at + 11] = now[2] / 512.0
			for k in 3:
				var tone := (now[7] >> (16 - 8 * k) & 255) / 255.0
				rows[at + 12 + k] = tone * tone
			rows[at + 15] = 1.0
		if _pieces.has(kind):  # pieces.land may be older than the house
			result[kind] = _many(kind, rows)
	return result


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
	var solid: PackedVector3Array
	var pieces := {}
	var mesh: ArrayMesh
	if file.has(name + ".solid"):  # a file from before the arrays were kept as steps
		solid = file.raw(name + ".solid").to_vector3_array()
		for kind: String in file.about.plans[plan].pieces:
			if _pieces.has(kind):
				pieces[kind] = _many(kind, file.raw("%s.f.%s" % [name, kind]).to_float32_array())
		mesh = _sheet(file, name)
	else:
		var stops := _places(file.raw(name + ".stops").to_int32_array())
		var faces := _corners(file.raw(name + ".faces").to_int32_array())
		solid.resize(faces.size())
		for i in faces.size():
			solid[i] = stops[faces[i]]
		pieces = _furniture(file.about.plans[plan].pieces, file.raw(name + ".pieces").to_int32_array())
		mesh = _faces(_places(file.raw(name + ".vertex").to_int32_array()), file.raw(name + ".colour"), file.raw(name + ".normal"), _corners(file.raw(name + ".index").to_int32_array()))
	var heaps: Array[ConcavePolygonShape3D] = []
	for i in range(0, solid.size(), HEAP):
		heaps.append(ConcavePolygonShape3D.new())
		heaps[-1].set_faces(solid.slice(i, i + HEAP))
	var picture := Image.new()
	picture.load_webp_from_buffer(file.raw(name + ".light"))
	return {"mesh": mesh, "glass": _panes(file.raw(name + ".glass").to_float32_array()) if file.has(name + ".glass") else null, "heaps": heaps, "pieces": pieces, "light": ImageTexture.create_from_image(picture), "light_place": file.about.plans[plan].light, "leaves": file.raw(name + ".leaves").to_float32_array() if file.has(name + ".leaves") else PackedFloat32Array(), "signs": file.about.plans[plan].signs}


## The panes of the windows of a storey, as its rooms see them: two corners for each.
static func _panes(corners: PackedFloat32Array) -> ArrayMesh:
	if corners.is_empty():
		return null
	var places := PackedVector3Array()
	var normals := PackedVector3Array()
	for i in range(0, corners.size(), 6):
		var low := Vector3(corners[i], corners[i + 1], corners[i + 2])
		var high := Vector3(corners[i + 3], corners[i + 4], corners[i + 5])
		var beside := Vector3(high.x, low.y, high.z)
		var above := Vector3(low.x, high.y, low.z)
		var way := (beside - low).cross(high - low).normalized()
		for place: Vector3 in [high, beside, low, above, high, low]:
			places.append(place)
			normals.append(way)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = places
	arrays[Mesh.ARRAY_NORMAL] = normals
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


# ---------------------------------------------------------------- putting a storey in its place

func _put(house: Dictionary, k: int) -> void:
	if house.node == null:
		house.node = Node3D.new()
		house.node.transform = house.place
		add_child(house.node)
		_hang_gates(house)
	var about: Dictionary = house.file.about.levels[k]
	var plan: Dictionary = house.plans[int(about.plan)]
	var paint := _look(house, about, plan, false)
	var varnish := _look(house, about, plan, true)
	var node := Node3D.new()
	node.position.y = about.z
	var rooms := MeshInstance3D.new()
	rooms.mesh = plan.mesh
	rooms.material_override = paint
	rooms.layers = Daylight.ROOMS
	node.add_child(rooms)
	if plan.glass != null:
		var panes := MeshInstance3D.new()
		panes.mesh = plan.glass
		panes.material_override = _look(house, about, plan, false)
		panes.material_override.shader = _pane
		panes.layers = Daylight.ROOMS
		panes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(panes)
	var furniture := Node3D.new()
	node.add_child(furniture)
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
		copies.material_override = varnish
		copies.layers = Daylight.ROOMS
		node.add_child(copies)
		leaves[kind] = copies.multimesh
	house.node.add_child(node)
	var there := {"node": node, "furniture": furniture, "varnish": varnish, "missing": [], "solid": 0, "doors": doors, "leaves": leaves, "signs": plan.signs, "words": about.signs}
	house.storeys[k] = there
	for kind: String in plan.pieces:
		if kind.ends_with("_lamp"):
			_hang(there, kind, plan)
		else:
			there.missing.append(kind)


## The materials of one storey, which know how light falls there.
func _look(house: Dictionary, about: Dictionary, plan: Dictionary, furniture: bool) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = _shader
	var at: Vector3 = house.place.origin
	var place: Array = plan.light_place
	look.set_shader_parameter("furniture", furniture)
	look.set_shader_parameter("accent", ACCENTS[hash(house.entry.key) % ACCENTS.size()].srgb_to_linear())
	look.set_shader_parameter("prints", _prints)
	look.set_shader_parameter("chart", plan.light)
	look.set_shader_parameter("chart_place", Vector4(place[0], place[1], 1.0 / float(place[2]), 1.0 / float(place[3])))
	look.set_shader_parameter("home", Vector4(at.x, at.z, cos(house.entry.turn), sin(house.entry.turn)))
	look.set_shader_parameter("base", at.y + float(about.z))
	look.set_shader_parameter("ceiling", float(about.high) - 0.4)
	return look


static func _leaf_transform(door: Dictionary) -> Transform3D:
	if door.kind == "leaf_lift":  # slides into the wall
		return Transform3D(Basis(Vector3.UP, door.angle).scaled_local(Vector3(door.wide, 2.13, 1.0)), door.hinge - Vector3(cos(door.angle), 0, -sin(door.angle)) * door.open * door.wide * 0.97)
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
	many.mesh = Models.gate()
	var glass: Array = house.entry.doors.filter(func(door: Dictionary) -> bool: return not door.has("roof"))  # the one on the roof is of steel and belongs to its storey
	many.instance_count = glass.size() * 2
	for i: int in glass.size():
		var door: Dictionary = glass[i]
		var out := Vector3(cos(door.face), 0, -sin(door.face))
		house.gates.append({"door": door, "out": out, "at": Vector3(door.place[0], door.z, -door.place[1]) - out * 0.12, "open": 0.0, "many": many, "index": i * 2})
		many.set_instance_color(i * 2, Color(0.22, 0.225, 0.23, 0.0))
		many.set_instance_color(i * 2 + 1, Color(0.22, 0.225, 0.23, 1.0))
		_slide(house.gates[-1])
	var copies := MultiMeshInstance3D.new()
	copies.multimesh = many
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
			var goal := 1.0 if Vector2(middle.x - at.x, middle.z - at.z).length() < 1.9 and (door.kind != "leaf_lift" or ride.is_empty()) else 0.0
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
