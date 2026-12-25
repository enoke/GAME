"""Squares of land take a fixed number of seats in the maps of the terrain. usage: seats_patch.py ROOT [apply]"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "godot/scripts/region_world.gd"
text = path.read_text(encoding="utf-8")
cut = lambda a, b: text[text.index(a):text.index(b)]
for old, new in (
    ("const WADE := 1.15\n", "const WADE := 1.15\nconst SEATS := 10  # more squares than are ever loaded\n"),
    ("var _spare: Array[Vector2i] = []  ## regions of the terrain that wait to be removed\n",
     "var _seats: Array = []  ## which square has the first, second, ... layer in the maps of the terrain, or null\nvar _coming: Array = []  ## squares that have been read and wait for their seat: [key, what was read, maps that the card has]\n"),
    ("	_make_terrain(package.info.ground, float(about.spacing))\n", "	_make_terrain(package.info.ground, float(about.spacing))\n	_make_seats(int(about.cells))\n"),
    ('''	_collect(1000 if at_once else 1)
	distance.follow(spot)
''', '''	_collect(1000 if at_once else 1)
	_seat_next()
	distance.follow(spot)
'''),
    ("""func _settle(spot: Vector3) -> void:
""", """func _settle(spot: Vector3) -> void:
	_last = spot
"""),
    ("	var lands: Array[Vector2i] = []\n	for i in limit:\n", "	for i in limit:\n"),
    ('''		_waiting.erase(key)
		if key is Vector2i:
			_add_square(key, next[1])
			lands.append(key)
		elif key is Vector3i:
''', '''		if key is Vector2i:
			_coming.append([key, next[1], 0])
			continue
		_waiting.erase(key)
		if key is Vector3i:
'''),
    ('''	if not lands.is_empty():
		_clear_spare()
		terrain.data.update_maps(Terrain3DRegion.TYPE_MAX, true, false)
		_show_gaps()


func _add_square(key: Vector2i, square: Dictionary) -> void:
	if key in _spare:  # the same place again: the new one takes its seat
		terrain.data.remove_regionl(key, false)
		terrain.data.get_regions_all().erase(key)
		_spare.erase(key)
	terrain.data.add_region(square.land, false)
	var holder''', '''	if limit > 1 and not _coming.is_empty():
		for one: Array in _coming:
			var seat := _seats.find(one[0])
			if _away(one[0], Vector2(_last.x, _last.z)) > DROP:  # read for the place where the player was before
				_waiting.erase(one[0])
				if seat >= 0:
					_seats[seat] = null
				continue
			if seat < 0:
				seat = _seats.find(null)
				_seats[seat] = one[0]
			_sit(seat, one[1].land, one[0])
			_add_square(one[0], one[1])
		_coming.clear()
		terrain.data.update_maps(Terrain3DRegion.TYPE_MAX, true, false)
		_show_gaps()


## The maps of all squares are the layers of three pictures. One layer more or less would send every square to the card again
## and stop the game for a tenth of a second. So there are always as many, and a free one waits at the far end of the land.
func _make_seats(cells: int) -> void:
	for i in SEATS:
		var land := Terrain3DRegion.new()
		land.region_size = cells
		land.vertex_spacing = terrain.vertex_spacing
		land.location = _waiting_place(i)
		land.set_maps([Image.create_empty(cells, cells, false, Image.FORMAT_RF), Image.create_empty(cells, cells, false, Image.FORMAT_RF), Image.create_empty(cells, cells, true, Image.FORMAT_RGBA8)])
		terrain.data.add_region(land, false)
		_seats.append(null)
	terrain.data.update_maps(Terrain3DRegion.TYPE_MAX, true, false)


static func _waiting_place(seat: int, near := Vector2i.ZERO) -> Vector2i:
	return Vector2i(-16 if near.x >= 0 else 15, seat - 16 if near.y >= 0 else 15 - seat)


func _sit(seat: int, land: Terrain3DRegion, place: Vector2i) -> void:
	var all: Dictionary = terrain.data.get_regions_all()
	var lands := all.values()  # their order is that of the layers, so it must not change
	lands[seat] = land
	land.location = place
	all.clear()
	for one: Terrain3DRegion in lands:
		all[one.location] = one
	terrain.data.region_locations = all.keys()


## One map of a new square goes to the card per picture. It is moved to its place when all three are there.
func _seat_next() -> void:
	if _coming.is_empty():
		return
	var key: Vector2i = _coming[0][0]
	var square: Dictionary = _coming[0][1]
	var step: int = _coming[0][2]
	if step == 0:
		var free := _seats.find(null)
		if free < 0:
			return
		_seats[free] = key
		_sit(free, square.land, _waiting_place(free, key))
	if step < 3:
		square.land.edited = true
		terrain.data.update_maps([Terrain3DRegion.TYPE_HEIGHT, Terrain3DRegion.TYPE_CONTROL, Terrain3DRegion.TYPE_COLOR][step], false, false)
		square.land.edited = false
		_coming[0][2] += 1
		return
	_coming.pop_front()
	_waiting.erase(key)
	_sit(_seats.find(key), square.land, key)
	_add_square(key, square)
	_show_gaps()


func _add_square(key: Vector2i, square: Dictionary) -> void:
	_waiting.erase(key)
	var holder'''),
    ('''	_loaded.erase(key)
	square.erase("land")
	_spare.append(key)
	_clear_spare()
''', '''	_loaded.erase(key)
	var seat := _seats.find(key)
	_sit(seat, square.land, _waiting_place(seat, key))
	_seats[seat] = null
'''),
    (cut("## Terrain3D cannot draw without any region", "## The rings must not cover the loaded squares."), ""),
):
    assert text.count(old) == 1, (text.count(old), old[:90])
    text = text.replace(old, new)
text = text.replace("	_coming.pop_front()\n	_waiting.erase(key)\n", "	_coming.pop_front()\n")
if "apply" in sys.argv:
    path.write_text(text, encoding="utf-8", newline="\n")
print("fits")
