"""e94.py TARGETDIR: the player steps over kerbs and low edges (player.gd); the tests keep counting them (automatic.gd)."""
import sys; root=sys.argv[1]+'/godot/scripts/'
def edit(name,pairs):
    t=open(root+name,encoding='utf8',newline='').read()
    for a,b in pairs: assert t.count(a)==1,(name,a,t.count(a)); t=t.replace(a,b)
    open(root+name,'w',encoding='utf8',newline='').write(t)
edit('player.gd',[
("const JUMP := 5.5\n","const JUMP := 5.5\nconst KERB := 0.3  ## the highest edge that one steps over without thinking; a seat is 0.4 high\n"),
("var rescues := 0\n","var rescues := 0\n## Where an edge of more than 15 cm was in the way: a fault of the scene, although one gets over it. For the automatic test.\nvar edges: PackedVector3Array = []\n"),
("			velocity.y -= 9.8 * delta\n		move_and_slide()\n","			velocity.y -= 9.8 * delta\n		var standing := is_on_floor() and position.y > world.wade(position.x, position.z)\n		move_and_slide()\n		if standing and is_on_wall() and way != Vector3.ZERO:\n			_step_over(way.normalized())\n		camera.position.y = lerpf(camera.position.y, EYE, 1.0 - exp(-12.0 * delta))\n"),
("func _stay_on_map() -> void:","""## Lifts the player onto a low edge in the way, if the whole body has room above it and there is a floor to stand on. The eyes follow a little later.
func _step_over(way: Vector3) -> void:
	var beyond := way * 0.12
	var raised := global_transform.translated(Vector3.UP * KERB)
	var landing := KinematicCollision3D.new()
	if test_move(global_transform, Vector3.UP * KERB) or test_move(raised, beyond) or not test_move(raised.translated(beyond), Vector3.DOWN * KERB, landing):
		return
	var rise := KERB + landing.get_travel().y
	var edge := landing.get_position().y - position.y
	if rise < 0.02 or edge > KERB or landing.get_normal().y < cos(floor_max_angle):
		return
	position += beyond + Vector3.UP * rise
	camera.position.y -= rise
	if edge > 0.15 and edges.size() < 500 and (edges.is_empty() or edges[-1].distance_to(position) > 1.0):
		edges.append(position)


func _stay_on_map() -> void:""")])
edit('automatic.gd',[
("		await call(\"_\" + task)\n","		main.player.edges.clear()\n		await call(\"_\" + task)\n		if not main.player.edges.is_empty():\n			_check(\"no edge above 15 cm on the way; %d at (x, height, z) %s\" % [main.player.edges.size(), \" \".join(Array(main.player.edges).slice(0, 40).map(func(at: Vector3) -> String: return \"(%.1f, %.1f, %.1f)\" % [at.x, at.y, at.z]))], false)\n"),
("## The sun must rise in the east,","""## Edges on a floor in the air: the low ones are stepped over, and nothing that is as high as a seat or has no room above.
func _kerb() -> void:
	var player: Player = main.player
	var spawn: Dictionary = main.world.package.info.spawn
	var base := Vector3(spawn.x, main.world.ground(spawn.x, -spawn.y) + 80.0, -spawn.y)
	for trial: Array in [[0.1, 9.0, true], [0.28, 9.0, true], [0.28, 1.98, false], [0.34, 9.0, false], [0.45, 9.0, false]]:
		var parts := [[Vector3(4, 1, 8), Vector3(0, -0.5, 0)], [Vector3(4, 1, 4), Vector3(0, trial[0] - 0.5, -3.5)], [Vector3(4, 0.2, 4), Vector3(0, trial[1] + 0.1, -3.5)]]
		var bodies := parts.map(func(part: Array) -> StaticBody3D:
			var body := StaticBody3D.new()
			var shape := CollisionShape3D.new()
			shape.shape = BoxShape3D.new()
			shape.shape.size = part[0]
			body.add_child(shape)
			main.add_child(body)
			body.position = base + part[1]
			return body)
		player.place(base.x, base.z, 0.0)
		player.position = base + Vector3.UP * 0.02
		player.camera.position.y = Player.EYE
		await _speed_after(0.3)
		_press(KEY_W, true)
		await _speed_after(1.2)
		_press(KEY_W, false)
		var over: bool = base.z - player.position.z > 2.0 and player.position.y - base.y > trial[0] - 0.05
		_check("an edge of %.2f m with %.2f m above the floor is %s" % [trial[0], trial[1], "stepped over" if trial[2] else "in the way"], over == trial[2])
		for body: StaticBody3D in bodies:
			body.free()
		await _speed_after(0.3)
	main.player.edges.clear()


## The sun must rise in the east,""")])
