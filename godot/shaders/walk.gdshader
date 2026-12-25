shader_type spatial;
render_mode cull_disabled;
// Footpaths, stairs, squares, parking places and sports grounds, see walks.py. UV: metres across and along the pattern.
// CUSTOM0: style, two lengths of the pattern (for a strip its width and nothing, for the edge of a step -1), a number of its own from 0 to 1.

#include "ground_look.gdshaderinc"
#include "shade.gdshaderinc"
#include "fallen.gdshaderinc"
#include "sunlight.gdshaderinc"

uniform sampler2DArray pictures : source_color, filter_linear_mipmap_anisotropic, repeat_enable;  // see LAID in materials.py
uniform sampler2DArray bumps : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D wear : filter_linear_mipmap_anisotropic, repeat_enable;  // see markings.py: cracks, stains, grit, tarred joints

const int SLABS = 0, PAVERS = 1, WAVES = 2, PEBBLES = 3, GRANITE = 4, TURFSTONE = 5, POURED = 6, TAR = 7, SETTS = 8, LEAVES = 9;
const int TILED = 9;  // drawn on the picture of poured concrete, for leaves are no floor
const int CARS = 10, SCOOTERS = 11, RUNNING = 12, COURT = 13, SOFT = 14;
const float TILES[10] = {1.8, 2.0, 2.5, 1.56, 2.0, 1.8, 4.0, 2.0, 2.4, 2.3};
const vec3 GREY = vec3(0.200, 0.192, 0.176), SAND = vec3(0.225, 0.190, 0.150), RED = vec3(0.168, 0.090, 0.069), DARK = vec3(0.118, 0.115, 0.108);

varying flat vec4 kind;
varying vec3 world;

float hash(vec2 p) {
	uvec2 q = uvec2(ivec2(floor(p))) * uvec2(1597334673u, 3812015801u);
	uint h = (q.x ^ q.y) * 1597334673u;
	return float(h ^ (h >> 16u)) / 4294967295.0;
}

void vertex() {
	kind = CUSTOM0;
	vec4 at = MODEL_MATRIX * vec4(VERTEX, 1.0);
	world = at.xyz;
	vec3 seen = (VIEW_MATRIX * at).xyz;
	// Closer to the eye on the same line of sight: the ground below is coarser from far away and must not cover the path.
	float away = length(seen);
	seen *= 1.0 - clamp(away * 0.004, 0.02, 1.6) / max(away, 2.0);
	VERTEX = seen;
	NORMAL = mat3(VIEW_MATRIX) * vec3(0.0, 1.0, 0.0);
	MODELVIEW_MATRIX = mat4(1.0);
	MODELVIEW_NORMAL_MATRIX = mat3(1.0);
}

float band(float x, float half_width, float blur) {
	return smoothstep(half_width + blur, half_width - blur, abs(x)) * min(1.0, half_width / max(blur, 0.001));
}

// The same for lines that come back every few metres. blur: metres across the pixel, for each direction by itself, so that
// lines which run away from the eye stay sharp where those across them have long become one grey.
vec2 rows(vec2 off, float half_width, float apart, vec2 blur) {
	vec2 near_ = smoothstep(half_width + blur, half_width - blur, abs(off)) * min(vec2(1.0), half_width / blur);
	return mix(near_, vec2(min(2.0 * half_width / apart, 1.0)), smoothstep(0.2, 0.5, blur / apart));
}

// The outline of a rectangle around the origin, given by half its lengths.
float frame(vec2 p, vec2 reach, float line, float blur) {
	vec2 off = abs(p) - reach;
	return band(max(off.x, off.y), line, blur);
}

float circle(vec2 p, float radius, float line, float blur) {
	return band(length(p) - radius, line, blur);
}

