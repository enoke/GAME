class_name Player
extends CharacterBody3D

const WALK := 3.0
const RUN := 12.0
const FLY := 120.0
const FLY_FAST := 700.0
const JUMP := 5.5
const EYE := 1.68
const DOUBLE_TAP_MS := 350
const PACE_LIMITS := Vector2(0.25, 8.0)
## The collision surface only exists close to the player, so walking has a top speed.
const TOP_GROUND_SPEED := 60.0

var world: World
var camera := Camera3D.new()
var flying := false
## Changed with the mouse wheel.
var pace := 1.0
var running := false
var speed := 0.0
## When set, the player walks there without input. Used by the automatic test.
var walk_to: Variant = null
var rescues := 0

var _locked_run := false
var _last_tap := -DOUBLE_TAP_MS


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
	camera.far = 60000.0
	camera.fov = 68.0
	add_child(camera)
	floor_max_angle = deg_to_rad(52)
	floor_snap_length = 0.6


func place(x: float, z: float, heading: float) -> void:
	velocity = Vector3.ZERO
	flying = false
	position = Vector3(x, world.ground(x, z) + 0.3, z)
	rotation.y = -deg_to_rad(heading)
	camera.rotation.x = deg_to_rad(6)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		rotate_y(-event.relative.x * 0.0022)
		camera.rotation.x = clampf(camera.rotation.x - event.relative.y * 0.0022, -1.5, 1.5)
	elif event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		var step := 1.25 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 0.8
		pace = clampf(pace * step, PACE_LIMITS.x, PACE_LIMITS.y)
	elif event.is_action_pressed("forward") and not event.is_echo():
		var now := Time.get_ticks_msec()
		_locked_run = now - _last_tap < DOUBLE_TAP_MS
		_last_tap = now
	elif event.is_action_released("forward"):
		_locked_run = false
	elif event.is_action_pressed("fly"):
		_toggle_flight()


func _toggle_flight() -> void:
	flying = not flying
	velocity = Vector3.ZERO
	if not flying:
		# The detailed ground ends at the edge of the map.
		var limit := world.half_extent() - 60.0
		position.x = clampf(position.x, -limit, limit)
		position.z = clampf(position.z, -limit, limit)
		position.y = maxf(position.y, world.ground(position.x, position.z) + 0.3)


## Some input methods swallow Shift, so a double tap on W works as well.
func _wants_run() -> bool:
	return Input.is_action_pressed("run") or Input.is_key_pressed(KEY_SHIFT) or _locked_run


func _physics_process(delta: float) -> void:
	if world == null:
		return
	var before := position
	var stick := Input.get_vector("left", "right", "forward", "back")
	running = _wants_run()
	if flying:
		var way := camera.global_basis * Vector3(stick.x, 0, stick.y)
		way.y += Input.get_axis("sink", "jump")
		var goal := way.limit_length(1.0) * (FLY_FAST if running else FLY) * pace
		velocity = velocity.lerp(goal, 1.0 - exp(-8.0 * delta))
		position += velocity * delta
	else:
		var way := basis * Vector3(stick.x, 0, stick.y)
		if walk_to != null:
			way = Vector3(walk_to.x - position.x, 0, walk_to.y - position.z).limit_length(1.0)
			running = true
		var goal := way * minf((RUN if running else WALK) * pace, TOP_GROUND_SPEED)
		velocity.x = move_toward(velocity.x, goal.x, 45.0 * delta * maxf(1.0, pace))
		velocity.z = move_toward(velocity.z, goal.z, 45.0 * delta * maxf(1.0, pace))
		if is_on_floor():
			if Input.is_action_just_pressed("jump"):
				velocity.y = JUMP
		else:
			velocity.y -= 9.8 * delta
		move_and_slide()
	_stay_on_map()
	speed = lerpf(speed, position.distance_to(before) / delta, 0.15)


func _stay_on_map() -> void:
	var limit := world.backdrop_extent() - 2000.0 if flying else world.half_extent() - 60.0
	position.x = clampf(position.x, -limit, limit)
	position.z = clampf(position.z, -limit, limit)
	var floor_height := world.ground(position.x, position.z)
	if flying:
		position.y = clampf(position.y, floor_height + 0.3, 12000.0)
	elif position.y < floor_height - 1.0:
		position.y = floor_height + 0.3
		velocity.y = 0.0
		rescues += 1
