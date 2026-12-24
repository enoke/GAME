class_name Murmur
extends AudioStreamPlayer3D
## Running water that is heard where it is closest to the listener.

const REACH := 90.0

var _courses := {}  ## name -> list of places along the water, each followed by a vector with its loudness in x
var _heard := Vector3.INF


func _init() -> void:
	stream = Murmur.loop("brook")
	attenuation_filter_cutoff_hz = 9000.0
	unit_size = 4.0
	max_distance = REACH


static func loop(name: String) -> AudioStreamWAV:
	var sound: AudioStreamWAV = load("res://assets/sound/%s.wav" % name).duplicate()
	sound.loop_mode = AudioStreamWAV.LOOP_FORWARD
	sound.loop_end = int(sound.get_length() * sound.mix_rate)
	return sound


func add(key: Variant, places: PackedVector3Array) -> void:
	if not places.is_empty():
		_courses[key] = places
		_heard = Vector3.INF


func drop(key: Variant) -> void:
	_courses.erase(key)


## Places along a sheet of water that flows, thinned out.
static func along(vertices: PackedVector3Array, flow: PackedVector2Array, corner: Vector3) -> PackedVector3Array:
	var result := PackedVector3Array()
	var seen := {}
	for i in vertices.size():
		var speed := flow[i].length()
		if speed < 0.25:
			continue
		var cell := Vector2i(int(vertices[i].x / 12.0), int(vertices[i].z / 12.0))
		if not seen.has(cell):
			seen[cell] = true
			result.append(vertices[i] + corner)
			result.append(Vector3(clampf((speed - 0.3) / 1.5, 0.1, 1.0), 0, 0))
	return result


func follow(spot: Vector3) -> void:
	if spot.distance_squared_to(_heard) < 9.0:
		return
	_heard = spot
	var best := Vector2.INF
	var place := Vector3.ZERO
	for key: Variant in _courses:
		var list: PackedVector3Array = _courses[key]
		for i in range(0, list.size(), 2):
			var away := list[i].distance_squared_to(spot)
			if away < best.x:
				best = Vector2(away, list[i + 1].x)
				place = list[i]
	if best.x < REACH * REACH:
		position = place
		volume_db = lerpf(-14.0, -2.0, clampf(best.y, 0.0, 1.0))
	if is_inside_tree() and (best.x < REACH * REACH) != playing:
		playing = not playing
