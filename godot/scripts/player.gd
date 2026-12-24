class_name Player
extends CharacterBody3D

const WALK := 2.2
const RUN := 9.0
const FLY := 60.0
const JUMP := 4.5
const EYE := 1.68

var world: World
var camera := Camera3D.new()
var flying := false
## When set, the player walks there without input. Used by the automatic test.
var walk_to: Variant = null
var rescues := 0


func _ready() -> void:
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.35
	capsule.height = 1.8
	shape.shape = capsule
	shape.position.y = 0.9
	add_child(shape)
	camera.position.y = EYE
	camera.near = 0.08
	camera.far = 48000.0
	camera.fov = 68.0
	add_child(camera)
	floor_max_angle = deg_to_rad(52)
	floor_snap_length = 0.6


func place(x: float, z: float, heading: float) -> void:
	velocity = Vector3.ZERO
	position = Vector3(x, world.ground(x, z) + 0.3, z)
	rotation.y = -deg_to_rad(heading)
	camera.rotation.x = deg_to_rad(6)
	reset_physics_interpolation()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		rotate_y(-event.relative.x * 0.0022)
		camera.rotation.x = clampf(camera.rotation.x - event.relative.y * 0.0022, -1.5, 1.5)
	elif event.is_action_pressed("fly"):
		flying = not flying
		velocity = Vector3.ZERO


func _physics_process(delta: float) -> void:
	if world == null:
		return
	var stick := Input.get_vector("left", "right", "forward", "back")
	var fast := Input.is_action_pressed("run")
	if flying:
		var way := camera.global_basis * Vector3(stick.x, 0, stick.y)
		way.y += Input.get_axis("sink", "jump")
		position += way * (FLY * (4.0 if fast else 1.0)) * delta
	else:
		var way := basis * Vector3(stick.x, 0, stick.y)
		if walk_to != null:
			way = Vector3(walk_to.x - position.x, 0, walk_to.y - position.z).limit_length(1.0)
			fast = true
		var goal := way * (RUN if fast else WALK)
		velocity.x = move_toward(velocity.x, goal.x, 30.0 * delta)
		velocity.z = move_toward(velocity.z, goal.z, 30.0 * delta)
		if is_on_floor():
			if Input.is_action_just_pressed("jump"):
				velocity.y = JUMP
		else:
			velocity.y -= 9.8 * delta
		move_and_slide()
	_stay_on_map()


func _stay_on_map() -> void:
	var limit := world.half_extent() - 60.0
	position.x = clampf(position.x, -limit, limit)
	position.z = clampf(position.z, -limit, limit)
	var floor_height := world.ground(position.x, position.z)
	if position.y < floor_height - 1.0:
		position.y = floor_height + 0.3
		velocity.y = 0.0
		if not flying:
			rescues += 1
