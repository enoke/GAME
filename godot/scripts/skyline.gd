class_name Skyline
extends Node3D
## Plain boxes for the houses of a town, for the view from far away. See worldgen/compose/skyline.py.

const STEPS := [[2600.0, 0.0], [4500.0, 8.0], [7500.0, 14.0], [12000.0, 24.0], [20000.0, 40.0], [1e9, 70.0]]  # metres away, and the lowest house that still shows

var hidden := func(_cell: Dictionary) -> bool: return false  ## whether the detailed houses of a cell stand there
var _look := ShaderMaterial.new()
var _box := _raised_box()
var _cells: Array[Dictionary] = []
var _at := 0


func _init() -> void:
	_look.shader = load("res://shaders/box.gdshader")
	add_to_group("night")


## The cells of a file with houses. May run beside the game.
static func cells(found: Dictionary, across: int, corner: Vector2, part: float) -> Array:
	var result := []
	if not found.has("far") or found.far.is_empty():
		return result
	var starts: PackedInt32Array = found["far.starts"].to_int32_array()
	for i in starts.size() - 1:
		var amount := starts[i + 1] - starts[i]
		if amount == 0:
			continue
		var rows: PackedFloat32Array = found.far.slice(starts[i] * 64, starts[i + 1] * 64).to_float32_array()
		var counts := PackedInt32Array()
		for step: Array in STEPS:
			var low := 0
			var high := amount
			while low < high:
				var middle := (low + high) / 2
				if rows[middle * 16 + 5] >= step[1]:
					low = middle + 1
				else:
					high = middle
			counts.append(low)
		var place := Vector2i(i % across, i / across)
		result.append({"cell": place, "rows": rows, "counts": counts, "box": Rect2(corner + Vector2(place) * part, Vector2.ONE * part)})
	return result


func put(list: Array) -> void:
	for cell: Dictionary in list:
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.use_custom_data = true
		many.mesh = _box
		many.instance_count = cell.rows.size() / 16
		many.buffer = cell.rows
		many.visible_instance_count = 0
		var node := MultiMeshInstance3D.new()
		node.multimesh = many
		node.material_override = _look
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)
		cell.erase("rows")
		cell.node = node
		_cells.append(cell)


## Boxes give way to the detailed buildings, and low ones are left out far away. Looks after some cells in every frame.
func follow(flat: Vector2, limit: int) -> void:
	for i in mini(limit, _cells.size()):
		_at = (_at + 1) % _cells.size()
		var cell := _cells[_at]
		var amount := 0
		if not hidden.call(cell):
			var away := flat.distance_to(flat.clamp(cell.box.position, cell.box.end))
			for k in STEPS.size():
				if away < STEPS[k][0]:
					amount = cell.counts[k]
					break
		var many: MultiMesh = cell.node.multimesh
		cell.node.visible = amount > 0
		if many.visible_instance_count != amount:
			many.visible_instance_count = amount


func set_night(amount: float) -> void:
	_look.set_shader_parameter("night", amount)


static func _raised_box() -> ArrayMesh:
	var box := BoxMesh.new()
	box.size = Vector3.ONE
	var arrays := box.get_mesh_arrays()
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	for i in points.size():
		points[i].y += 0.5
	arrays[Mesh.ARRAY_VERTEX] = points
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh
