class_name PlantLibrary
extends Resource
## Grown models and pictures of all plants, shared by every scene. Baked once by 'python -m worldgen plants'.

const FOLDER := "res://assets/plants/"
const FILE := FOLDER + "library.res"
const FRAME := 128  # pixels per picture of a distant tree
const TURNS := 8
const LEVELS := 4  # close up, from about 15 m, from about 40 m, and one that only throws shadows
const RISES := [0.0, 30.0, 62.0]

@export var kinds: Array = []
@export var bare := -1  # picture of a twig in winter, the one of a bough follows
@export var meshes: Array[ArrayMesh] = []  # kind, variant, level
@export var frames: PackedVector3Array = []  # per look: side of the picture, height of its middle, usual height
@export var leaves: Texture2DArray
@export var forms: Texture2DArray  # which way each leaf faces, how much light it lets through, its gloss
@export var bark: Texture2DArray
@export var crust: Texture2DArray  # the relief of the bark
@export var pictures: Texture2DArray
@export var shapes: Texture2DArray

static var _shared: PlantLibrary


static func shared() -> PlantLibrary:
	if _shared == null and FileAccess.file_exists(FILE):
		_shared = load(FILE)
	return _shared


## A look is a kind in one of its two variants.
func mesh(look: int, level: int) -> ArrayMesh:
	return meshes[look * LEVELS + level]


static func _layers(file: String, side: int, format: Image.Format) -> Array[Image]:
	var strip := Image.load_from_file(ProjectSettings.globalize_path(FOLDER + file))
	var result: Array[Image] = []
	for i in strip.get_height() / side:
		var layer := strip.get_region(Rect2i(0, i * side, side, side))
		layer.convert(format)
		layer.generate_mipmaps()
		result.append(layer)
	return result


static func _array(images: Array[Image], colour: bool) -> Texture2DArray:
	for image in images:
		image.compress(Image.COMPRESS_BPTC, Image.COMPRESS_SOURCE_SRGB if colour else Image.COMPRESS_SOURCE_GENERIC)
	var texture := Texture2DArray.new()
	texture.create_from_images(images)
	return texture


func read_models() -> void:
	var listing: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FOLDER + "plants.json"))
	var data := FileAccess.get_file_as_bytes(FOLDER + "models.bin")
	kinds = listing.kinds
	bare = int(listing.get("bare", -1))
	for kind: Dictionary in kinds:
		for model: Dictionary in kind.models:
			var n := int(model.corners)
			var at := int(model.at)
			var arrays := []
			arrays.resize(Mesh.ARRAY_MAX)
			arrays[Mesh.ARRAY_VERTEX] = data.slice(at, at + n * 12).to_vector3_array()
			arrays[Mesh.ARRAY_NORMAL] = data.slice(at + n * 12, at + n * 24).to_vector3_array()
			arrays[Mesh.ARRAY_TEX_UV] = data.slice(at + n * 24, at + n * 32).to_vector2_array()
			arrays[Mesh.ARRAY_COLOR] = data.slice(at + n * 32, at + n * 48).to_color_array()
			# Join equal corners, so the graphics card has less to do.
			var tool := SurfaceTool.new()
			tool.create_from_arrays(arrays)
			tool.index()
			meshes.append(tool.commit(null, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES))
	leaves = _array(_layers("leaves.png", int(listing.side), Image.FORMAT_RGBA8), true)
	forms = _array(_layers("forms.png", int(listing.side), Image.FORMAT_RGBA8), false)
	bark = _array(_layers("bark.png", int(listing.side), Image.FORMAT_RGBA8), true)
	crust = _array(_layers("crust.png", int(listing.side), Image.FORMAT_RGBA8), false)


## Photograph every tree from 24 sides. Needs a window.
func bake(host: Node) -> bool:
	read_models()
	var view := SubViewport.new()
	view.size = Vector2i(TURNS, RISES.size()) * FRAME * 2
	view.own_world_3d = true
	view.transparent_bg = true
	view.msaa_3d = Viewport.MSAA_8X
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	host.add_child(view)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = RISES.size()
	camera.position = Vector3(0, 0, 5)
	camera.near = 0.1
	camera.far = 10.0
	view.add_child(camera)
	var material := ShaderMaterial.new()
	material.shader = load("res://shaders/plant_bake.gdshader")
	material.set_shader_parameter("leaves", leaves)
	material.set_shader_parameter("bark", bark)
	var colours: Array[Image] = []
	var forms: Array[Image] = []
	for k in kinds.size():
		for variant in 2:
			var model: ArrayMesh = mesh(k * 2 + variant, 0)
			var box := model.get_aabb()
			var middle := box.end.y / 2.0
			var reach := maxf(maxf(-box.position.x, box.end.x), maxf(-box.position.z, box.end.z)) * 1.05
			var side := 2.0 * sqrt(middle * middle + reach * reach * 0.6)
			side = maxf(side, maxf(2.0 * reach, box.end.y * 1.02))
			frames.append(Vector3(side, middle, float(kinds[k].height)))
			var holder := Node3D.new()
			view.add_child(holder)
			for row in RISES.size():
				for column in TURNS:
					var copy := MeshInstance3D.new()
					copy.mesh = model
					copy.material_override = material
					var turned := Basis(Vector3.RIGHT, deg_to_rad(RISES[row])) * Basis(Vector3.UP, -column * TAU / TURNS)
					var spot := Vector3(column - TURNS / 2.0 + 0.5, RISES.size() / 2.0 - row - 0.5, 0)
					copy.transform = Transform3D(turned.scaled(Vector3.ONE / side), spot) * Transform3D(Basis(), Vector3(0, -middle, 0))
					holder.add_child(copy)
			var shots: Array[Image] = []
			for what in 3:
				material.set_shader_parameter("what", what)
				for i in 3:
					await host.get_tree().process_frame
				await RenderingServer.frame_post_draw
				var shot := view.get_texture().get_image()
				shot.convert(Image.FORMAT_RGBA8)
				shots.append(shot)
			holder.free()
			# Direction and shade are numbers, not colours, so undo the encoding for the screen.
			var shape := _join(shots[1], shots[2])
			for picture: Image in [shots[0], shape]:
				picture.resize(TURNS * FRAME, RISES.size() * FRAME, Image.INTERPOLATE_BILINEAR)
				picture.generate_mipmaps()
			colours.append(shots[0])
			forms.append(shape)
	view.queue_free()
	if colours.is_empty():
		return false
	pictures = _array(colours, true)
	shapes = _array(forms, false)
	return ResourceSaver.save(self, FILE, ResourceSaver.FLAG_COMPRESS) == OK


static func _join(directions: Image, shade: Image) -> Image:
	var linear := PackedByteArray()
	linear.resize(256)
	for i in 256:
		linear[i] = roundi(Color(i / 255.0, 0, 0).srgb_to_linear().r * 255.0)
	var a := directions.get_data()
	var b := shade.get_data()
	for i in range(0, a.size(), 4):
		if a[i + 3] == 0:
			a[i] = 0
			a[i + 1] = 0
			a[i + 2] = 0
			continue
		a[i] = linear[a[i]]
		a[i + 1] = linear[a[i + 1]]
		a[i + 2] = linear[a[i + 2]]
		a[i + 3] = linear[b[i]]
	return Image.create_from_data(directions.get_width(), directions.get_height(), false, Image.FORMAT_RGBA8, a)
