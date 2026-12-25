class_name Daylight
extends Node3D
## Sun, sky and exposure. The sun stands where it really would for the latitude, month and time.
## Light is in proportion as in nature: the table of worldgen/sky.py says how much comes from the sun and how much from each part of the sky.
## The camera then chooses its exposure like a photographer with a light meter, and film.land turns light into the colours of a picture.

const DAY := 0.27  ## exposure at noon
const NIGHT := 3.5  ## and after dusk. Lamps and lit windows are tuned to it.
const MOON := 0.055  ## light of the full moon, much weaker than after the same exposure by day
## Name, share of the sky with clouds, how much of the sun comes through, how many kilometres one sees at the sea, dust in the air (row of the table).
const WEATHER := [["晴時多雲", 0.30, 1.0, 55.0, 1], ["晴朗", 0.08, 1.0, 85.0, 0], ["多雲", 0.58, 0.85, 38.0, 1], ["陰天", 1.0, 0.0, 22.0, 1], ["有霧", 1.0, 0.0, 0.7, 2]]
## Which maps of clouds.land belong to it, and how much ice there is high above.
const HEAPS := [Vector4(0, 1, 0, 0), Vector4(1, 0, 0, 0), Vector4(0, 0, 1, 0), Vector4(0, 0, 0, 1), Vector4(0, 0, 0, 1)]
const ICE := [0.15, 0.2, 0.1, 0.0, 0.0]
const LAND := 1  ## layers: everything that stands there; what only the camera from above sees, see shade.gd; and what it must not see
const FROM_ABOVE := 2
const LIGHT := 4
const ROOMS := 8  ## the insides of houses, where no lamp of the street shines in
const SENSITIVITY := 800.0  ## what Godot calls an average brightness of 1
const ROOM := Vector2(0.03, 0.75)  ## how bright rooms are between which the camera makes up for the difference
const Meter := preload("res://scripts/meter.gd")
const SHADE := 74.0  ## of 255: land, houses and woods in a photograph by day are hardly ever darker than that in the middle
const ROOM_SHADE := 120.0  ## and the middle of photographs of halls, libraries and classrooms: white walls come out light grey, not white
const LAMPLIGHT := 0.15  ## of the lamps in rooms on a floor. Real ones are weaker beside the sun, but no camera shows a lit room and the view from its window at once.
const DUST_HIGH := 1400.0  ## metres in which the haze gets to a third
## Cool air gathers on low land by night and is full of mist until the sun has warmed the ground: how much in which weather, and how thick it lies.
const MISTY := [0.0010, 0.0015, 0.0006, 0.0004, 0.0]
const MIST_DEEP := 16.0
const LOWS := 15  ## places along each side of the square in which low land is looked for
const LOW_STEP := 130.0  ## metres between them

var latitude := 45.0
var town := 0.0  ## 1 in a large city, whose lamps shine on the sky by night
var month := 7
var hour := 10.0
var brightness := 1.0
var weather := 0
var clouds := Clouds.new()
var air := MeshInstance3D.new()  ## the haze over everything, see air.gdshader
var shade := Shade.new()
var _above := 0.0  ## 1 when the player stands above the clouds
var _base := Clouds.BASE  ## height of the clouds above the sea
var _height := 0.0  ## of the player above the sea
var _thin := 1.0  ## goes to 0 while the clouds change their height
var _arrived := false
var sun := DirectionalLight3D.new()
var look := Environment.new()
var eye := CameraAttributesPractical.new()  ## opens up in woods and houses
var indoors := false
var _inside := 0.0  ## goes to 1 while the eye gets used to a room
var _settling := 0  ## frames in which it does so at once
var _glare := 0.0  ## 1 when one looks towards the sun
var _meter := Meter.new()
var _opened := 1.0  ## how much longer the camera exposes than for land in the sun
var _open_goal := 0.0  ## where that goes, as a logarithm
var _asked := Vector3.INF  ## where low land was looked for the last time
var _found := PackedFloat32Array()  ## heights that are known by now
var _low := 0.0  ## height of the low land around
var _flat := 0.0  ## 1 where cool air stays, 0 between mountains, where it flows away
var _misty := 0.0  ## how much there would be of it on flat land
var _mist := Vector4(0.0, 0.0, 7.0, 0.0)  ## see air_mist in air.gdshaderinc
var sky_material := ShaderMaterial.new()
var shadow_reach := 700.0
var altitude := 0.0
var _exposure := DAY
var _heights: Array  ## of the sun, in the table
var _dusts := 0  ## rows of the table for each of them
var _table := {}
var grey := 0.0  ## share of the sky under one closed layer
var _sky_light := [0.0, Color.BLACK, 0.0, 1.0]  ## strength of the table, colour of the clouds, light of a closed layer, thinness of the air
var _sky_sheets: Array[Image]
var _sky_table: ImageTexture3D  ## kept, because the renderer only knows its number


