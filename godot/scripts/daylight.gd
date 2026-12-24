class_name Daylight
extends Node3D
## Sun, sky and brightness. The sun stands where it really would for the latitude, month and time.

const FULL_SUN := 4.2
## Name, share of the sky with clouds, how much of the sun comes through, haze (per metre).
const WEATHER := [["晴時多雲", 0.30, 1.0, 0.000035], ["晴朗", 0.08, 1.0, 0.000025], ["多雲", 0.58, 0.75, 0.00005], ["陰天", 1.0, 0.13, 0.00009], ["有霧", 1.0, 0.16, 0.0055]]

var latitude := 45.0
var month := 7
var hour := 10.0
var brightness := 1.0
var weather := 0
var clouds := Clouds.new()
var _above := 0.0  ## 1 when the player stands above the clouds
var _base := Clouds.BASE  ## height of the clouds above the sea
var _thin := 1.0  ## goes to 0 while the clouds change their height
var _arrived := false
var sun := DirectionalLight3D.new()
var look := Environment.new()
var sky_material := PhysicalSkyMaterial.new()
var altitude := 0.0
var _night_sky: ImageTexture


func _ready() -> void:
	sun.add_to_group("sun")
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 700.0
	sun.directional_shadow_split_1 = 0.04
	sun.directional_shadow_split_2 = 0.13
	sun.directional_shadow_split_3 = 0.4
	sun.light_angular_distance = 0.5
	add_child(sun)
	sky_material.turbidity = 3.0
	sky_material.ground_color = Color(0.22, 0.24, 0.2)
	_night_sky = _stars()
	var sky := Sky.new()
	sky.sky_material = sky_material
	look.background_mode = Environment.BG_SKY
	look.sky = sky
	look.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	look.tonemap_mode = Environment.TONE_MAPPER_AGX
	# AgX washes out strong light, this gives some of the colour back.
	look.adjustment_enabled = true
	look.adjustment_saturation = 1.22
	look.adjustment_contrast = 1.06
	# Ground colours are real reflectance (grass is about 0.08), so the light has to be strong.
	look.ambient_light_sky_contribution = 1.0
	look.ssao_enabled = true
	look.ssao_radius = 2.0
	look.fog_enabled = true
	look.fog_density = 0.000035
	look.fog_aerial_perspective = 0.75
	look.fog_sky_affect = 0.0
	var holder := WorldEnvironment.new()
	holder.environment = look
	add_child(holder)
	add_child(clouds)
	update()


## Start of a visit: morning in the green season of that half of the world.
func arrive(at_latitude: float) -> void:
	latitude = at_latitude
	month = 7 if latitude >= 0.0 else 1
	hour = 10.0
	brightness = 1.0
	weather = 0
	_arrived = true
	update()


func shift(hours: float, months: int, bright: float) -> void:
	hour = fposmod(hour + hours, 24.0)
	month = posmod(month - 1 + months, 12) + 1
	brightness = clampf(brightness * pow(2.0, bright), 0.2, 5.0)
	update()


## Whoever climbs above the clouds has clear sky again. On the slopes in between the clouds hang above the land
## and not on it. On high mountains they lie in the valleys, as a sea of clouds.
func seen_from(height: float, ground: float, at_once := false) -> void:
	var goal := Clouds.BASE if ground < 800.0 or ground > Clouds.BASE + Clouds.THICK - 100.0 else ground + 750.0
	if _arrived or at_once:
		_base = goal
		_thin = 1.0
		_arrived = false
	elif absf(goal - _base) > (30.0 if _thin < 1.0 else 260.0):
		_thin = maxf(_thin - 0.012, 0.0)
		if _thin == 0.0:
			_base = goal
	else:
		_thin = minf(_thin + 0.012, 1.0)
	var above := smoothstep(_base + 500.0, _base + Clouds.THICK, height)
	clouds.material.set_shader_parameter("base", _base)
	clouds.material.set_shader_parameter("fading", _thin)
	if absf(above - _above) > 0.02 or above != _above and (above == 0.0 or above == 1.0):
		_above = above
		update()


func change_weather() -> void:
	weather = (weather + 1) % WEATHER.size()
	update()


## Direction to the sun in Godot axes (x east, -z north). Hours are solar time, noon is when the sun stands highest.
func sun_direction() -> Vector3:
	var day := (month - 1) * 30.4 + 15.0
	var tilt := deg_to_rad(23.44) * sin(TAU * (284.0 + day) / 365.0)
	var turn := deg_to_rad((hour - 12.0) * 15.0)
	var lat := deg_to_rad(latitude)
	var up := sin(lat) * sin(tilt) + cos(lat) * cos(tilt) * cos(turn)
	var north := cos(lat) * sin(tilt) - sin(lat) * cos(tilt) * cos(turn)
	var east := -cos(tilt) * sin(turn)
	return Vector3(east, up, -north).normalized()