// What is painted on a court. p: metres from its middle, x across, y along.
float court_lines(int which, vec2 p, float blur, out float inner) {
	const float LINE = 0.025;
	vec2 q = vec2(p.x, abs(p.y));  // both halves are the same
	float found = 0.0;
	inner = 0.0;
	if (which == 1) {  // basketball
		found = max(frame(p, vec2(7.5, 14.0), LINE, blur), band(p.y, LINE, blur) * step(abs(p.x), 7.5));
		found = max(found, circle(p, 1.8, LINE, blur));
		vec2 hoop = q - vec2(0.0, 14.0 - 1.575);
		found = max(found, circle(hoop, 6.75, LINE, blur) * step(hoop.y, 1.41));
		found = max(found, band(abs(p.x) - 6.6, LINE, blur) * step(1.41, hoop.y) * step(q.y, 14.0));
		found = max(found, frame(q - vec2(0.0, 14.0 - 2.9), vec2(2.45, 2.9), LINE, blur));
		found = max(found, circle(q - vec2(0.0, 14.0 - 5.8), 1.8, LINE, blur) * step(q.y, 14.0 - 5.8));
		inner = max(step(abs(q.x), 2.45) * step(14.0 - 5.8, q.y) * step(q.y, 14.0), step(length(p), 1.8));
	} else if (which == 2) {  // tennis
		found = max(frame(p, vec2(5.485, 11.885), LINE, blur), band(abs(p.x) - 4.115, LINE, blur) * step(q.y, 11.885));
		found = max(found, band(q.y - 6.4, LINE, blur) * step(abs(p.x), 4.115));
		found = max(found, band(p.x, LINE, blur) * step(q.y, 6.4));
		inner = step(abs(p.x), 5.485) * step(q.y, 11.885);
	} else if (which == 3) {  // volleyball
		found = max(frame(p, vec2(4.5, 9.0), LINE, blur), max(band(p.y, LINE, blur), band(q.y - 3.0, LINE, blur)) * step(abs(p.x), 4.5));
		inner = step(abs(p.x), 4.5) * step(q.y, 9.0);
	} else {  // badminton
		found = max(frame(p, vec2(3.05, 6.7), LINE, blur), band(abs(p.x) - 2.59, LINE, blur) * step(q.y, 6.7));
		found = max(found, max(band(q.y - 1.98, LINE, blur), band(q.y - 5.94, LINE, blur)) * step(abs(p.x), 3.05));
		found = max(found, band(p.x, LINE, blur) * step(1.98, q.y) * step(q.y, 6.7));
		inner = step(abs(p.x), 3.05) * step(q.y, 6.7);
	}
	return found;
}

// A covered drain along the wall of a house: plates of concrete, some of steel bars. at: metres to its middle, run: along the wall.
void drain(inout vec3 colour, inout float rough, float at, float run, float seed, float grain) {
	float number = floor(run / 0.6), on = (0.5 - abs(fract(run / 0.6) - 0.5)) * 0.6;
	float inside = band(at, 0.20, grain), dice = hash(vec2(number, seed * 91.0));
	bool steel = hash(vec2(floor(number / 5.0), seed * 57.0)) > 0.70;
	vec3 plate = colour * (0.72 + 0.35 * dice);
	if (steel) {
		float bars = mix(smoothstep(0.30, 0.45, abs(fract(run / 0.03) - 0.5)), 0.30, smoothstep(0.004, 0.012, grain));
		plate = mix(vec3(0.012), vec3(0.135, 0.130, 0.122), max(bars, band(abs(at) - 0.19, 0.012, grain)));
		rough = mix(rough, 0.55, inside * bars);
	} else {
		plate *= 1.0 - 0.8 * band(on - 0.14, 0.012, grain) * step(abs(at), 0.05);  // holes to lift it by
	}
	float gap = max(band(on, 0.005, grain), band(abs(at) - 0.20, 0.006, grain));
	colour = mix(colour, plate * (1.0 - 0.7 * gap), inside);
}

