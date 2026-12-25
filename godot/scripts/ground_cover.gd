class_name GroundCover
extends Node3D
## Grass, ferns, herbs and stones around the player. The graphics card places them from the maps of the terrain,
## so they need no storage and exist everywhere.

const BLADE_SIDE := 4.0
const GRASS_SIDE := 16.0
const PLANT_SIDE := 32.0
const TUFTS := 1400
const CARDS := 4000
const PLANTS := 1600
const STONES := 600
const FAR_STONES := 200  # the first of them reach further than thirty metres
const PLATE_SIDE := 8.0
const PLATES := 2400
const FROND_PLANTS := 320
const CRAG_SIDE := 48.0
const CRAGS := 420
const BLADES := 5
## Per ground material: height of the grass, share of the places taken, nothing, stones.
const GROWS := {
	"grass": [0.26, 0.95, 0.0, 0.01], "moss": [0.20, 0.70, 0.0, 0.10], "forest": [0.22, 0.16, 0.0, 0.02], "soil": [0.18, 0.18, 0.0, 0.10],
	"scree": [0.14, 0.04, 0.0, 0.85], "gravel": [0.14, 0.04, 0.0, 0.25], "rock": [0.0, 0.0, 0.0, 0.10], "path": [0.08, 0.10, 0.0, 0.08],
	"lawn": [0.055, 1.0, 0.0, 0.0], "paddy": [0.85, 1.0, 0.0, 0.0],
}
## Which pictures of turf.py the grass has: one, another, the share of the other and how much taller that is.
const SORTS := {"grass": [0, 2, 0.22, 1.5], "moss": [4, 0, 0.35, 0.9], "forest": [4, 4, 0.0, 1.0], "soil": [4, 4, 0.0, 1.0], "lawn": [0, 0, 0.0, 1.0], "paddy": [6, 6, 0.0, 1.0]}
const WILD_SORT := [4, 0, 0.5, 0.8]
## What else grows in woods and meadows, from the poles to the tropics: number of the picture (two per layer of turf.py, -1 for ferns),
## share of the places, metres high, metres across a colony.
const HERBS := [
	[58.0, {"grass": [[20, 0.06, 0.24, 9.0], [22, 0.24, 0.60, 60.0]], "moss": [[24, 0.40, 0.24, 14.0], [25, 0.30, 0.22, 6.0]], "forest": [[-1, 0.30, 0.60, 9.0], [24, 0.30, 0.25, 9.0]], "lawn": [[21, 0.02, 0.08, 8.0]], "gravel": [[25, 0.03, 0.14, 9.0]]}],
	[38.0, {"grass": [[20, 0.08, 0.34, 11.0], [21, 0.12, 0.24, 8.0]], "moss": [[24, 0.35, 0.28, 14.0], [20, 0.05, 0.26, 9.0]], "forest": [[-1, 0.60, 0.75, 9.0]], "lawn": [[21, 0.03, 0.08, 8.0]], "soil": [[19, 0.10, 0.35, 7.0]]}],
	[0.0, {"grass": [[18, 0.16, 0.70, 8.0], [17, 0.07, 1.70, 16.0]], "moss": [[17, 0.16, 1.60, 14.0], [19, 0.12, 0.55, 8.0]], "forest": [[-1, 0.70, 0.90, 9.0]], "lawn": [[21, 0.02, 0.08, 8.0]], "soil": [[18, 0.12, 0.55, 7.0], [16, 0.05, 1.30, 12.0]], "gravel": [[16, 0.03, 1.10, 14.0]]}],
]

static var _meshes := {}

var reach := 110.0
var _terrain: Terrain3D
var _layers: Array[Dictionary] = []
var _vague := {}  # patches over land that has not been read yet
var _last := Vector2.INF
var _rock := -1
var _loose := [-1, -1]  # numbers of scree and gravel


## Dwarf bamboo covers the mountains of East Asia above the woods. Metres above the sea.
static func bamboo_line(latitude: float, longitude: float) -> float:
	return 2350.0 if longitude > 95.0 and longitude < 125.0 and latitude > 20.0 and latitude < 32.0 else 1e9


