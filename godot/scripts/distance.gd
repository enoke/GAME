class_name Distance
extends Node3D
## The land of a region beyond the loaded squares, in rings around the player that get coarser with distance.

const LEVELS := 5
const CELLS := 132  # per block; four blocks side by side make a ring
const FIRST_STEP := 16.0

static var _block: ArrayMesh

var heights: PackedFloat32Array
var size: int
var spacing: float
var height_map: ImageTexture
var colours: ImageTexture
var materials: Array[ShaderMaterial] = []
var _blocks: Array[Array] = []
var _centres: Array[Vector2] = []


func build(folder: String, about: Dictionary) -> void:
	size = int(about.wide_size)
	spacing = float(about.wide_spacing)
	var raw := _unpack(folder.path_join("wide_height.z"), size * size * 4)
	heights = raw.to_float32_array()
	height_map = ImageTexture.create_from_image(Image.create_from_data(size, size, false, Image.FORMAT_RF, raw))
	colours = packed_picture(folder.path_join("wide_colour.z"), int(size * spacing / float(about.view)))
	var wet := Image.create_from_data(size, size, false, Image.FORMAT_R8, _unpack(folder.path_join("wide_wet.z"), size * size))
	wet.generate_mipmaps()
	var wet_map := ImageTexture.create_from_image(wet)
	var highest := 4200.0
	for level in LEVELS:
		var material := ShaderMaterial.new()
		material.shader = load("res://shaders/ring.gdshader")
		material.set_shader_parameter("heights", height_map)
		material.set_shader_parameter("colours", colours)
		material.set_shader_parameter("wet", wet_map)
		material.set_shader_parameter("size", size)
		material.set_shader_parameter("spacing", spacing)
		material.set_shader_parameter("step_size", FIRST_STEP * pow(2.0, level))
		materials.append(material)
		var parts := []
		for row in 4:
			for column in 4:
				if level > 0 and row in [1, 2] and column in [1, 2]:
					continue  # the finer ring lies here
				var part := MeshInstance3D.new()
				part.mesh = _mesh()
				part.material_override = material
				part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				part.custom_aabb = AABB(Vector3(-CELLS / 2.0, -60, -CELLS / 2.0), Vector3(CELLS, highest, CELLS))
				part.set_meta("place", Vector2(column * 128 - 192, row * 128 - 192))
				add_child(part)
				parts.append(part)
		_blocks.append(parts)
		_centres.append(Vector2.INF)


static func _unpack(path: String, length: int) -> PackedByteArray:
	return FileAccess.get_file_as_bytes(path).decompress(length, FileAccess.COMPRESSION_DEFLATE)


## A picture with all its smaller copies in the format of the graphics card.
static func packed_picture(path: String, side: int) -> ImageTexture:
	var length := 0
	var each := side
	while each >= 1:
		length += maxi(each, 4) * maxi(each, 4) / 2
		each /= 2
	return ImageTexture.create_from_image(Image.create_from_data(side, side, true, Image.FORMAT_DXT1, _unpack(path, length)))


static func _mesh() -> ArrayMesh:
	if _block != null:
		return _block
	var points := PackedVector3Array()
	var order := PackedInt32Array()
	for row in CELLS + 1:
		for column in CELLS + 1:
			points.append(Vector3(column - CELLS / 2, 0, row - CELLS / 2))
	for row in CELLS:
		for column in CELLS:
			var i := row * (CELLS + 1) + column
			# The fold runs from the north-west to the south-east corner. The shader relies on it.
			order.append_array([i, i + 1, i + CELLS + 2, i, i + CELLS + 2, i + CELLS + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_INDEX] = order
	_block = ArrayMesh.new()
	_block.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return _block


func follow(spot: Vector3) -> void:
	var finer := Rect2()
	for level in LEVELS:
		var step := FIRST_STEP * pow(2.0, level)
		var centre := (Vector2(spot.x, spot.z) / (step * 2.0)).round() * step * 2.0
		if centre != _centres[level]:
			_centres[level] = centre
			materials[level].set_shader_parameter("centre", centre)
			for part: MeshInstance3D in _blocks[level]:
				var at: Vector2 = centre + part.get_meta("place") * step
				part.transform = Transform3D(Basis.from_scale(Vector3(step, 1, step)), Vector3(at.x, 0, at.y))
				var reach := CELLS / 2.0 * step + size * spacing / 2.0
				part.visible = absf(at.x) < reach and absf(at.y) < reach
		materials[level].set_shader_parameter("finer", Vector4(finer.position.x, finer.position.y, finer.end.x, finer.end.y))
		finer = Rect2(centre - Vector2.ONE * step * (CELLS / 2 + 192), Vector2.ONE * step * (CELLS + 384))


## rows: one number per row of squares, with a bit for every square that is loaded.
func hide_under(rows: PackedInt32Array) -> void:
	for material in materials:
		material.set_shader_parameter("loaded", rows)


func height(x: float, z: float) -> float:
	var at := Vector2(x, z) / spacing + Vector2.ONE * (size / 2)
	var cell := Vector2i(at.floor()).clampi(0, size - 2)
	var part := (at - Vector2(cell)).clampf(0.0, 1.0)
	var i := cell.y * size + cell.x
	return lerpf(lerpf(heights[i], heights[i + 1], part.x), lerpf(heights[i + size], heights[i + size + 1], part.x), part.y)
