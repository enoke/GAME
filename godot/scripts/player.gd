class_name Player
extends CharacterBody3D

const WALK := 3.0
const RUN := 12.0
const FLY := 120.0
const FLY_FAST := 700.0
const JUMP := 5.5
const KERB := 0.3  ## the highest edge that one steps over without thinking; a seat is 0.4 high
const EYE := 1.68
const DOUBLE_TAP_MS := 350
const VIEW := 68.0  ## height of the view in degrees, as with a lens of 18 mm
const LONGEST := 135.0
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
## Where an edge of more than 15 cm was in the way: a fault of the scene, although one gets over it. For the automatic test.
var record_edges := false
var edges: PackedVector3Array = []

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
	camera.cull_mask &= ~Daylight.FROM_ABOVE
	camera.fov = VIEW
	add_child(camera)
	floor_max_angle = deg_to_rad(52)
	floor_snap_length = 0.6


func place(x: float, z: float, heading: float) -> void:
	velocity = Vector3.ZERO
	flying = false
	position = Vector3(x, world.ground(x, z) + 0.3, z)
	rotation.y = -deg_to_rad(heading)
	camera.rotation.x = deg_to_rad(6)
	camera.position.y = EYE


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var turn := 0.0022 * minf(tan(deg_to_rad(camera.fov * 0.5)) / tan(deg_to_rad(VIEW * 0.5)), 1.0)  # a long lens needs a steady hand
		rotate_y(-event.relative.x * turn)
		camera.rotation.x = clampf(camera.rotation.x - event.relative.y * turn, -1.5, 1.5)
	elif event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		var nearer: bool = event.button_index == MOUSE_BUTTON_WHEEL_UP
		if Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
			camera.fov = clampf(rad_to_deg(atan(12.0 / focal_length() / (1.12 if nearer else 1.0 / 1.12))) * 2.0, rad_to_deg(atan(12.0 / LONGEST)) * 2.0, VIEW)
		else:
			pace = clampf(pace * (1.25 if nearer else 0.8), PACE_LIMITS.x, PACE_LIMITS.y)
	elif event.is_action_pressed("forward") and not event.is_echo():
		var now := Time.get_ticks_msec()
		_locked_run = now - _last_tap < DOUBLE_TAP_MS
		_last_tap = now
	elif event.is_action_released("forward"):
		_locked_run = false
	elif event.is_action_pressed("fly"):
		_toggle_flight()


## In millimetres, for a sensor 24 mm high.
func focal_length() -> float:
	return 12.0 / tan(deg_to_rad(camera.fov * 0.5))


func _toggle_flight() -> void:
	camera.position.y = EYE
	flying = not flying
	velocity = Vector3.ZERO
	if not flying:
		# The detailed ground ends at the edge of the map.
		position = world.keep_inside(position, false)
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
		var standing := is_on_floor() and not Input.is_action_just_pressed("jump") and position.y > world.wade(position.x, position.z)
		move_and_slide()
		if standing and is_on_wall() and is_on_floor() and way != Vector3.ZERO and position.y > world.wade(position.x, position.z):
			_step_over(way.normalized())
		camera.position.y = lerpf(camera.position.y, EYE, 1.0 - exp(-12.0 * delta))
	_stay_on_map()
	speed = lerpf(speed, position.distance_to(before) / delta, 0.15)


## Lifts the player onto a low edge in the way, if the whole body has room above it and there is a floor to stand on. The eyes follow a little later.
func _step_over(way: Vector3) -> void:
	var beyond := way * 0.12
	var raised := global_transform.translated(Vector3.UP * KERB)
	var landing := KinematicCollision3D.new()
	if test_move(global_transform, Vector3.UP * KERB) or test_move(raised, beyond) or not test_move(raised.translated(beyond), Vector3.DOWN * KERB, landing):
		return
	var rise := KERB + landing.get_travel().y
	var edge := landing.get_position().y - global_position.y
	# Compare world heights at the same precision, including a kerb exactly 30 cm high.
	if rise < 0.02 or rise > KERB or landing.get_position().y > raised.origin.y or landing.get_normal().y < cos(floor_max_angle):
		return
	position += beyond + Vector3.UP * rise
	camera.position.y -= rise
	if record_edges and edge > 0.15 and (edges.is_empty() or edges[-1].distance_to(position) > 0.15):
		edges.append(position)


func _stay_on_map() -> void:
	position = world.keep_inside(position, flying)
	var floor_height := world.ground(position.x, position.z)
	if flying:
		position.y = clampf(position.y, floor_height + 0.3, 12000.0)
	elif position.y < world.wade(position.x, position.z):  # up to the chest in deep water
		position.y = world.wade(position.x, position.z)
		velocity.y = maxf(velocity.y, 0.0)
	elif position.y < floor_height - 1.0:
		position.y = floor_height + 0.3
		velocity.y = 0.0
		rescues += 1