func update() -> void:
	var to_sun := sun_direction()
	altitude = rad_to_deg(asin(to_sun.y))
	var dark := night()
	if altitude > -3.0:
		# Low sun shines through more air: weaker and redder.
		var air := 1.0 / maxf(to_sun.y, 0.12) - 1.0
		sun.light_color = Color(exp(-0.03 * air), 0.95 * exp(-0.09 * air), 0.88 * exp(-0.20 * air))
		sun.light_energy = FULL_SUN * smoothstep(-2.5, 3.0, altitude)
		sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_AND_SKY
	else:
		# The full moon stands opposite the sun. It lights the ground but must not draw a sun in the sky.
		to_sun = Vector3(-to_sun.x, maxf(-to_sun.y, 0.35), -to_sun.z).normalized()
		sun.light_color = Color(0.74, 0.82, 1.0)
		sun.light_energy = 0.32 * smoothstep(-3.0, -8.0, altitude)
		sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	RenderingServer.global_shader_parameter_set("sunward", to_sun)
	sun.basis = Basis.looking_at(-to_sun, Vector3.UP if absf(to_sun.y) < 0.99 else Vector3.FORWARD)
	sky_material.energy_multiplier = 3.2
	sky_material.night_sky = _night_sky if altitude < -3.0 else null
	# Eyes open up when it gets dark, though not enough to turn night into day.
	var adapted := lerpf(3.4, 1.0, smoothstep(-4.0, 22.0, altitude)) * lerpf(1.0, 0.82, smoothstep(35.0, 65.0, altitude))
	look.tonemap_exposure = 1.05 * brightness * adapted
	look.ambient_light_color = Color(0.40, 0.47, 0.64)
	look.ambient_light_sky_contribution = lerpf(1.0, 0.0, dark)
	look.ambient_light_energy = lerpf(1.0, 0.22, dark)
	look.background_energy_multiplier = 1.0
	_apply_weather(to_sun, dark)
	# Lamps in a house look the same by day and by night, because eyes get used to them. What falls in through windows follows the sky.
	RenderingServer.global_shader_parameter_set("lamplight", 0.62 * brightness / look.tonemap_exposure)
	RenderingServer.global_shader_parameter_set("skylight", Vector3(0.86, 0.94, 1.0) * smoothstep(-7.0, 25.0, altitude) * lerpf(1.35, 0.8, WEATHER[weather][1]))
	if is_inside_tree():
		get_tree().call_group("night", "set_night", dark)


func _apply_weather(to_sun: Vector3, dark: float) -> void:
	var now: Array = WEATHER[weather]
	var cover: float = now[1]
	var grey := smoothstep(0.6, 1.0, cover) * (1.0 - _above)
	var sunlight := sun.light_color * sun.light_energy
	sun.light_energy *= lerpf(now[2], 1.0, _above)
	sun.shadow_opacity = lerpf(1.0, 0.75, grey)
	sky_material.turbidity = lerpf(3.0, 9.0, grey)
	look.fog_density = lerpf(now[3], minf(now[3], 0.00004), _above)
	look.adjustment_saturation = lerpf(1.22, 1.10, grey)
	look.ambient_light_energy *= lerpf(1.0, 1.9, grey * (1.0 - dark))
	look.tonemap_exposure *= lerpf(1.0, 1.35, grey * (1.0 - dark))
	# What the clouds are lit with: sun from one side, blue sky from above.
	var day := smoothstep(-6.0, 25.0, altitude)
	var sky := Color(0.50, 0.60, 0.78) * lerpf(0.02, 1.05, day)
	var haze := Color(0.70, 0.79, 0.92) * lerpf(0.03, 1.7, day)
	var warm := smoothstep(14.0, 0.0, altitude) * smoothstep(-6.0, 0.0, altitude)
	haze = haze.lerp(Color(1.0, 0.62, 0.38) * 0.9, warm * 0.6)
	clouds.material.set_shader_parameter("cover", cover)
	clouds.material.set_shader_parameter("to_sun", to_sun)
	clouds.material.set_shader_parameter("sunlight", Vector3(sunlight.r, sunlight.g, sunlight.b) * 0.62)
	clouds.material.set_shader_parameter("skylight", Vector3(sky.r, sky.g, sky.b))
	clouds.material.set_shader_parameter("haze", Vector3(haze.r, haze.g, haze.b))
	clouds.material.set_shader_parameter("density", lerpf(1.0, 0.55, grey))


## A dark blue sky with stars, for the hours without sun.
static func _stars() -> ImageTexture:
	var picture := Image.create(4096, 2048, false, Image.FORMAT_RGB8)
	picture.fill(Color(0.05, 0.065, 0.11))
	var dice := RandomNumberGenerator.new()
	dice.seed = 7
	for i in 4500:
		# Even on the sphere, so fewer rows near the poles.
		var row := int(acos(dice.randf_range(-1.0, 1.0)) / PI * 2047.0)
		var shine := pow(dice.randf(), 5.0) * 0.6 + 0.16
		picture.set_pixel(dice.randi_range(0, 4095), row, Color(shine, shine, minf(1.0, shine * 1.08)))
	return ImageTexture.create_from_image(picture)


func night() -> float:
	return 1.0 - smoothstep(-7.0, 2.0, altitude)


func describe() -> String:
	return "%d 月 %02d:%02d   太陽高度 %d°   %s   亮度 ×%.1f" % [month, int(hour), int(fmod(hour, 1.0) * 60.0), roundi(altitude), WEATHER[weather][0], brightness]