func _ready() -> void:
	sun.add_to_group("sun")
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 700.0
	# Wide first parts: a tree that stands in two of them is drawn twice, which costs more than finer edges are worth.
	sun.directional_shadow_split_1 = 0.08
	sun.directional_shadow_split_2 = 0.22
	sun.directional_shadow_split_3 = 0.5
	sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	add_child(sun)
	_read_table()
	sky_material.shader = load("res://shaders/sky.gdshader")
	sky_material.set_shader_parameter("stars", _stars())
	var sky := Sky.new()
	sky.sky_material = sky_material
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	look.background_mode = Environment.BG_SKY
	look.sky = sky
	look.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	look.ambient_light_color = Color.BLACK  # fills up what the sky gives less, see ambient_light_sky_contribution
	# Reinhard only squeezes all light into the range of the table, which does the rest. See worldgen/film.py.
	var film := LandFile.open("res://assets/sky/film.land")
	look.tonemap_mode = Environment.TONE_MAPPER_REINHARDT
	look.tonemap_white = film.about.white
	look.ssr_fade_out = 2.0
	look.adjustment_enabled = true
	look.adjustment_color_correction = _block(_sheets(film.raw("film"), Vector3i.ONE * int(film.about.size)))
	var holder := WorldEnvironment.new()
	holder.environment = look
	eye.auto_exposure_enabled = true
	holder.camera_attributes = eye
	add_child(holder)
	Clouds.cover_screen(air, load("res://shaders/air.gdshader"), -101)
	add_child(air)
	clouds.mirror = sky_material
	clouds.land = air.material_override
	add_child(clouds)
	add_child(shade)
	add_child(_meter)
	for thing: VisualInstance3D in [sun, air, clouds]:
		thing.layers = LIGHT
	update()


func _read_table() -> void:
	var file := LandFile.open("res://assets/sky/sky.land")
	_heights = file.about.altitude
	_dusts = file.about.dust.size()
	for name: String in ["sun", "fill", "rim"]:
		_table[name] = file.raw(name).to_float32_array()
	_sky_sheets = _sheets(file.raw("sky"), Vector3i(file.about.columns, file.about.rows, _heights.size() * file.about.dust.size()))
	_sky_table = _block(_sky_sheets)
	RenderingServer.global_shader_parameter_set("sky_table", _sky_table)


static func _sheets(bytes: PackedByteArray, size: Vector3i) -> Array[Image]:
	var sheet := size.x * size.y * 8
	var layers: Array[Image] = []
	for i in size.z:
		layers.append(Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBAH, bytes.slice(i * sheet, (i + 1) * sheet)))
	return layers


static func _block(sheets: Array[Image]) -> ImageTexture3D:
	var block := ImageTexture3D.new()
	block.create(sheets[0].get_format(), sheets[0].get_width(), sheets[0].get_height(), sheets.size(), false, sheets)
	return block


## Place of a height of the sun in the table, as a row with a fraction.
func _row(up: float) -> float:
	var i := clampi(_heights.bsearch(up), 1, _heights.size() - 1)
	return i - 1 + clampf(inverse_lerp(_heights[i - 1], _heights[i], up), 0.0, 1.0)


## Dust in the air, as a row of the table with a fraction. The first row is the sky over high mountains, which stand above most of the dust.
func _dust() -> float:
	return (1.0 + WEATHER[weather][4]) * smoothstep(3000.0, 500.0, _height)


