class_name ScenePackage
extends RefCounted
## Reads a scene package written by worldgen.

var folder: String
var info: Dictionary


static func scenes_dir() -> String:
	return ProjectSettings.globalize_path("res://").path_join("../data/scenes").simplify_path()


static func list_names() -> PackedStringArray:
	var names := PackedStringArray()
	for entry in DirAccess.get_directories_at(scenes_dir()):
		if FileAccess.file_exists(scenes_dir().path_join(entry).path_join("scene.json")):
			names.append(entry)
	return names


static func open(name: String) -> ScenePackage:
	var package := ScenePackage.new()
	package.folder = scenes_dir().path_join(name)
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(package.folder.path_join("scene.json")))
	if not parsed is Dictionary or int(parsed.get("version", 0)) != 1:
		push_error("Not a readable scene package: " + package.folder)
		return null
	package.info = parsed
	return package


func height_image(layer: String) -> Image:
	var meta: Dictionary = info[layer]
	var side := int(meta.size)
	var bytes := FileAccess.get_file_as_bytes(folder.path_join(meta.file))
	if bytes.size() != side * side * 4:
		push_error("Unexpected size of " + str(meta.file))
		return null
	return Image.create_from_data(side, side, false, Image.FORMAT_RF, bytes)