## Where the woods end, and with them the ferns: metres above the sea, as tree_line() in worldgen/compose/planting.py has it.
static func woods_end(latitude: float, longitude: float) -> float:
	var warm := 27.0  # mean of the year at the sea
	for step: Array in [[15.0, 0.45, 25.0], [25.0, 0.70, 35.0], [35.0, 0.45, 45.0], [45.0, 0.40, 55.0], [55.0, 0.375, 63.0]]:
		warm -= step[1] * (clampf(absf(latitude), step[0], step[2]) - step[0])
	var taiwan := latitude > 21.5 and latitude < 26.5 and longitude > 119.0 and longitude < 122.4
	var line := (warm - (2.8 if taiwan else 1.3)) / 0.0055
	return line if line > 1000.0 else 1e9


func build(terrain: Terrain3D, materials: Array, latitude: float, longitude: float, rock_look: Dictionary) -> void:
	_terrain = terrain
	var library := PlantLibrary.shared()
	var pictures: TextureLayered = load("res://assets/terrain/turf.png")
	_add("res://shaders/grass.gdshader", BLADE_SIDE, _blades(), 9.0)
	_layers[-1].steps = [6.7]  # smoothstep(9, 2, 6.7) is less than a third
	var turf := _add("res://shaders/turf.gdshader", GRASS_SIDE, _cards(), reach)
	_layers[-1].steps = [14.0, 30.0]
	turf.set_shader_parameter("pictures", pictures)
	turf.set_shader_parameter("cards", float(CARDS))
	if library != null:
		var plants := _add("res://shaders/undergrowth.gdshader", PLANT_SIDE, _crosses(), 80.0)
		plants.set_shader_parameter("leaves", library.leaves)
		plants.set_shader_parameter("pictures", pictures)
		plants.set_shader_parameter("plants", float(PLANTS))
	# Elephant ears and ginger grow in woods without frost.
	var fronds := _add("res://shaders/fronds.gdshader", GRASS_SIDE, _rosettes(), 26.0)
	_layers[-1].steps = [7.0]
	fronds.set_shader_parameter("pictures", pictures)
	fronds.set_shader_parameter("plants", float(FROND_PLANTS))
	fronds.set_shader_parameter("warm_below", 1500.0 if absf(latitude) < 27.0 else 300.0 if absf(latitude) < 33.0 else -1e9)
	var keys := materials.map(func(entry: Dictionary) -> String: return entry.key)
	_rock = keys.find("rock")
	_add("res://shaders/stones.gdshader", GRASS_SIDE, _pebbles(), 60.0)
	_layers[-1].steps = [12.0, 32.0]
	_layers[-1].rocky = true
	var plates := _add("res://shaders/stones.gdshader", PLATE_SIDE, _plates(), 24.0)
	plates.set_shader_parameter("plates", float(PLATES))
	_layers[-1].steps = [6.0]
	_layers[-1].strewn = {}
	_layers[-1].rocky = true
	_loose = [keys.find("scree"), keys.find("gravel")]
	if _rock >= 0:
		_add("res://shaders/crags.gdshader", CRAG_SIDE, _blocks(), 320.0)
		_layers[-1].steps = [40.0]
		_layers[-1].steep = {}
		_layers[-1].rocky = true
	var grows := []
	var paint := []
	var growth := []
	var sorts := []
	var herbs := []
	var green: Array = materials.filter(func(entry: Dictionary) -> bool: return entry.key == "grass").map(func(entry: Dictionary) -> Array: return entry.factor)
	var flora: Dictionary = HERBS.filter(func(zone: Array) -> bool: return absf(latitude) >= zone[0])[0][1]
	for i in 16:
		var entry: Dictionary = materials[i] if i < materials.size() else {"key": "", "factor": [0, 0, 0]}
		var kind: Array = GROWS.get(entry.key, [0.0, 0.0, 0.0, 0.0])
		grows.append(Vector4(kind[0], kind[1], kind[2], kind[3]))
		# The neutral textures have this average brightness.
		paint.append(Vector4(entry.factor[0], entry.factor[1], entry.factor[2], 0) * 0.30)
		# Tufts between stones and on the floor of a wood are green too.
		var leaf: Array = entry.factor if entry.key in ["grass", "moss", "lawn", "paddy"] or green.is_empty() else green[0]
		growth.append(Vector4(leaf[0], leaf[1], leaf[2], 0) * 0.30)
		var sort: Array = SORTS.get(entry.key, WILD_SORT)
		sorts.append(Vector4(sort[0], sort[1], sort[2], sort[3]))
		var around: Array = flora.get(entry.key, [])
		for k in 2:
			herbs.append(Vector4(around[k][0], around[k][1], around[k][2], around[k][3]) if k < around.size() else Vector4.ZERO)
	for layer in _layers:
		if layer.has("rocky"):
			layer.material.set_shader_parameter("rock", maxi(_rock, 0))
			layer.material.set_shader_parameter("moss", maxi(keys.find("moss"), 0))
			for part: String in rock_look:
				layer.material.set_shader_parameter(part, rock_look[part])
		layer.material.set_shader_parameter("grows", grows)
		layer.material.set_shader_parameter("paint", paint)
		layer.material.set_shader_parameter("growth", growth)
		layer.material.set_shader_parameter("sorts", sorts)
		layer.material.set_shader_parameter("herbs", herbs)
		layer.material.set_shader_parameter("side", layer.side)
		layer.material.set_shader_parameter("bamboo_from", bamboo_line(latitude, longitude))
		layer.material.set_shader_parameter("ferns_until", woods_end(latitude, longitude))
	refresh()