func _depth(up: float) -> float:
	return (floorf(_dust()) * _heights.size() + _row(up) + 0.5) / (_heights.size() * _dusts)


func _light(name: String, up: float) -> Color:
	var row := _row(up)
	var i := mini(int(row), _heights.size() - 2)
	var list: PackedFloat32Array = _table[name]
	var at := func(k: int) -> Color:
		return Color(list[k * 3], list[k * 3 + 1], list[k * 3 + 2])
	var dust := _dust()
	var clean := int(dust) * _heights.size() + i
	var dusty := mini(ceili(dust), _dusts - 1) * _heights.size() + i
	return at.call(clean).lerp(at.call(clean + 1), row - i).lerp(at.call(dusty).lerp(at.call(dusty + 1), row - i), fposmod(dust, 1.0))


## Start of a visit: morning in the green season of that half of the world.
func arrive(at_latitude: float) -> void:
	latitude = at_latitude
	month = 7 if latitude >= 0.0 else 1
	hour = 10.0
	brightness = 1.0
	weather = 0
	_arrived = true
	_asked = Vector3.INF
	_found.clear()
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
		_settling = 40
		shade.hurry()
		clouds.shape("base", _base)
		clouds.hurry()
	elif absf(goal - _base) > (30.0 if _thin < 1.0 else 260.0):
		_thin = maxf(_thin - 0.012, 0.0)
		if _thin == 0.0:
			_base = goal
			clouds.shape("base", _base)
			clouds.hurry()
	else:
		_thin = minf(_thin + 0.012, 1.0)
	var above := smoothstep(_base + 500.0, _base + Clouds.THICK, height)
	clouds.material.set_shader_parameter("fading", _thin)
	if absf(above - _above) > 0.02 or above != _above and (above == 0.0 or above == 1.0) or absf(height - _height) > 50.0:
		_above = above
		_height = height
		update()


func change_weather() -> void:
	weather = (weather + 1) % WEATHER.size()
	update()
	clouds.hurry()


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


func _process(delta: float) -> void:
	_inside = move_toward(_inside, float(indoors), 1.0 if _settling > 0 else delta * 1.5)
	_settling = maxi(_settling - 1, 0)
	eye.auto_exposure_speed = 18.0 if _settling > 0 else 1.0
	# In the open update() has chosen the exposure. Where the picture would come out dark, under trees, the camera opens up, by night a little.
	# In rooms it follows what is there, so that windows are brighter than the room by day and black by night.
	var most := lerpf(0.20, 0.30, grey) / _exposure
	eye.auto_exposure_scale = most * lerpf(_blinded(delta), 1.75, _inside) * _open(delta)
	eye.auto_exposure_max_sensitivity = lerpf(most, ROOM.y, _inside) * SENSITIVITY
	eye.auto_exposure_min_sensitivity = lerpf(most / lerpf(10.0, lerpf(1.6, 2.2, town), night()), ROOM.x, _inside) * SENSITIVITY
	sun.directional_shadow_max_distance = lerpf(shadow_reach, 220.0, _inside)  # finer edges of the sun on the floor
	darken_corners()
	_find_low_land()


## A few places per frame, again after a while of walking. A fifth of them lie lower than what counts as low.
func _find_low_land() -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null or not shade.ground.is_valid():
		return
	var spot := camera.global_position
	if _found.is_empty() and Vector2(spot.x, spot.z).distance_to(Vector2(_asked.x, _asked.z)) > 300.0:
		_asked = spot
	elif _found.is_empty():
		var goal := Vector4(_misty * _flat, _low + MIST_DEEP, _mist.z, 0.0)
		if _mist != goal:
			_mist = goal if _settling > 0 else Vector4(move_toward(_mist.x, goal.x, 1e-5), move_toward(_mist.y, goal.y, 0.05), goal.z, 0.0)
			RenderingServer.global_shader_parameter_set("air_mist", _mist)
		return
	while _found.size() < LOWS * LOWS:
		var at := Vector2(_found.size() % LOWS, _found.size() / LOWS) - Vector2.ONE * (LOWS - 1) * 0.5
		_found.append(shade.ground.call(_asked.x + at.x * LOW_STEP, _asked.z + at.y * LOW_STEP))
		if _found.size() % LOWS == 0 and _settling == 0:
			return
	_found.sort()
	_low = _found[LOWS * LOWS / 5]
	_flat = smoothstep(260.0, 110.0, _found[LOWS * LOWS * 4 / 5] - _found[LOWS * LOWS / 20])
	_found.clear()