void fragment() {
	int style = int(kind.x + 0.001);
	float seed = kind.w;
	vec3 wx = dFdx(world), wy = dFdy(world);
	vec2 gx = dFdx(UV), gy = dFdy(UV);
	float foot = max(length(wx), length(wy));  // metres that one pixel covers
	vec3 face = normalize(cross(wy, wx) + vec3(0.0, 1e-12, 0.0));
	vec3 to_eye = CAMERA_POSITION_WORLD - world;
	face *= dot(face, to_eye) < 0.0 ? -1.0 : 1.0;
	float grain = foot * 0.6 + 0.002;
	bool strip = kind.z == 0.0 && kind.y > 0.0 && style < CARS, lip = kind.y < 0.0;

	float wall = smoothstep(0.75, 0.5, face.y);  // the side of a slab or step
	vec2 flat_ = world.xz + vec2(0.61, 0.79) * world.y * wall;  // so that nothing smears down there
	vec4 patches = texture(land_fields, flat_ / 41.0), fine = texture(land_fields, flat_ / 9.0);
	vec4 close = texture(wear, flat_ / 5.3);
	vec2 border = land_border(world.xz);
	float edge = strip ? max(kind.y * 0.5 - abs(UV.x), border.x - 0.5) : border.x;  // metres to the grass beside
	float sky_seen = sky_share(world, vec3(0.0));

	bool banded = kind.z > 0.5 && style < TILED;
	bool grown = style == GRANITE && !banded && fract(seed * 11.0) < 0.6;  // big concrete slabs with grass between them
	int layer = grown || style == TILED ? POURED : style < CARS ? style : style == CARS && fract(kind.x) > 0.3 ? TURFSTONE : TAR;
	vec2 uv = mix(UV, vec2(UV.x + UV.y, world.y), wall) / TILES[layer];
	gx = mix(gx, vec2(gx.x + gx.y, wx.y), wall);
	gy = mix(gy, vec2(gy.x + gy.y, wy.y), wall);
	uv += vec2(seed * 7.0, seed * 3.0);
	vec4 look = textureGrad(pictures, vec3(uv, float(layer)), gx / TILES[layer], gy / TILES[layer]);
	vec4 bump = textureGrad(bumps, vec3(uv, float(layer)), gx / TILES[layer], gy / TILES[layer]);
	vec3 picture = look.rgb / 0.30, colour;
	vec2 lean = (bump.rg * 2.0 - 1.0) * vec2(1.0, -1.0);
	float rough = bump.a, open = mix(1.0, smoothstep(0.0, 0.5, look.a), 0.6), paint = 0.0, soft = 0.0;
	vec3 white = vec3(0.52, 0.51, 0.48);

	// ---- what it is made of
	vec3 green = mix(vec3(0.060, 0.050, 0.032), vec3(0.060, 0.082, 0.026), smoothstep(0.25, 0.55, fine.r + fine.a * 0.3)) * (0.7 + 0.6 * close.b);
	if (grown) {
		vec2 slab = strip ? vec2(kind.y * 0.5, 0.55) : vec2(1.2, 0.8), at = UV / slab;  // two beside each other on a path
		at.x += strip ? 0.0 : 0.5 * mod(floor(at.y), 2.0);
		vec2 off = (0.5 - abs(fract(at) - 0.5)) * slab;
		float gap = smoothstep(0.030 + grain, 0.030 - grain, min(off.x, off.y) - 0.035 * (close.b - 0.4)) * min(1.0, 0.030 / grain);
		colour = mix(picture * mix(DARK, GREY, 0.25 + 0.35 * hash(floor(at) + seed * 50.0)), green, gap);
		soft = gap;
	} else if (layer == TURFSTONE) {
		// Blocks with holes in which grass grows.
		float hole = smoothstep(0.42, 0.22, look.a);
		colour = mix(picture * GREY * 0.95, green, hole);
		soft = hole;
	} else if (layer == TAR) {
		float old = 0.4 + 0.6 * seed;
		colour = picture * mix(vec3(0.050, 0.051, 0.054), vec3(0.084, 0.082, 0.079), old) * (0.86 + 0.28 * close.g);  // as in road.gdshader
		float crack = close.r * smoothstep(0.84, 0.95, texture(land_fields, flat_ / 97.0).g) * smoothstep(0.5, 0.7, old);
		colour *= 1.0 - 0.55 * crack;
		rough = mix(rough, 0.95, old * 0.5);
		if (fract(seed * 13.0) < 0.35 && style == TAR) {  // some paths are painted red
			colour = mix(colour, picture * vec3(0.150, 0.070, 0.050), smoothstep(0.25, 0.45, close.b + 0.3));
		}
	} else if (layer == SETTS) {
		colour = picture * vec3(0.125, 0.120, 0.112);
	} else if (layer == PEBBLES) {
		colour = picture * mix(GREY, SAND, 0.4) * 0.95;
	} else if (style == TILED) {
		// Squares have small pink or white tiles, paths in parks larger ones, grey and reddish without order.
		float side = strip ? 0.4 : 0.1875;
		vec2 number = floor(UV / side) + seed * 40.0, off = (0.5 - abs(fract(UV / side) - 0.5)) * side, blur = 0.6 * (abs(gx) + abs(gy)) + 0.001;
		float apart = smoothstep(1.0, 0.3, max(blur.x, blur.y) / side);  // whether one tile can be told from the next
		vec3 tile = strip ? mix(vec3(0.215, 0.208, 0.196), vec3(0.170, 0.142, 0.134), mix(0.5, step(0.5, hash(number + 7.0)), apart)) : seed < 0.5 ? vec3(0.325, 0.315, 0.290) : vec3(0.285, 0.203, 0.144);
		if (kind.z > 0.5) {  // rows of another colour, three tiles wide, between the fields, every second time two of them, and grey where they meet
			float half_ = kind.y > 2.0 ? 1.5 * side : side, back = kind.y * 2.0;
			vec2 at = mod(UV + 0.25 * kind.y, back) - 0.25 * kind.y;
			vec2 belt = max(rows(at - half_, half_, back, blur), rows(at - kind.y - half_, half_, back, blur));
			belt = kind.y > 4.0 ? max(belt, rows(at - 5.0 * half_, half_, back, blur)) : belt;
			vec3 other = int(kind.z) == 1 ? vec3(0.215, 0.092, 0.066) : int(kind.z) == 2 ? vec3(0.125, 0.122, 0.118) : vec3(0.330, 0.318, 0.285);
			tile = mix(mix(tile, other, max(belt.x, belt.y)), int(kind.z) == 3 ? vec3(0.150, 0.143, 0.134) : other, belt.x * belt.y);
		}
		colour = mix(picture, vec3(1.0), 0.4) * tile * mix(1.0, 0.86 + 0.28 * hash(number), apart);
		vec2 joint = rows(off, strip ? 0.006 : 0.007, side, blur);
		colour *= 1.0 - (strip ? 0.6 : 0.8) * (joint.x + joint.y - joint.x * joint.y);
	} else if (lip) {
		colour = picture * GREY * 1.5;
	} else if (layer == POURED) {
		colour = picture * GREY * (0.92 + 0.16 * seed);
		// A joint every three metres, on squares both ways, and fields that dried in different shades.
		vec2 plate = vec2(strip ? 0.5 : UV.x / 3.0, UV.y / 3.0), off = (0.5 - abs(fract(plate) - 0.5)) * 3.0;
		colour *= 0.92 + 0.16 * hash(vec2(floor(plate.y) + seed * 91.0, floor(plate.x)));
		colour *= 1.0 - 0.6 * band(min(off.x, off.y), 0.007, grain);
	} else {
		vec3 tones[4] = {GREY, SAND, RED, DARK};
		int first = int(seed * 3.99);
		if (layer == GRANITE || layer == SLABS && first == 2 && seed < 0.6) {
			first = 0;
		}
		vec3 tone = tones[first], other = tones[first == 2 ? 0 : first == 0 ? 2 : 3];
		// Rows of another colour run along the edges, or across every few metres on squares.
		float rows = 0.0;
		if (layer == PAVERS || layer == WAVES) {
			rows = strip ? smoothstep(kind.y * 0.5 - 0.30 - grain, kind.y * 0.5 - 0.30 + grain, abs(UV.x)) : banded ? 0.0 : band(min(fract(UV.x / 6.0), fract(UV.y / 6.0)) * 6.0 - 0.2, 0.2, grain);
		}
		colour = picture * mix(tone, other, rows * step(0.35, fract(seed * 7.0)));
		if (layer == GRANITE) {
			vec2 slab = floor(UV * 2.0);
			colour *= 0.88 + 0.24 * hash(slab + seed * 17.0);
		}
	}

	if (banded) {  // bands of small stones, red, dark or pale, divide the square before a door into fields
		vec2 off = abs(fract(UV / kind.y + 0.5) - 0.5) * kind.y;
		float belt = smoothstep(0.20 + grain, 0.20 - grain, min(off.x, off.y)) * (1.0 - wall);
		vec3 at = vec3(UV / TILES[PAVERS], float(PAVERS)), stones[3] = {RED, DARK, GREY * 1.2};
		vec4 beds = textureGrad(bumps, at, gx / TILES[PAVERS], gy / TILES[PAVERS]);
		colour = mix(colour, textureGrad(pictures, at, gx / TILES[PAVERS], gy / TILES[PAVERS]).rgb / 0.30 * stones[int(kind.z) - 1], belt);
		lean = mix(lean, (beds.rg * 2.0 - 1.0) * vec2(1.0, -1.0), belt);
		rough = mix(rough, beds.a, belt);
	}

	vec2 to_wall = vec2(dFdx(border.y), dFdy(border.y));
	if (style == POURED && !strip && abs(border.y + 0.52) < 0.25) {
		bool across_ = abs(to_wall.x * gy.y - to_wall.y * gx.y) > abs(to_wall.y * gx.x - to_wall.x * gy.x);
		drain(colour, rough, border.y + 0.52, across_ ? UV.y : UV.x, seed, grain);
	}

	// ---- what is painted on it
	if (style == CARS || style == SCOOTERS) {
		float wide = style == CARS ? 2.5 : 1.0, deep = style == CARS ? 5.2 : 2.0;
		float at = mod(UV.x, kind.y), back = kind.z > 1.5 && at > kind.y * 0.5 ? kind.y - at : at;
		float beside = min(mod(UV.y, wide), wide - mod(UV.y, wide));
		paint = max(band(beside, 0.05, grain) * step(back, deep), max(band(back - deep, 0.05, grain), band(back - 0.06, 0.05, grain)));
		// Oil drips where the engines stand, tyres polish the lane.
		float oil = smoothstep(0.75, 0.1, length(vec2(beside - wide * 0.5, (back - deep * 0.72) * 0.6))) * step(back, deep) * float(style == CARS);
		colour *= 1.0 - (0.45 * oil * smoothstep(0.35, 0.8, close.g) + 0.10 * smoothstep(0.2, 0.0, abs(back - deep - 1.4) - 0.4)) * float(layer == TAR);
	} else if (style == RUNNING) {
		colour = mix(vec3(0.62), picture, 0.35) * vec3(0.300, 0.067, 0.033) * (0.86 + 0.28 * patches.g) * (0.93 + 0.14 * close.g);
		float lanes = 1.0 - kind.z;  // the ends of the field have the same floor without lanes
		paint = band(mod(UV.x + 0.61, 1.22) - 0.61, 0.025, grain) * step(0.03, UV.x) * lanes;
		rough = 0.92;
		lean *= 0.5;
		colour = mix(colour, vec3(0.21, 0.13, 0.10), 0.35 * smoothstep(kind.y - 2.6, kind.y - 0.8, UV.x) * smoothstep(0.3, 0.7, fine.r) * lanes);  // everybody runs on the inner lane
	} else if (style == COURT) {
		int which = int(fract(kind.x) * 100.0 + 0.5);
		vec2 size = kind.yz, court = floor(UV / size);
		float inner;
		paint = court_lines(which, UV - (court + 0.5) * size, grain, inner);
		vec3 outside[4] = {vec3(0.060, 0.120, 0.075), vec3(0.055, 0.095, 0.160), vec3(0.175, 0.070, 0.048), vec3(0.165, 0.160, 0.148)};
		vec3 inside[4] = {vec3(0.170, 0.070, 0.050), vec3(0.070, 0.135, 0.090), vec3(0.055, 0.115, 0.075), vec3(0.165, 0.160, 0.148)};
		int choice = int(fract(seed * 3.7) * 3.99);
		if (which == 2 && choice == 3) {
			choice = 0;
		}
		vec3 coat = mix(outside[choice], inside[choice], inner);
		float worn = smoothstep(0.52, 0.72, close.b * 0.5 + patches.a * 0.3 + fine.r * 0.3);
		colour = mix(coat * mix(vec3(1.0), picture, 0.35) * (0.85 + 0.3 * close.g), colour, worn * 0.55);
		rough = mix(0.80, rough, worn);
		lean *= 0.4;
	} else if (style == SOFT) {
		vec3 coats[4] = {vec3(0.050, 0.140, 0.120), vec3(0.200, 0.085, 0.045), vec3(0.055, 0.100, 0.170), vec3(0.200, 0.140, 0.050)};
		int one = int(seed * 3.99);
		float shape = smoothstep(-0.01, 0.01, patches.r - 0.5);
		colour = mix(coats[one], coats[(one + 1) % 4], shape) * (0.8 + 0.3 * close.g) * mix(vec3(1.0), picture, 0.3);
		rough = 0.92;
	}
	paint *= mix(1.0, smoothstep(0.30, 0.55, close.b * 0.62 + patches.g * 0.38 + 0.25 - 0.3 * seed), style == RUNNING ? 0.25 : 0.8);  // lanes are painted anew
	colour = mix(colour, white * (0.8 + 0.25 * close.g), paint);

	// ---- what rain, plants and feet leave behind
	float sports = float(style >= RUNNING);
	float shaded = 1.0 - sky_seen, age = 0.35 + 0.65 * fract(seed * 5.0);
	colour *= mix(1.05, 0.80, smoothstep(0.35, 0.85, patches.g * 0.55 + patches.a * 0.2 + close.g * 0.25) * (1.0 - 0.5 * sports));
	// Moss in the joints where it stays damp, and in a line along walls.
	float at_wall = smoothstep(0.45, 0.0, -border.y - 0.25 * fine.a) * step(-3.9, border.y);
	float damp = clamp(shaded * 0.75 + at_wall * 0.7 + (patches.r - 0.5) * 0.8, 0.0, 1.0) * age * (1.0 - 0.8 * sports);
	float moss = smoothstep(0.10, 0.45, damp - look.a * 0.55 + (fine.a - 0.5) * 0.35) * smoothstep(0.35, 0.95, face.y + 0.3);
	colour = mix(colour, vec3(0.046, 0.058, 0.020) * (0.7 + 0.6 * close.b), moss * 0.75);
	colour *= 1.0 - 0.30 * at_wall;
	// Soil and roots creep over the edge.
	colour *= 1.0 - (lip ? 0.10 : 0.35) * wall;  // splashed with earth
	float soil = (1.0 - 0.6 * wall) * smoothstep(0.035, -0.02, edge - 0.17 * max(fine.a - 0.38, 0.0) * age - 0.05 * close.b) * (1.0 - 0.7 * sports);
	colour = mix(colour, mix(vec3(0.075, 0.058, 0.038), vec3(0.052, 0.062, 0.022), smoothstep(0.4, 0.7, patches.a)) * (0.6 + 0.8 * close.b), soil);
	// Fallen leaves: whole drifts where the wind leaves them, along the edges and under trees.
	float drift = smoothstep(0.9, 0.0, edge) * 0.12 + shaded * 0.30 * step(border.y, -0.4) - sports * 0.2;
	drift += ((fine.r - 0.5) * 0.35 + (patches.a - 0.5) * 0.25) * clamp(1.6 * shaded + smoothstep(1.5, 0.3, edge), 0.0, 1.0);  // the wind sweeps open squares
	vec2 fallen = world.xz / TILES[LEAVES];
	vec4 leaf = textureGrad(pictures, vec3(fallen, float(LEAVES)), wx.xz / TILES[LEAVES], wy.xz / TILES[LEAVES]);
	float covered = smoothstep(0.0, 0.10, leaf.a - 1.02 + clamp(drift, 0.0, 0.75)) * smoothstep(0.7, 0.9, face.y);
	colour = mix(colour, leaf.rgb / 0.30 * vec3(0.092, 0.070, 0.042), covered);
	vec3 lying = vec3(lean.x, 0.0, -lean.y);
	float open_ = step(border.y, -0.4) * smoothstep(0.7, 0.9, face.y) * (1.0 - 0.8 * sports);
	float single = fallen_leaves(colour, lying, world.xz, wx.xz, wy.xz, foot, open_ * (0.03 + 0.55 * shaded * smoothstep(0.2, 0.7, patches.a * 0.5 + fine.r * 0.5) + 0.12 * smoothstep(1.2, 0.0, edge)) * (1.0 - covered));
	covered = max(covered, single);
	soft = max(max(soft, covered), max(soil, moss));

	vec3 upward = face;
	float det = gx.x * gy.y - gx.y * gy.x;
	if (abs(det) > 1e-12) {
		vec3 across = (wx * gy.y - wy * gx.y) / det, along = (wy * gx.x - wx * gy.x) / det;
		upward = normalize(face + (across * lean.x + along * lean.y) * 0.8 * (1.0 - 0.7 * covered));
	}
	ALBEDO = colour;
	ROUGHNESS = mix(clamp(rough, 0.35, 1.0), 0.92, soft);
	SPECULAR = 0.32;
	NORMAL = normalize(mat3(VIEW_MATRIX) * upward);
	AO = open;
	AO_LIGHT_AFFECT = 0.4;
	AO_LIGHT_AFFECT *= (1.0 - AO) / max(1.0 - AO * sky_seen, 0.01);  // the map counts for the light of the sky only
	AO *= sky_seen;
	SPECULAR *= sky_seen;
	polish = SPECULAR;
}