func _add(shader: String, side: float, mesh: Variant, distance: float) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = load(shader)
	material.set_shader_parameter("reach", distance)
	_layers.append({"material": material, "side": side, "mesh": mesh, "reach": distance, "nodes": {}})
	return material


## Tell the shaders about the maps of the terrain. Needed again whenever land is added or taken away.
func refresh() -> void:
	if _terrain == null:
		return
	for layer in _layers:
		if layer.has("steep"):
			layer.steep.clear()
		if layer.has("strewn"):
			layer.strewn.clear()
		var rid: RID = layer.material.get_rid()
		if layer.has("rocky"):
			RenderingServer.material_set_param(rid, "skins", _terrain.assets.get_albedo_array_rid())
			RenderingServer.material_set_param(rid, "reliefs", _terrain.assets.get_normal_array_rid())
		RenderingServer.material_set_param(rid, "_vertex_spacing", _terrain.vertex_spacing)
		RenderingServer.material_set_param(rid, "_region_size", float(_terrain.region_size))
		RenderingServer.material_set_param(rid, "_region_map", _terrain.data.get_region_map())
		RenderingServer.material_set_param(rid, "_height_maps", _terrain.data.get_height_maps_rid())
		RenderingServer.material_set_param(rid, "_control_maps", _terrain.data.get_control_maps_rid())
		RenderingServer.material_set_param(rid, "_color_maps", _terrain.data.get_color_maps_rid())


## Lay the patches around this spot.
func follow(spot: Vector3, ground: float) -> void:
	var flat := Vector2(spot.x, spot.z)
	if flat.distance_squared_to(_last) < 16.0:
		return
	_last = flat
	visible = spot.y - ground < 160.0
	if not visible:
		return
	for layer in _layers:
		var side: float = layer.side
		var distance: float = layer.reach
		var nodes: Dictionary = layer.nodes
		var wanted := {}
		var middle := (flat / side).floor()
		var steps := ceili(distance / side)
		for row in range(-steps, steps + 1):
			for column in range(-steps, steps + 1):
				var cell := Vector2i(middle) + Vector2i(column, row)
				var box := Rect2(Vector2(cell) * side, Vector2.ONE * side)
				if flat.clamp(box.position, box.end).distance_to(flat) < distance and (not layer.has("steep") or _is_steep(layer.steep, cell, side)) and (not layer.has("strewn") or _is_strewn(layer.strewn, cell, side)):
					wanted[cell] = true
		var spare: Array[MeshInstance3D] = []
		for cell: Vector2i in nodes.keys():
			if not wanted.has(cell):
				spare.append(nodes[cell])
				nodes.erase(cell)
		for cell: Vector2i in wanted:
			var node: MeshInstance3D = nodes.get(cell)
			var fresh := node == null
			if fresh:
				node = spare.pop_back() if not spare.is_empty() else null
				if node == null:
					node = MeshInstance3D.new()
					node.material_override = layer.material
					node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if layer.has("steep") else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
					add_child(node)
				nodes[cell] = node
				node.position = Vector3(cell.x * side, 0, cell.y * side)
			if fresh or _vague.has(node):  # asking for the height is slow, and a patch keeps its own
				var level := _terrain.data.get_height(Vector3((cell.x + 0.5) * side, 0, (cell.y + 0.5) * side))
				if is_nan(level):
					level = 0.0
					_vague[node] = true
				else:
					_vague.erase(node)
				node.custom_aabb = AABB(Vector3(-1, level - side * 1.5, -1), Vector3(side + 2, side * 3.0, side + 2))
				if layer.has("steep"):
					var span: Vector2 = layer.steep[cell]
					node.custom_aabb = AABB(Vector3(-4, span.x - 6.0, -4), Vector3(side + 8, span.y - span.x + 12.0, side + 8))
			if layer.mesh is Array:
				var gap := ((Vector2(cell) + Vector2.ONE * 0.5) * side).distance_to(flat) - side * 0.71
				var step := 0
				for limit: float in layer.steps:
					step += int(gap > limit)
				node.mesh = layer.mesh[step]
			elif fresh:
				node.mesh = layer.mesh
		for node in spare:
			_vague.erase(node)
			node.queue_free()


## Whether a patch holds a wall of rock. Remembers its lowest and highest ground, or nothing.
func _is_steep(known: Dictionary, cell: Vector2i, side: float) -> bool:
	if not known.has(cell):
		var span := Vector2(INF, -INF)
		var found := false
		var levels := PackedFloat32Array()
		var n := int(side / 6.0) + 1
		for i in n * n:
			var place := Vector3((cell.x + float(i % n) / (n - 1)) * side, 0, (cell.y + float(i / n) / (n - 1)) * side)
			var level := _terrain.data.get_height(place)
			levels.append(level)
			if is_nan(level):
				continue
			span = Vector2(minf(span.x, level), maxf(span.y, level))
			for other: int in ([i - 1] if i % n > 0 else []) + ([i - n] if i >= n else []):
				if absf(level - levels[other]) > 4.4 and (_terrain.data.get_control_base_id(place) == _rock or _terrain.data.get_control_overlay_id(place) == _rock):
					found = true
		known[cell] = span if found else null
	return known[cell] != null


## Whether a patch has scree or gravel. Only there loose pieces cover the ground.
func _is_strewn(known: Dictionary, cell: Vector2i, side: float) -> bool:
	if not known.has(cell):
		known[cell] = false
		for i in 25:
			var place := Vector3((cell.x + (i % 5) / 4.0) * side, 0, (cell.y + (i / 5) / 4.0) * side)
			for id: int in [_terrain.data.get_control_base_id(place), _terrain.data.get_control_overlay_id(place)]:
				if id in _loose:
					known[cell] = true
					return true
	return known[cell]


static func _pack(points: PackedVector3Array, uvs: PackedVector2Array, numbers: PackedVector2Array, normals: PackedVector3Array, order: PackedInt32Array) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	if not uvs.is_empty():
		arrays[Mesh.ARRAY_TEX_UV] = uvs
	if not numbers.is_empty():
		arrays[Mesh.ARRAY_TEX_UV2] = numbers
	if not normals.is_empty():
		arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = order
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## Blades around the feet, each on its own.
static func _blades() -> Array:
	if _meshes.has("blades"):
		return _meshes.blades
	var result := []
	for count: int in [TUFTS, TUFTS / 3]:
		var points := PackedVector3Array()
		var uvs := PackedVector2Array()
		var order := PackedInt32Array()
		for tuft in count:
			for blade in BLADES:
				var first := points.size()
				points.append_array([Vector3(-1, 0, blade), Vector3(1, 0, blade), Vector3(-1, 0.55, blade), Vector3(1, 0.55, blade), Vector3(0, 1, blade)])
				for k in 5:
					uvs.append(Vector2(tuft, 0))
				order.append_array([first, first + 1, first + 2, first + 1, first + 3, first + 2, first + 2, first + 3, first + 4])
		result.append(_pack(points, uvs, PackedVector2Array(), PackedVector3Array(), order))
	_meshes.blades = result
	return result


## Painted tufts on cards that bend: many near the eye, fewer further away.
static func _cards() -> Array:
	if _meshes.has("cards"):
		return _meshes.cards
	var result := []
	for count: int in [CARDS, 2400, 1000]:
		var points := PackedVector3Array()
		var uvs := PackedVector2Array()
		var numbers := PackedVector2Array()
		var order := PackedInt32Array()
		for card in count:
			var first := points.size()
			for row in 3:
				for column in 2:
					points.append(Vector3(column - 0.5, row / 2.0, 0))
					uvs.append(Vector2(column, 1.0 - row / 2.0))
					numbers.append(Vector2(card, column * 2.0 - 1.0))
			for row in 2:
				var k := first + row * 2
				order.append_array([k, k + 1, k + 2, k + 1, k + 3, k + 2])
		result.append(_pack(points, uvs, numbers, PackedVector3Array(), order))
	_meshes.cards = result
	return result