## With the sun in the picture, or the glow where it has set, every camera closes by about half a stop.
func _blinded(delta: float) -> float:
	var camera := get_viewport().get_camera_3d()
	var facing := -camera.global_basis.z.dot(sun_direction()) if camera != null else 0.0
	var goal := smoothstep(0.55, 0.95, facing) * smoothstep(-9.0, -3.0, altitude) * (1.0 - grey)
	_glare = move_toward(_glare, goal, 1.0 if _settling > 0 else delta * 0.8)
	return lerpf(1.0, 0.75, _glare)


## In a shady place under a bright sky a camera exposes for the place and lets the sky burn out. By night the dark may be dark.
func _open(delta: float) -> float:
	_meter.ask()
	if _meter.fresh:
		_meter.fresh = false
		var share := lerpf(smoothstep(-2.0, 8.0, altitude), 0.8, _inside)
		var wanted := lerpf(SHADE, ROOM_SHADE, _inside)
		var wrong := log(wanted / (_meter.middle if _meter.middle > 0.0 else lerpf(wanted, Meter.WHITE, _inside)))
		_open_goal = clampf(log(_opened) + wrong, -log(3.5) * _inside, log(lerpf(4.0, 1.3, _inside))) * share if absf(wrong) > 0.04 else log(_opened)
	_opened = exp(move_toward(log(_opened), _open_goal, 0.2 if _settling > 0 else delta * 0.8))
	return _opened


## Corners get dark from the depth of the picture alone, see air.gdshader, unless Godot does it, which is too slow for walking.
## So are floors that mirror what stands on them (6 ms), which rooms need more than streets: without it benches seem to hover.
func darken_corners() -> void:
	look.ssr_enabled = Quality.level > 1 and indoors
	air.material_override.set_shader_parameter("corners", 0.0 if look.ssao_enabled else lerpf(0.9, 1.5, _inside))
	air.material_override.set_shader_parameter("reach", lerpf(1.8, 1.1, _inside))


