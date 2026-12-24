class_name LandFile
extends RefCounted
## Reads the file of one square of a region: a short directory, then packed arrays. See worldgen/region/files.py.

var about: Dictionary
var _bytes: PackedByteArray
var _start: int


static func open(path: String) -> LandFile:
	var bytes := FileAccess.get_file_as_bytes(path)
	if bytes.size() < 8:
		push_error("Not a readable square: " + path)
		return null
	var file := LandFile.new()
	file._bytes = bytes
	file._start = 4 + bytes.decode_u32(0)
	file.about = JSON.parse_string(bytes.slice(4, file._start).get_string_from_utf8())
	return file


## Only some parts of a file, without reading the rest.
static func peek(path: String, names: Array[String]) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {}
	var start := 4 + file.get_32()
	var head: Dictionary = JSON.parse_string(file.get_buffer(start - 4).get_string_from_utf8())
	var result := {}
	for name in names:
		if head.sections.has(name):
			var at: Array = head.sections[name]
			file.seek(start + int(at[0]))
			result[name] = _open(file.get_buffer(int(at[1])), at)
	return result


## Whether there is something under this name. A list may also be there and empty.
func has(name: String) -> bool:
	return about.sections.has(name) and int(about.sections[name][2]) > 0


func raw(name: String) -> PackedByteArray:
	var at: Array = about.sections[name]
	return _open(_bytes.slice(_start + int(at[0]), _start + int(at[0]) + int(at[1])), at)


## Triangles from the lists name.vertex, name.index and those named in extra.
func sheet(name: String, extra: Dictionary) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = raw(name + ".vertex").to_vector3_array()
	arrays[Mesh.ARRAY_INDEX] = raw(name + ".index").to_int32_array()
	var flags := 0
	for kind: int in extra:
		var list := raw("%s.%s" % [name, extra[kind]])
		if kind == Mesh.ARRAY_NORMAL:
			arrays[kind] = list.to_vector3_array()
		elif kind == Mesh.ARRAY_COLOR:
			arrays[kind] = list.to_color_array()
		elif kind == Mesh.ARRAY_CUSTOM0:
			arrays[kind] = list.to_float32_array()
			flags = Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
		else:
			arrays[kind] = list.to_vector2_array()
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, flags)
	return mesh


static func _open(body: PackedByteArray, at: Array) -> PackedByteArray:
	if at[2] == 0:
		return PackedByteArray()
	return body if at[1] == at[2] else body.decompress(int(at[2]), FileAccess.COMPRESSION_DEFLATE)