## Two crossed pictures per plant.
static func _crosses() -> ArrayMesh:
	if _meshes.has("crosses"):
		return _meshes.crosses
	var points := PackedVector3Array()
	var uvs := PackedVector2Array()
	var numbers := PackedVector2Array()
	var order := PackedInt32Array()
	for plant in PLANTS:
		for turn: float in [0.0, 1.25, 2.3]:
			var side := Vector3(cos(turn), 0, sin(turn)) * 0.5
			var lean := Vector3(-side.z, 0, side.x) * 0.25
			var first := points.size()
			points.append_array([-side, side, side + lean + Vector3.UP, -side + lean + Vector3.UP])
			uvs.append_array([Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)])
			for k in 4:
				numbers.append(Vector2(plant, 0))
			order.append_array([first, first + 1, first + 2, first, first + 2, first + 3])
	_meshes.crosses = _pack(points, uvs, numbers, PackedVector3Array(), order)
	return _meshes.crosses


## Nine leaves per plant, folded along the middle; flat and with fewer joints further away.
static func _rosettes() -> Array:
	if _meshes.has("rosettes"):
		return _meshes.rosettes
	var result := []
	for shape: Vector2i in [Vector2i(3, 6), Vector2i(2, 4)]:
		var points := PackedVector3Array()
		var uvs := PackedVector2Array()
		var numbers := PackedVector2Array()
		var order := PackedInt32Array()
		for plant in FROND_PLANTS:
			for leaf in 9:
				var first := points.size()
				for row in shape.y:
					for column in shape.x:
						points.append(Vector3(float(column) / (shape.x - 1) - 0.5, float(row) / (shape.y - 1), leaf))
						uvs.append(Vector2.ZERO)
						numbers.append(Vector2(plant, 0))
				for row in shape.y - 1:
					for column in shape.x - 1:
						var k := first + row * shape.x + column
						order.append_array([k, k + 1, k + shape.x, k + 1, k + shape.x + 1, k + shape.x])
		result.append(_pack(points, uvs, numbers, PackedVector3Array(), order))
	_meshes.rosettes = result
	return result


static func _pebbles() -> Array:
	if not _meshes.has("pebbles"):
		_meshes.pebbles = [_stones(STONES, 14, 8, 9), _stones(STONES, 8, 4, 9), _stones(FAR_STONES, 5, 3, 9)]
	return _meshes.pebbles


## Flat broken pieces with sharp edges, the wide ones first; further away only those.
static func _plates() -> Array:
	if _meshes.has("plates"):
		return _meshes.plates
	var dice := RandomNumberGenerator.new()
	dice.seed = 8
	var shapes := []  # corners and normals of eight pieces
	for i in 8:
		var around := 5 + i % 3
		var top := PackedVector3Array()
		var foot := PackedVector3Array()
		for k in around:
			var turn := (k + dice.randf_range(-0.32, 0.32)) * TAU / around
			var out := dice.randf_range(0.34, 0.56)
			var rise := dice.randf_range(0.36, 0.5)
			top.append(Vector3(cos(turn) * out, rise, sin(turn) * out))
			foot.append(Vector3(cos(turn) * out * 1.12, -0.5, sin(turn) * out * 1.12))
		var points := PackedVector3Array()
		var normals := PackedVector3Array()
		for k in range(1, around - 1):
			points.append_array([top[0], top[k], top[k + 1]])
			for n in 3:
				normals.append(Vector3.UP)
		for k in around:
			var next := (k + 1) % around
			points.append_array([top[k], foot[k], top[next], top[next], foot[k], foot[next]])
			var way := (foot[k] - top[k]).cross(top[next] - top[k]).normalized()
			for n in 6:
				normals.append(way if way.dot(top[k] * Vector3(1, 0, 1)) > 0.0 else -way)
		shapes.append([points, normals])
	var result := []
	for count: int in [PLATES, PLATES / 4]:
		var points := PackedVector3Array()
		var normals := PackedVector3Array()
		var numbers := PackedVector2Array()
		for plate in count:
			points.append_array(shapes[plate % 8][0])
			normals.append_array(shapes[plate % 8][1])
			for k in shapes[plate % 8][0].size():
				numbers.append(Vector2(plate, 6))
		result.append(_pack(points, PackedVector2Array(), numbers, normals, PackedInt32Array(range(points.size()))))
	_meshes.plates = result
	return result