func update() -> void:
	var now: Array = WEATHER[weather]
	var to_sun := sun_direction()
	altitude = rad_to_deg(asin(to_sun.y))
	var dark := night()
	var cover: float = now[1]
	grey = smoothstep(0.6, 1.0, cover) * (1.0 - _above)
	var direct := _light("sun", altitude) * smoothstep(-0.8, 0.8, altitude)
	var thin_air := exp(-maxf(_height - 3000.0 * maxf(1.0 - _dust(), 0.0), 0.0) / 9000.0)  # the first row of the table is seen from 3000 m
	var fill := _light("fill", altitude) * thin_air
	var whole := direct.get_luminance() * maxf(to_sun.y, 0.0) + fill.get_luminance()
	# The meter sees half sky and half land, which throws back an eighth of its light. Upright things count, which a low sun lights fully.
	var land := direct.get_luminance() * lerpf(0.45, 1.0, maxf(to_sun.y, 0.0)) + fill.get_luminance()
	var metered := lerpf(sqrt((_light("rim", altitude).get_luminance() * 0.9 + land * 0.12) * 3.0 * land), whole, grey)
	# From noon to night the light falls to a millionth. Exposure makes up for most of it, but not all: dusk may look like dusk.
	var exposure := DAY * pow(NIGHT / DAY, smoothstep(12.0, -4.0, altitude))
	# A grey card in the sun comes out half a stop brighter than the middle, as on most photographs of a fine day.
	# Around sunset the sky is many times brighter than the land, and one saves the sky.
	# Under clouds the sky may burn out to white.
	var goal := lerpf(2.35, 1.35, smoothstep(12.0, 0.0, altitude)) * lerpf(1.0, 1.15, grey) * lerpf(1.0, 0.06, smoothstep(0.0, -11.0, altitude)) * (1.0 - 0.35 * smoothstep(4.0, -1.0, altitude) * smoothstep(-9.0, -5.0, altitude))
	var strength := goal / (exposure * metered) if altitude > -14.0 else 0.0
	var through := lerpf(now[2], 1.0, _above)
	var layer := whole * strength * lerpf(1.0, 0.9, grey)
	direct *= strength
	fill *= strength
	# The full moon stands opposite the sun and its light goes through the same air.
	var moon := smoothstep(-5.0, -10.0, altitude)
	var to_moon := Vector3(-to_sun.x, maxf(-to_sun.y, 0.35), -to_sun.z).normalized()
	var moon_up := rad_to_deg(asin(to_moon.y))
	var moonlight := MOON * lerpf(1.0, 0.08, town) / _light("sun", moon_up).get_luminance() * moon  # exposed for street lamps, it is weak
	if altitude < -5.0:
		direct = _light("sun", moon_up) * moonlight
		fill += _light("fill", moon_up) * moonlight
		layer += direct.get_luminance() * to_moon.y * 0.5
	var lamp_way := to_moon if altitude < -5.0 else to_sun
	RenderingServer.global_shader_parameter_set("sunward", lamp_way)
	RenderingServer.global_shader_parameter_set("sky_sun", to_sun)
	RenderingServer.global_shader_parameter_set("sky_high", Vector2(fposmod(_dust(), 1.0), thin_air))
	RenderingServer.global_shader_parameter_set("sky_state", Vector4(_depth(altitude), strength * _light("fill", altitude).g, grey, layer))
	RenderingServer.global_shader_parameter_set("sky_night", Vector4(_depth(moon_up), moonlight * _light("fill", moon_up).g, lerpf(0.001, 0.035, town) * dark, 0.0012 * dark))
	var glare := direct * lerpf(through, 0.0, grey)
	# Under a closed layer a third of the light still comes from above and not from all sides: soft shade under trees and eaves.
	sun.light_angular_distance = lerpf(0.5, 9.0, grey)
	var from := lamp_way.slerp(Vector3.UP, 0.75 * grey).normalized()
	sun.basis = Basis.looking_at(-from, Vector3.UP if absf(from.y) < 0.99 else Vector3.FORWARD)
	# Whatever throws a shadow has to stand within this length towards the sun. What does not is squeezed flat, and the sun shines through crowns, walls and roofs.
	sun.directional_shadow_pancake_size = clampf(45.0 / maxf(from.y, 0.05), 90.0, 300.0)
	_shine(glare + Color(0.96, 1.0, 1.05) * layer * 0.35 * grey)
	fill = fill.lerp(Color(0.96, 1.0, 1.05) * layer, grey)
	sky_material.set_shader_parameter("star_light", smoothstep(-6.0, -14.0, altitude) * 0.10 * (1.0 - grey))
	sky_material.set_shader_parameter("disc", _vector(glare) * (900.0 if altitude > -5.0 else 14.0))
	var open := _vector(glare * maxf(lamp_way.y, 0.0) + fill)
	_sky_light = [strength * _light("fill", altitude).g, (direct * 0.45 + fill * 0.5) if altitude > -5.0 else fill, layer, thin_air]
	var lamps := Vector3(1.0, 0.78, 0.56) * 0.035 * town * dark  # of a town, thrown back by its streets
	sky_material.set_shader_parameter("ground", open * Vector3(0.10, 0.10, 0.075) + lamps)  # what the land throws back
	look.ambient_light_sky_contribution = lerpf(1.0, 0.68, grey)
	look.tonemap_exposure = exposure * brightness
	_exposure = exposure
	# At the far end 2 % of the contrast are left. Clean air alone takes 0.012 per kilometre. Over towns lies the haze of their streets.
	var sight: float = now[3] / (1.0 + (2.2 * town if now[3] > 5.0 else 0.0))
	var dust := maxf(3.9 / sight - 0.012, 0.001) / 1000.0
	RenderingServer.global_shader_parameter_set("air_state", Vector3(dust, DUST_HIGH, smoothstep(5.0, 1.0, now[3])))
	RenderingServer.global_shader_parameter_set("open_light", open)
	var early := smoothstep(2.0, 4.5, hour) * smoothstep(22.0, 6.0, altitude) if hour < 12.0 else 0.0
	_misty = MISTY[weather] * early
	clouds.painting = grey < 1.0 and _above < 1.0
	clouds.shape("kind", HEAPS[weather])
	clouds.shape("to_sun", lamp_way)
	var under := fill.get_luminance() * 1.3 / maxf(fill.get_luminance() + glare.get_luminance() * maxf(lamp_way.y, 0.15), 1e-6)  # white clouds beside it send light, too
	air.material_override.set_shader_parameter("shaded", lerpf(clampf(under, 0.3, 1.0), 1.0, maxf(grey, _above)))
	clouds.put("icy", ICE[weather])
	# The same haze lies before the clouds, but most of it far below them.
	var low := minf(_height, _base - 100.0)
	clouds.shape("sight", (_base - low) / (dust * DUST_HIGH * (exp(-maxf(low, 0.0) / DUST_HIGH) - exp(-_base / DUST_HIGH)) + 0.000012 * (_base - low)))
	clouds.put("sunlight", _vector(direct) * lerpf(1.0, 0.4, dark))
	clouds.put("skylight", _vector(fill))
	clouds.put("groundlight", open * 0.12 + lamps)
	# Windows see the sky, which is brighter low down than on the average, and the sunny land.
	RenderingServer.global_shader_parameter_set("lamplight", LAMPLIGHT * lerpf(1.0, 2.5, dark))  # by night a hall is the brightest thing in the street
	var white := _vector(fill) * 1.2 + open * 0.12
	RenderingServer.global_shader_parameter_set("skylight", white.lerp(Vector3.ONE * white.dot(Vector3(0.21, 0.72, 0.07)), 0.55))  # a camera takes the light of a room for nearly white
	RenderingServer.global_shader_parameter_set("sunshine", _vector(glare))
	RenderingServer.global_shader_parameter_set("winter", (0.5 + 0.5 * cos((month - (1 if latitude >= 0.0 else 7)) / 6.0 * PI)) * smoothstep(14.0, 24.0, absf(latitude)))  # near the equator there is none
	if is_inside_tree():
		get_tree().call_group("night", "set_night", dark)
		get_tree().call_group("night", "set_month", posmod(month - (1 if latitude >= 0.0 else 7), 12), absf(latitude))


