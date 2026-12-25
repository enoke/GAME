extends SceneTree
## godot --path godot -s view.gd -- --in=DIR --hour=10
var camera := Camera3D.new()
var z := PackedFloat32Array()
var corner := Vector2.ZERO


func _ground(x: float, y: float) -> float:
	var n := int(sqrt(z.size()))
	if n == 0:
		return 0.0
	return z[clampi(int((-y - corner.y) / 2.0), 0, n - 1) * n + clampi(int((x - corner.x) / 2.0), 0, n - 1)]


func _initialize() -> void:
	var o := {}
	for a in OS.get_cmdline_user_args():
		var p := a.trim_prefix("--").split("=", true, 1)
		o[p[0]] = p[1] if p.size() > 1 else "1"
	go.call_deferred(o)

func go(o: Dictionary) -> void:
	root.size = Vector2i(1280, 720)
	var daylight := Daylight.new()
	Lens.scatter(daylight.look)
	root.add_child(daylight)
	root.add_child(Lens.new())
	daylight.shade.ground = _ground
	Quality.level = 1
	Quality.apply(root, daylight)
	camera.far = 60000.0
	camera.near = 0.08
	camera.cull_mask &= ~Daylight.FROM_ABOVE
	root.add_child(camera)
	camera.make_current()
	daylight.arrive(24.79)
	daylight.hour = float(o.get("hour", "10")); daylight.weather = 0; daylight.month = 7
	daylight.update()
	var models := Models.new()
	root.add_child(models)
	models.set_night(daylight.night())
	var jobs: Array = JSON.parse_string(FileAccess.get_file_as_string(str(o["in"]).path_join("jobs.json")))
	for i in jobs.size():
		var job: Dictionary = jobs[i]
		var node := models.put(Models.read(str(o["in"]).path_join(job.file)), Vector3.ZERO, 0.0, 0.0, 0.0)
		for part in node.find_children("ramp*", "", true, false):
			part.visible = false
		var trial := Shader.new()  # the third round's shader, which is not in the project yet
		trial.code = FileAccess.get_file_as_string("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/r3/godot/surface.gdshader").replace('#include "sha', '#include "res://shaders/sha').replace('#include "gate', '#include "res://shaders/gate').replace('#include "sun', '#include "res://shaders/sun')
		for key: String in models._materials:
			if models._materials[key] is ShaderMaterial and models._materials[key].shader.resource_path.ends_with("surface.gdshader"):
				models._materials[key].shader = trial
		var land := MeshInstance3D.new()
		corner = Vector2(job.x, job.y)
		z = FileAccess.get_file_as_bytes(str(o["in"]).path_join(job.ground)).to_float32_array()
		var n := int(sqrt(z.size()))
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for y in n:
			for x in n:
				st.add_vertex(Vector3(job.x + x * 2.0, z[y * n + x], -(job.y + y * 2.0)))
		for y in n - 1:
			for x in n - 1:
				for k in [0, n, n + 1, 0, n + 1, 1]:
					st.add_index(y * n + x + k)
		st.generate_normals()
		land.mesh = st.commit()
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.30, 0.32, 0.25)
		mat.roughness = 0.95
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		land.material_override = mat
		root.add_child(land)
		for v: Array in job.views:
			camera.fov = v[7]
			camera.position = Vector3(v[1], v[2], v[3])
			camera.look_at(Vector3(v[4], v[5], v[6]))
			daylight.seen_from(camera.position.y, v[2] - 1.7, true)
			daylight.shade.hurry()
			for k in 40:
				await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_jpg(str(o["in"]).path_join("%d%s.jpg" % [i, v[0]]), 0.93)
		models.take_away(node)
		land.queue_free()
	quit()