## Ledges of rock, near and further away.
static func _blocks() -> Array:
	if not _meshes.has("blocks"):
		_meshes.blocks = [_stones(CRAGS, 18, 11, 6, true), _stones(CRAGS, 9, 5, 6, true)]
	return _meshes.blocks


## Six shapes, over and over. faces: how many cuts. ledge: broad blocks with a front, a flat top and an undercut foot, open at the back.
## Of loose stones shapes 0 to 5 are worn round, 6 to 11 are slabs as frost breaks them.
static func _stones(count: int, around: int, rings: int, faces: int, ledge := false) -> ArrayMesh:
	var ball := SphereMesh.new()
	ball.radius = 0.5
	ball.height = 1.0
	ball.radial_segments = around
	ball.rings = rings
	var round_points: PackedVector3Array = ball.get_mesh_arrays()[Mesh.ARRAY_VERTEX]
	var round_order: PackedInt32Array = ball.get_mesh_arrays()[Mesh.ARRAY_INDEX]
	var dice := RandomNumberGenerator.new()
	dice.seed = 5
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var numbers := PackedVector2Array()
	var shapes: Array[PackedVector3Array] = []  # corners of six stones, three for each face
	var skins: Array[PackedVector3Array] = []  # and which way they look
	for i in (6 if ledge else 12):
		# Cut flat faces into the ball, which makes it look broken instead of worn.
		var cuts: Array[Plane] = []
		var slab := i > 5
		if slab:
			for way: Vector3 in [Vector3(0, 1, 0), Vector3(0, -1, 0), Vector3(1, 0, 0), Vector3(-0.5, 0, 0.87), Vector3(-0.5, 0, -0.87), Vector3(0.3, 0, 0.95)]:
				cuts.append(Plane((way + Vector3(dice.randfn(), dice.randfn(), dice.randfn()) * 0.16).normalized(), dice.randf_range(0.16, 0.32)))
		if ledge:
			for way: Vector3 in [Vector3(0, 0, 1), Vector3(0, 1, 0), Vector3(0, -1, 0.5), Vector3(1, 0, 0.2), Vector3(-1, 0, 0.2)]:
				cuts.append(Plane((way + Vector3(dice.randfn(), dice.randfn(), dice.randfn()) * 0.12).normalized(), dice.randf_range(0.24, 0.34)))
		for k in (3 if slab else faces):
			cuts.append(Plane(Vector3(dice.randfn(), dice.randfn(), dice.randfn()).normalized(), dice.randf_range(0.27, 0.42)))
		var cut_ball := round_points.duplicate()
		for k in cut_ball.size():
			for cut in cuts:
				var over := cut.distance_to(cut_ball[k])
				if over > 0.0:
					cut_ball[k] -= cut.normal * over * (1.0 if ledge or slab else 0.85)  # water and frost have rounded the faces of loose stones
		var shape := PackedVector3Array()
		var corners := {}  # which way all faces at a corner look together
		for k in range(0, round_order.size(), 3):
			var a := cut_ball[round_order[k]]
			var b := cut_ball[round_order[k + 1]]
			var c := cut_ball[round_order[k + 2]]
			var normal := (c - a).cross(b - a)
			if normal.length_squared() < 1e-9 or ledge and maxf(a.z, maxf(b.z, c.z)) < -0.15:
				continue
			for corner: Vector3 in [a, b, c]:
				shape.append(corner)
				var key := corner.snappedf(0.001)
				corners[key] = corners.get(key, Vector3.ZERO) + normal
		var skin := PackedVector3Array()
		for k in shape.size():
			var first := k - k % 3
			var normal := (shape[first + 2] - shape[first]).cross(shape[first + 1] - shape[first]).normalized()
			var corner: Vector3 = corners[shape[k].snappedf(0.001)]
			skin.append(normal.lerp(corner.normalized(), 0.35 if ledge else 0.12 if slab else 0.75).normalized())  # worn edges, not sharp ones
		shapes.append(shape)
		skins.append(skin)
	for stone in count:
		var shape := stone % 6 + (6 if not ledge and (stone >= FAR_STONES or stone % 12 > 5) else 0)
		points.append_array(shapes[shape])
		normals.append_array(skins[shape])
		var number := PackedVector2Array()
		number.resize(shapes[shape].size())
		number.fill(Vector2(stone, shape))
		numbers.append_array(number)
	var order := PackedInt32Array(range(points.size()))
	return _pack(points, PackedVector2Array(), numbers, normals, order)