## Light from one direction of the sky, for pictures that ask for every part of it in turn. The same as sky_light() in the shaders, with clouds as an average.
func sky_towards(way: Vector3) -> Color:
	var rise := asin(clampf(way.y, 0.0, 1.0)) / (0.5 * PI)
	var clear: Color = _sky_light[1]
	if altitude > -5.0:
		var to_sun := sun_direction()
		var turn := absf(Vector2(way.x, way.z).angle_to(Vector2(to_sun.x, to_sun.z))) / PI
		var sheet: Image = _sky_sheets[roundi(_depth(altitude) * _sky_sheets.size() - 0.5)]
		clear = sheet.get_pixel(roundi(sqrt(turn) * (sheet.get_width() - 1)), roundi(sqrt(rise) * (sheet.get_height() - 1))) * _sky_light[0] * lerpf(1.0, _sky_light[3], sqrt(rise))
		clear = clear.lerp(_sky_light[1], WEATHER[weather][1] * 0.7 * (1.0 - _above))
	return clear.lerp(Color(0.96, 1.0, 1.05) * _sky_light[2] * (1.0 + 2.0 * way.y) / 2.334, grey)


## Light and colour apart, because Godot keeps colours of lamps between 0 and 1.
func _shine(light: Color) -> void:
	var most := maxf(maxf(light.r, light.g), maxf(light.b, 1e-6))
	sun.light_color = (light / most).linear_to_srgb()
	sun.light_energy = most
	sun.visible = most > 1e-4


static func _vector(light: Color) -> Vector3:
	return Vector3(light.r, light.g, light.b)


## Stars on a black sky.
static func _stars() -> ImageTexture:
	var picture := Image.create(4096, 2048, false, Image.FORMAT_RGB8)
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
