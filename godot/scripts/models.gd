class_name Models
extends Node3D
## Buildings and landmarks of a scene. Collision is built only near the player, because a city is too much at once.

const SOLID_RANGE := 140.0
const PLAIN := {
	"painted_metal": [0.45, 0.0, 0.0], "gold": [0.28, 1.0, 0.0], "glass": [0.06, 0.0, 0.0], "doorway": [0.06, 0.0, 0.0], "lamp": [0.5, 0.0, 3.0],
	"floodlit": [0.45, 0.0, 0.0],  # painted metal with lamps shining on it after dark
}

var _materials := {}
var _waiting: Array[MeshInstance3D] = []
var triangles := 0


func build(package: ScenePackage) -> void:
	add_to_group("night")
	for entry: Dictionary in package.info.get("models", []):
		var near := read(package.folder.path_join(entry.file))
		if near == null:
			continue
		add_child(near)
		_light_up(near, float(entry.get("floodlight", 0.0)))
		var far: Node3D = read(package.folder.path_join(entry.far)) if entry.has("far") else null
		if far != null:
			add_child(far)
			_light_up(far, float(entry.get("floodlight", 0.0)))
		_prepare(near, true, float(entry.get("switch", 0.0)) if far != null else 0.0, 0.0)
		if far != null:
			_prepare(far, false, 0.0, float(entry.switch))


## Show a model that read() has loaded. It is seen between two distances, 0 for no limit.
func put(model: Node3D, at: Vector3, until: float, from: float, floodlight: float) -> Node3D:
	add_child(model)
	model.position = at
	_light_up(model, floodlight)
	_prepare(model, from == 0.0, until, from)
	return model


func take_away(model: Node3D) -> void:
	_waiting = _waiting.filter(func(node: MeshInstance3D) -> bool: return not model.is_ancestor_of(node))
	model.queue_free()


static func read(path: String) -> Node3D:
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	if document.append_from_file(path, state) != OK:
		push_error("Not a readable model: " + path)
		return null
	return document.generate_scene(state)


func _prepare(root: Node3D, solid: bool, until: float, from: float) -> void:
	for node: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var original := node.mesh.surface_get_material(0)
		node.material_override = _surface(original.resource_name if original != null else "plaster")
		node.visibility_range_end = until
		node.visibility_range_begin = from
		triangles += node.mesh.surface_get_array_index_len(0) / 3
		if solid and not node.name.contains("-pass"):
			_waiting.append(node)


func _light_up(root: Node3D, strength: float) -> void:
	if strength > 0.0:
		for node: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			node.set_instance_shader_parameter("lit", strength)


func _surface(key: String) -> ShaderMaterial:
	if _materials.has(key):
		return _materials[key]
	var material := ShaderMaterial.new()
	material.shader = load("res://shaders/surface.gdshader")
	var kinds := {"facade": 1, "office": 2}
	var file := "plaster" if kinds.has(key) else key
	var folder := "terrain" if key == "grass" else "walls"
	var picture := "res://assets/%s/%s_alb_ht.png" % [folder, file]
	material.set_shader_parameter("windows", kinds.get(key, 0))
	material.set_shader_parameter("floodlight", 1.0 if key == "floodlit" else 0.0)
	material.set_shader_parameter("glazed", key == "office" or key == "glass" or key == "doorway")
	material.set_shader_parameter("doorway", key == "doorway")
	if ResourceLoader.exists(picture):
		material.set_shader_parameter("textured", true)
		material.set_shader_parameter("albedo_height", load(picture))
		material.set_shader_parameter("normal_rough", load("res://assets/%s/%s_nrm_rgh.png" % [folder, file]))
		material.set_shader_parameter("tile", _tiles().get(file, 3.0))
	elif PLAIN.has(key):
		material.set_shader_parameter("roughness", PLAIN[key][0])
		material.set_shader_parameter("metallic", PLAIN[key][1])
		material.set_shader_parameter("glow", PLAIN[key][2])
	_materials[key] = material
	return material


static func _tiles() -> Dictionary:
	var sizes := {}
	for entry: Dictionary in JSON.parse_string(FileAccess.get_file_as_string("res://assets/terrain/materials.json")):
		sizes[entry.key] = entry.tile
	return sizes


func set_night(amount: float) -> void:
	for material: ShaderMaterial in _materials.values():
		material.set_shader_parameter("night", amount)


## Make everything near this spot solid. Returns how many pieces were added.
func solidify(spot: Vector3, limit: int = 1000) -> int:
	var added := 0
	for i in range(_waiting.size() - 1, -1, -1):
		var node := _waiting[i]
		var box := node.global_transform * node.get_aabb()
		if box.grow(SOLID_RANGE).has_point(Vector3(spot.x, clampf(spot.y, box.position.y, box.end.y), spot.z)):
			node.create_trimesh_collision()
			_waiting.remove_at(i)
			added += 1
			if added >= limit:
				break
	return added
