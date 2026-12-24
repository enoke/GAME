class_name GroundCover
extends Node3D
## Grass, ferns and stones around the player. The graphics card places them from the maps of the terrain,
## so they need no storage and exist everywhere.

const GRASS_SIDE := 16.0
const PLANT_SIDE := 32.0
const TUFTS := 8192
const PLANTS := 1100
const STONES := 220
const CRAG_SIDE := 48.0
const CRAGS := 420
const BLADES := 4
## Per ground material: height of the grass, share of the places taken, ferns (above 0) or silvergrass (below 0), stones.
const GROWS := {
	"grass": [0.17, 0.95, -0.05, 0.01], "moss": [0.13, 0.80, -0.14, 0.10], "forest": [0.20, 0.22, 0.85, 0.02], "soil": [0.16, 0.18, -0.10, 0.10],
	"scree": [0.10, 0.04, 0.0, 0.85], "gravel": [0.12, 0.05, 0.0, 0.25], "rock": [0.0, 0.0, 0.0, 0.10], "path": [0.07, 0.10, 0.0, 0.08],
}

static var _meshes := {}

var reach := 90.0
var _terrain: Terrain3D
var _layers: Array[Dictionary] = []
var _last := Vector2.INF
var _rock := -1


func build(terrain: Terrain3D, materials: Array, warm: bool) -> void:
	_terrain = terrain
	var library := PlantLibrary.shared()
	_add("res://shaders/grass.gdshader", GRASS_SIDE, _grass(), reach)
	if library != null:
		var plants := _add("res://shaders/undergrowth.gdshader", PLANT_SIDE, _crosses(), 80.0)
		plants.set_shader_parameter("leaves", library.leaves)
		plants.set_shader_parameter("wild", 1.0 if warm else 0.0)
	var stones := _add("res://shaders/stones.gdshader", GRASS_SIDE, _pebbles(), 60.0)
	stones.set_shader_parameter("grain", load("res://assets/terrain/rock_alb_ht.png"))
	for i in materials.size():
		if materials[i].key == "rock":
			_rock = i
	if _rock >= 0:
		var crags := _add("res://shaders/crags.gdshader", CRAG_SIDE, _blocks(), 320.0)
		crags.set_shader_parameter("rock", _rock)
		crags.set_shader_parameter("grain", load("res://assets/terrain/rock_alb_ht.png"))
		crags.set_shader_parameter("relief", load("res://assets/terrain/rock_nrm_rgh.png"))
		_layers[-1].steep = {}
	var grows := []
	var paint := []
	for i in 16:
		var entry: Dictionary = materials[i] if i < materials.size() else {"key": "", "factor": [0, 0, 0]}
		var kind: Array = GROWS.get(entry.key, [0.0, 0.0, 0.0, 0.0])
		grows.append(Vector4(kind[0], kind[1], kind[2], kind[3]))
		# The neutral textures have this average brightness.
		paint.append(Vector4(entry.factor[0], entry.factor[1], entry.factor[2], 0) * 0.30)
	for layer in _layers:
		layer.material.set_shader_parameter("grows", grows)
		layer.material.set_shader_parameter("paint", paint)
		layer.material.set_shader_parameter("side", layer.side)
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
		var rid: RID = layer.material.get_rid()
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
				if flat.clamp(box.position, box.end).distance_to(flat) < distance and (not layer.has("steep") or _is_steep(layer.steep, cell, side)):
					wanted[cell] = true
		var spare: Array[MeshInstance3D] = []
		for cell: Vector2i in nodes.keys():
			if not wanted.has(cell):
				spare.append(nodes[cell])
				nodes.erase(cell)
		for cell: Vector2i in wanted:
			var node: MeshInstance3D = nodes.get(cell)
			if node == null:
				node = spare.pop_back() if not spare.is_empty() else null
				if node == null:
					node = MeshInstance3D.new()
					node.material_override = layer.material
					node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if layer.has("steep") else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
					add_child(node)
				nodes[cell] = node
				node.position = Vector3(cell.x * side, 0, cell.y * side)
			var level := _terrain.data.get_height(Vector3((cell.x + 0.5) * side, 0, (cell.y + 0.5) * side))
			node.custom_aabb = AABB(Vector3(-1, (level if not is_nan(level) else 0.0) - side * 1.5, -1), Vector3(side + 2, side * 3.0, side + 2))
			if layer.has("steep"):
				var span: Vector2 = layer.steep[cell]
				node.custom_aabb = AABB(Vector3(-4, span.x - 6.0, -4), Vector3(side + 8, span.y - span.x + 12.0, side + 8))
			var centre := Vector2(cell) * side + Vector2.ONE * side / 2.0
			var gap := maxf(0.0, centre.distance_to(flat) - side * 0.71)
			node.mesh = layer.mesh if layer.mesh is not Array else layer.mesh[int(gap > 40.0)] if layer.has("steep") else layer.mesh[_level(gap)]
		for node in spare:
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


static func _level(away: float) -> int:
	return 0 if away < 7.5 else 1 if away < 29.0 else 2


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


## Three patches: near with bent blades, then fewer and simpler ones. The shader widens blades with distance.
static func _grass() -> Array:
	if _meshes.has("grass"):
		return _meshes.grass
	var result := []
	for detail: Array in [[TUFTS, 2], [4600, 1], [820, 1]]:
		var tufts: int = detail[0]
		var steps: int = detail[1]
		var each := steps * 2 + 1
		var points := PackedVector3Array()
		var uvs := PackedVector2Array()
		var order := PackedInt32Array()
		points.resize(tufts * BLADES * each)
		uvs.resize(tufts * BLADES * each)
		order.resize(tufts * BLADES * (each - 2) * 3)
		var p := 0
		var o := 0
		for tuft in tufts:
			for blade in BLADES:
				var first := p
				for step in steps:
					var t := step / float(steps) * 1.1
					points[p] = Vector3(-1, t, blade)
					points[p + 1] = Vector3(1, t, blade)
					uvs[p] = Vector2(tuft, 0)
					uvs[p + 1] = Vector2(tuft, 0)
					p += 2
				points[p] = Vector3(0, 1, blade)
				uvs[p] = Vector2(tuft, 0)
				p += 1
				for k in each - 2:
					order[o] = first + k
					order[o + 1] = first + k + 1
					order[o + 2] = first + k + 2
					o += 3
		result.append(_pack(points, uvs, PackedVector2Array(), PackedVector3Array(), order))
	_meshes.grass = result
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
		for turn: float in [0.0, 1.05, 2.1]:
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


static func _pebbles() -> ArrayMesh:
	if not _meshes.has("pebbles"):
		_meshes.pebbles = _stones(STONES, 7, 4, 9)
	return _meshes.pebbles


## Large blocks, near and further away.
static func _blocks() -> Array:
	if not _meshes.has("blocks"):
		_meshes.blocks = [_stones(CRAGS, 16, 9, 12), _stones(CRAGS, 8, 4, 12)]
	return _meshes.blocks


static func _stones(count: int, around: int, rings: int, faces: int) -> ArrayMesh:
	var ball := SphereMesh.new()
	ball.radius = 0.5
	ball.height = 1.0
	ball.radial_segments = around
	ball.rings = rings
	var round_points: PackedVector3Array = ball.get_mesh_arrays()[Mesh.ARRAY_VERTEX]
	var round_order: PackedInt32Array = ball.get_mesh_arrays()[Mesh.ARRAY_INDEX]
	var dice := RandomNumberGenerator.new()
	dice.seed = 5
	var shapes: Array[PackedVector3Array] = []
	for i in 6:
		# Cut flat faces into the ball, which makes it look broken instead of worn.
		var cuts: Array[Plane] = []
		for k in faces:
			cuts.append(Plane(Vector3(dice.randfn(), dice.randfn(), dice.randfn()).normalized(), dice.randf_range(0.27, 0.42)))
		var shape := round_points.duplicate()
		for k in shape.size():
			for cut in cuts:
				var over := cut.distance_to(shape[k])
				if over > 0.0:
					shape[k] -= cut.normal * over
		shapes.append(shape)
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var numbers := PackedVector2Array()
	var order := PackedInt32Array()
	for stone in count:
		var shape := shapes[stone % 6]
		for k in range(0, round_order.size(), 3):
			var a := shape[round_order[k]]
			var b := shape[round_order[k + 1]]
			var c := shape[round_order[k + 2]]
			var normal := (c - a).cross(b - a)
			if normal.length_squared() < 1e-9:
				continue
			for corner: Vector3 in [a, b, c]:
				order.append(points.size())
				points.append(corner)
				normals.append(normal.normalized())
				numbers.append(Vector2(stone, stone % 6))
	return _pack(points, PackedVector2Array(), numbers, normals, order)
