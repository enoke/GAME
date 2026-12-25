extends Node3D
## Lamps of buildings and landmarks: on paths, over entrances, signs. All of them are bright by themselves after dark, see surface.gdshader;
## real light on the ground and on walls comes from the ones next to the player.

const PLACES := "lamps"  ## on a mesh: four numbers for each lamp, its place and how large its bright area is
const MANY := 24
const RANGE := 70.0  ## metres
const STEP := 6.0  ## so far the player goes until the nearest are chosen again
const MERGE := 1.6  ## metres within which bright areas are one lamp

var ground := Callable()  ## height of the land, from x and z
var _known := {}  ## node -> places in the world
var _lights: Array[SpotLight3D] = []
var _dark := 0.0
var _chosen_at := Vector3.INF


## Find the lamps in a mesh that has just been read.
static func remember(mesh: Mesh, places: PackedVector3Array, index: PackedInt32Array) -> void:
	var cells := {}
	for i in range(0, index.size(), 3):
		var a := places[index[i]]
		var b := places[index[i + 1]]
		var c := places[index[i + 2]]
		var middle := (a + b + c) / 3.0
		var area := (b - a).cross(c - a).length() * 0.5
		var cell := Vector3i((middle / MERGE).floor())
		cells[cell] = cells.get(cell, Vector4.ZERO) + Vector4(middle.x, middle.y, middle.z, 1.0) * area
	var found := PackedVector4Array()
	for sum: Vector4 in cells.values():
		if sum.w > 0.02:
			found.append(Vector4(sum.x / sum.w, sum.y / sum.w, sum.z / sum.w, sum.w))
	mesh.set_meta(PLACES, found)


func add(node: MeshInstance3D) -> void:
	_known[node] = node.mesh.get_meta(PLACES)
	_chosen_at = Vector3.INF


func take_away(model: Node3D) -> void:
	for node: Node3D in _known.keys():
		if model.is_ancestor_of(node):
			_known.erase(node)


func set_dark(amount: float) -> void:
	_dark = amount
	_chosen_at = Vector3.INF


func follow(spot: Vector3) -> void:
	if spot.distance_to(_chosen_at) < STEP or _known.is_empty() or _dark == 0.0 and _lights.is_empty():
		return
	_chosen_at = spot
	var near := []
	if _dark > 0.0:
		for node: MeshInstance3D in _known:
			var here := node.global_transform.affine_inverse() * spot
			if node.get_aabb().grow(RANGE).has_point(here):
				for lamp: Vector4 in _known[node]:
					var away := here.distance_to(Vector3(lamp.x, lamp.y, lamp.z))
					if away < RANGE:
						near.append([away, node.global_transform * Vector3(lamp.x, lamp.y, lamp.z), lamp.w])
		near.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	for i in mini(near.size(), MANY):
		if i == _lights.size():
			var light := SpotLight3D.new()  # downwards, or the wall behind it would burn out
			light.light_color = Color(1.0, 0.80, 0.56)
			light.rotation.x = -PI / 2.0
			light.spot_angle = 78.0
			light.spot_angle_attenuation = 0.7
			light.spot_attenuation = 0.9
			light.light_cull_mask = ~Daylight.ROOMS  # it has no shadow and would shine through the walls
			light.distance_fade_enabled = true
			add_child(light)
			_lights.append(light)
		var place: Vector3 = near[i][1]
		var high := clampf(place.y - ground.call(place.x, place.z), 0.5, 8.0)
		# A lamp is made for the ground below it. Small ones beside a path reach three metres, one on a mast thirty.
		_lights[i].position = place
		_lights[i].spot_range = 3.0 + 3.5 * high
		_lights[i].light_energy = _dark * 0.5 * pow(high, 0.9) * minf(sqrt(near[i][2] / 0.08), 1.5)
	# The farthest have faded away before others take their place, so none is seen to go on or off.
	var reach: float = maxf((near[MANY][0] if near.size() > MANY else RANGE) - STEP, 12.0)
	for i in _lights.size():
		_lights[i].distance_fade_begin = reach * 0.6
		_lights[i].distance_fade_length = reach * 0.4
		_lights[i].visible = i < near.size()
