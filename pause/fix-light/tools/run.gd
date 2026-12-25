extends SceneTree
func _initialize() -> void:
	var n: Node = load("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/light/runner.gd").new()
	root.add_child(n)
