shader_type spatial;
render_mode fog_disabled;
// Rooms and furniture. CUSTOM0 holds the root of the colour and the number of the material, CUSTOM1 the normal and the
// mark of what takes the colour of its place. Light comes from lamps under the ceiling and through windows; how much of
// both a spot gets stands in a picture of the plan, see worldgen/indoors/light.py, because the sky does not shine through
// walls. The sun itself falls in through the windows of the outer wall.

#include "sunlight.gdshaderinc"

uniform vec3 accent = vec3(0.10, 0.20, 0.24);  // the coloured band along the walls
uniform bool furniture = false;
uniform sampler2D chart : filter_linear, repeat_disable, hint_default_black;  // see light.py
uniform vec4 chart_place = vec4(0.0, 0.0, 1.0, 1.0);  // its corner in metres of the house, and one over its size
uniform vec4 home = vec4(0.0, 0.0, 1.0, 0.0);  // where the house stands, cosine and sine of its turn
uniform sampler2D prints : source_color, filter_linear_mipmap_anisotropic, repeat_enable;  // see prints.py
uniform float base = 0.0;  // height of the floor
uniform float ceiling = 3.0;  // and of the lamps above it

global uniform float lamplight;
global uniform vec3 skylight;  // on a sheet under an open sky as bright as what windows see
global uniform vec3 sunshine;
global uniform vec3 sunward;

const vec3 LAMP_COLOUR = vec3(1.0, 0.965, 0.905);
const int PAINT = 0, BAND = 1, WALL_TILES = 2, TERRAZZO = 3, TILES = 4, TILES_WARM = 5, VINYL = 6, CARPET = 7, WOOD = 8, EPOXY = 9, CONCRETE = 10, RUBBER = 11, GRID = 12, PANEL = 13, METAL = 14, LAMP = 15,
	TIMBER = 16, ACOUSTIC = 17, COURT = 18, WATER = 19, GLOSS = 20, STONE = 21, PLANKS = 22, SLATS = 23, PRINT = 24, CLOTH = 25, MIRROR = 26;

varying vec3 place;
varying vec3 facing;
varying vec4 paint;
varying vec3 spot;  // in metres of the house, up from the floor
varying vec3 front;  // the normal in the axes of the house
varying flat vec3 across;  // only for water
varying vec2 edge;  // only for what is printed: 0 to 1 across its cell, from the left and from the top

float hash(vec2 p) {
	uvec2 q = uvec2(ivec2(floor(p))) * uvec2(1597334673u, 3812015801u);
	uint h = (q.x ^ q.y) * 1597334673u;
	return float(h ^ (h >> 16u)) / 4294967295.0;
}

float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

// How much of a pixel lies on the joints of a grid, without flicker far away.
float joints(vec2 p, vec2 size, float width) {
	vec2 q = p / size;
	vec2 blur = max(fwidth(q), vec2(1e-5));
	vec2 off = abs(fract(q - 0.5) - 0.5);
	vec2 w = width / size * 0.5;
	vec2 on = smoothstep(w + blur, max(w - blur, vec2(0.0)), off) * min(vec2(1.0), (w * 2.0 + 0.0) / blur + 0.25);
	return clamp(max(on.x, on.y), 0.0, 1.0);
}

vec2 to_house(vec2 p) {
	return vec2(home.z * p.x - home.w * p.y, home.w * p.x + home.z * p.y);
}

// The pool of the reactor, eight metres deep: walls that fade into the blue, the tower that goes down from the bridge,
// and the glow around the core. p lies on the surface, across the pool and along it, way goes down from there (z up).
vec3 reactor(vec2 p, vec3 way, float wide, out vec3 inner) {
	const float DEPTH = 7.6, CORE = 6.3;
	vec3 at = vec3(p, 0.0), core = vec3(0.0, 3.5, -CORE);
	vec2 wall = mix(vec2(-0.5 * wide, 0.0), vec2(0.5 * wide, 3.2 * wide), step(vec2(0.0), way.xy));
	vec2 to_wall = (wall - p) / (abs(way.xy) + 1e-4) * sign(way.xy + vec2(1e-6));
	float far = min(min(to_wall.x, to_wall.y), DEPTH / max(-way.z, 0.05));
	vec3 hit = at + way * far;
	vec2 cell = to_wall.x < to_wall.y ? hit.yz : hit.xz;
	vec3 colour = vec3(0.30, 0.38, 0.36) * (hit.z < -DEPTH + 0.05 ? 0.55 + 0.3 * noise(hit.xy * 1.7) : mix(0.82, 1.0, smoothstep(0.01, 0.03, abs(fract(cell.x / 1.45) - 0.5))) * (0.85 + 0.3 * noise(cell * 0.9)));
	colour *= (0.05 + 0.95 * exp(hit.z * 0.34));
	float near = dot(core - at, way), closest = length(at + way * clamp(near, 0.0, far) - core);
	vec3 light = vec3(0.03, 0.30, 1.0) * (1.1 * exp(-closest * closest * 0.55) + 0.30 / (1.0 + closest * closest * 0.9)) + vec3(0.25, 0.6, 1.0) * 1.5 * exp(-closest * closest * 7.0);
	float shade = 1.0;
	for (int k = 0; k < 4; k++) {  // the legs of the tower
		vec2 leg = core.xy + vec2(k % 2 == 0 ? -0.5 : 0.5, k < 2 ? -0.5 : 0.5) - p, side = normalize(way.xy + vec2(1e-5));
		float reach = dot(leg, side) / max(length(way.xy), 1e-4);
		shade = min(shade, mix(1.0, smoothstep(0.03, 0.07, abs(leg.x * side.y - leg.y * side.x)), step(0.0, reach) * step(-CORE, way.z * reach) * step(reach, far)));
	}
	vec3 water = exp(-min(far, 9.0) * vec3(0.46, 0.075, 0.045));
	inner = light * mix(0.45, 1.0, shade) * exp(-clamp(near, 0.0, far) * vec3(0.30, 0.06, 0.03)) * 0.9;
	return colour * water * mix(0.25, 1.0, shade) + vec3(0.002, 0.030, 0.045);
}

void vertex() {
	paint = CUSTOM0;
	place = VERTEX;
	facing = CUSTOM1.xyz;
	if (int(CUSTOM0.a * 32.0) == WATER) {  // its normal is the way across the lanes
		facing = vec3(0.0, 1.0, 0.0);
	}
	across = CUSTOM1.xyz;
	NORMAL = facing;
	if (furniture) {
		place *= vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));  // cloth does not grow with a bed
		if (CUSTOM1.w > 0.02) {
			paint.rgb = sqrt(paint.rgb * paint.rgb * COLOR.rgb);
		}
	}
	if (int(CUSTOM0.a * 32.0) == PRINT) {  // the colour is a place on the printed sheet, that of the piece moves it to another cell
		paint.rg = floor(CUSTOM0.rg * 255.0 + 0.5) / 256.0 + (CUSTOM1.w < 0.02 ? vec2(0.0) : COLOR.b > 0.996 ? COLOR.rg : floor(sqrt(COLOR.rg) * 255.0 + 0.5) / 256.0);  // houses built before the mark hold the plain shift
		paint.b = CUSTOM0.b;
		int corner = int(CUSTOM0.b * 255.0 + 0.5) & 3;  // see Sheet.show in fabric.py
		edge = vec2(float(corner & 1), float(corner >> 1));
	}
	vec3 world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	spot = vec3(to_house(world.xz - home.xy), world.y - base).xzy;
	vec3 way = normalize(mat3(MODEL_MATRIX) * facing);
	front = vec3(to_house(way.xz), way.y).xzy;
}

// How many parts the chart has: three where a hall reaches through several floors, else two. Its cells are 0.2 m wide.
float chart_parts() {
	return max(floor(float(textureSize(chart, 0).y) * 0.2 * chart_place.w + 0.5), 1.0);
}

vec4 light_at(vec2 p, float part) {
	vec2 at = clamp((p - chart_place.xy) * chart_place.zw, vec2(0.0), vec2(1.0));
	float parts = chart_parts(), line = 0.5 * parts / float(textureSize(chart, 0).y);
	return textureLod(chart, vec2(at.x, (clamp(at.y, line, 1.0 - line) + part) / parts), 0.0);
}

// Light that falls on a spot which looks towards w.
vec3 light_on(vec3 p, vec3 w) {
	vec4 here = light_at(p.xz + w.xz * 0.24, 0.0), more = light_at(p.xz + w.xz * 0.24, 1.0);
	float upright = 1.0 - w.y * w.y;
	// From the windows. Most of them reach from the height of a table to that of a door, those of a hall may lie high above the floor.
	float sill = 1.7, steep = 0.6;
	if (chart_parts() > 2.5) {
		vec4 above = light_at(p.xz + w.xz * 0.24, 2.0);
		float hall = above.b * 25.0;
		if (hall > 4.0) {
			here.r = mix(here.r, above.r, smoothstep(0.0, 1.0, p.y / (hall - 1.0)));
			sill = above.g * 12.0;
			steep = 1.3;
		}
	}
	vec3 way = vec3(more.r * 2.0 - 1.0, 0.0, 1.0 - more.g * 2.0);
	float lean = min(length(way), 1.0);
	vec3 towards = normalize(vec3(way.x, 0.0, way.z) / max(lean, 0.02) + vec3(0.0, clamp((sill - p.y) * 0.45, -steep + 0.1, steep), 0.0));
	float facing_it = max(dot(w, towards) * 0.8 + 0.2, 0.0);
	float day = here.r * here.r * 0.6;
	day /= 1.0 + 1.5 * day;  // a film gives way gently beside a window, it does not run into white
	vec3 light = skylight * day * mix(0.85, 0.12 + 1.35 * facing_it, lean);
	// Sun on floor and walls is thrown back into the whole room.
	light += sunshine * more.b * 0.25 * max(dot(way.xz / max(lean, 0.02), to_house(sunward.xz)), 0.0) * smoothstep(0.1, 0.4, lean) * mix(0.8, 1.0, 0.5 - w.y * 0.5);
	// Lamps shine down. Ceilings get only what comes back from below.
	float down = w.y > 0.0 ? mix(0.80, 1.0, w.y) : mix(0.80, 0.62, -w.y);
	down *= mix(1.0, 0.84 + 0.07 * clamp(p.y, 0.0, 3.0), upright);
	light += LAMP_COLOUR * lamplight * here.g * 2.0 * down;
	// Under and beside furniture.
	float over = more.a * 3.0;
	float below = w.y < -0.5 ? step(p.y, over + 0.1) : 1.0 - smoothstep(0.35 * over, over + 0.04, p.y);
	light *= 1.0 - here.b * 0.85 * below;
	return light * (1.0 - 0.22 * upright * exp(-max(p.y, 0.0) / 0.22));
}

// What a surface shows of the room in the direction r: lamps on the ceiling, windows, and walls in the light they get.
vec3 mirrored(vec3 p, vec3 r, float rough, bool level, float grain) {
	vec3 around = light_on(p + r * 1.2, vec3(0.0, 1.0, 0.0)) * 0.45;
	if (rough > 0.5) {
		return around * 0.6;
	}
	float sharp = smoothstep(0.55, 0.15, rough);
	// A floor is never quite a mirror: it draws every lamp out towards the eye, the more the flatter one looks.
	// Polished stone shows each of them by itself, small and bright.
	float polished = smoothstep(0.17, 0.12, rough);
	float spread = (0.02 + 2.2 * rough * rough) * mix(1.0, 0.15, polished), lamps = 0.0;
	// What stands on such a floor hides the lamps behind it and shows as a dim long shape.
	float hidden = 0.0;
	if (level && polished > 0.0) {
		float flat_way = max(length(r.xz), 0.05);
		for (int k = 0; k < 12; k++) {
			float away = 0.05 + 5.4 * pow((float(k) + grain) / 12.0, 1.6);
			float stands = light_at(p.xz + r.xz / flat_way * away, 1.0).a * 3.0 - p.y - r.y / flat_way * away;
			hidden = max(hidden, smoothstep(-0.1, 0.4, stands));
		}
		hidden *= polished;
	}
	for (int k = 0; k < 6; k++) {
		float t = (float(k) + grain) / 3.0 - 1.0;
		float rise = r.y + t * spread;
		float up = max(ceiling - p.y, 0.3) / max(rise, 0.02);
		float lamp = light_at(p.xz + r.xz * up, 0.0).a;
		lamps += (1.0 - t * t) * mix(lamp, smoothstep(0.55, 0.82, lamp), polished) * step(up, 40.0) * step(0.02, rise);
	}
	around = (around + LAMP_COLOUR * lamplight * mix(6.5, 22.0, polished) * sharp * lamps * 0.25) * (1.0 - 0.7 * hidden);
	// Near a window the chart is bright: go to where the ray has the height of one and see whether it is.
	float far = min(1.2 / max(r.y, 0.03), level ? 14.0 : 4.0);
	float window = 0.5 * (light_at(p.xz + r.xz * far, 0.0).r + light_at(p.xz + r.xz * far * (0.35 + 0.4 * grain), 0.0).r);
	// Only on the side from where the light comes. At the height of the eyes a window shows trees and houses, darker than the sky.
	vec2 way = light_at(p.xz, 1.0).rg * 2.0 - 1.0;
	float lean = min(length(way), 1.0);
	float aim = mix(0.4, max(dot(normalize(r.xz + 1e-4), vec2(way.x, -way.y) / max(lean, 0.02)), 0.0), lean);
	return around + skylight * smoothstep(0.35, 1.0, window) * aim * (level ? 1.1 : 0.55) * sharp * (1.0 - hidden);
}

void fragment() {
	int material = int(paint.a * 32.0);
	vec3 colour = paint.rgb * paint.rgb;
	vec3 n = normalize(facing);
	bool level = abs(n.y) > 0.7;
	vec2 along = level ? place.xz : vec2(abs(n.x) > abs(n.z) ? place.z : place.x, place.y);
	float height = place.y;
	float rough = 0.75, shine = 0.35, glow = 0.0, metal = 0.0;
	vec3 inner = vec3(0.0);  // light out of the pool of the reactor
	if (material == PAINT || material == BAND) {
		colour *= 0.97 + 0.05 * noise(along * 0.9);
		if (material == BAND) {
			float soft = max(fwidth(height), 0.001);
			float low = smoothstep(1.12 + soft, 1.12 - soft, height);
			colour = mix(colour, accent, low * 0.85);
			colour = mix(colour, accent * 0.45, smoothstep(0.03, 0.03 - soft, abs(height - 1.14)));
			colour = mix(colour, vec3(0.045), smoothstep(0.10 + soft, 0.10 - soft, height));
			rough = mix(rough, 0.45, low);
		} else if (!furniture && !level) {
			float soft = max(fwidth(height), 0.001);
			colour = mix(colour, vec3(0.10, 0.10, 0.10), smoothstep(0.08 + soft, 0.08 - soft, height));
		}
	} else if (material == WALL_TILES && colour.r > colour.b * 1.6) {  // brick in running bond
		vec2 brick = vec2(0.225, 0.070), q = along;
		float blur = max(max(fwidth(along.x), fwidth(along.y)), 1e-5);
		q.x += 0.5 * brick.x * mod(floor(q.y / brick.y), 2.0);
		colour *= mix(1.0, 0.66 + 0.68 * hash(floor(q / brick) + 5.0), smoothstep(0.10, 0.02, blur)) * (0.90 + 0.20 * noise(along * 0.6));
		colour = mix(colour, vec3(0.22, 0.20, 0.18), joints(q, brick, 0.009) * 0.75);
		rough = 0.8;
	} else if (material == WALL_TILES) {
		colour *= 0.96 + 0.08 * hash(floor(along / vec2(0.30, 0.20)) + 3.0);
		colour = mix(colour, vec3(0.30), joints(along, vec2(0.30, 0.20), 0.006) * 0.7);
		rough = 0.16;
	} else if (material == TERRAZZO) {
		float near = clamp(0.012 / max(max(fwidth(along.x), fwidth(along.y)), 1e-5), 0.0, 1.0);
		vec2 bent = along + 0.016 * vec2(noise(along * 95.0), noise(along * 95.0 + 31.0));  // chips are broken stone, not squares
		float chip = hash(bent * 110.0), other = hash(bent * 55.0 + 9.0);
		vec3 stones = colour * (chip > 0.80 ? 1.35 : chip < 0.16 ? 0.52 : 1.0) * (other > 0.9 ? vec3(0.80, 0.62, 0.52) : vec3(1.0));
		colour = mix(colour, stones, near * 0.8);
		colour *= 0.93 + 0.10 * noise(along * 0.5);
		rough = 0.24;
		if (!furniture) {
			// Dark mica and pale quartz in the polished aggregate. Fade the finer grains first.
			float mica = hash(bent * 220.0 + 7.0);
			colour *= mix(1.0, 0.70 + 0.60 * mica, near * near);
			colour *= mix(1.0, 0.82 + 0.36 * chip, near);
			float seam = joints(along, vec2(1.2), 0.004);
			colour *= 1.0 - 0.38 * seam;
			rough = 0.085 + 0.045 * noise(along * 0.63) + 0.12 * seam;
			shine = 0.48 * mix(1.0, 0.45 + 1.1 * mica, near);  // not every grain takes the same polish
		}
	} else if (material == TILES || material == TILES_WARM) {
		float size = material == TILES ? 0.60 : 0.45;
		colour *= 0.93 + 0.10 * hash(floor(along / size)) + 0.04 * noise(along * 5.0);
		colour = mix(colour, colour * 0.45, joints(along, vec2(size), 0.005) * 0.8);
		rough = 0.20;
	} else if (material == VINYL && colour.r > colour.b * 1.3) {  // beige tiles of 30 cm: nearly plain, fine chips in them, grey and dull where many walk
		float blur = max(max(fwidth(along.x), fwidth(along.y)), 1e-5), close = smoothstep(0.012, 0.003, blur);
		float worn = smoothstep(0.36, 0.68, 0.65 * noise(along * 0.55) + 0.35 * noise(along * 1.7));
		colour *= 0.985 + 0.03 * hash(floor(along / 0.305) + 3.0);
		colour *= mix(1.0, 0.91 + 0.15 * noise(along * 145.0) + 0.05 * noise(along * 31.0), close);
		colour = mix(colour, vec3(dot(colour, vec3(0.3, 0.5, 0.2)) * 0.86), worn * 0.4);
		colour = mix(colour, colour * 0.6, joints(along, vec2(0.305), 0.003) * 0.5 * smoothstep(0.02, 0.006, blur));
		rough = mix(0.15, 0.33, worn);
	} else if (material == VINYL) {
		float speck = hash(along * 60.0);
		float near = clamp(0.015 / max(max(fwidth(along.x), fwidth(along.y)), 1e-5), 0.0, 1.0);
		colour *= mix(1.0, 0.90 + 0.18 * speck, near);
		colour = mix(colour, colour * 0.7, joints(along, vec2(0.60), 0.003) * 0.5);
		rough = 0.42;
	} else if (material == CARPET) {
		float size = furniture ? 0.0013 : 0.0040;  // a thread, a loop
		float blur = max(max(fwidth(along.x), fwidth(along.y)), 1e-6);
		colour *= mix(1.0, 0.74 + 0.52 * hash(along / size), smoothstep(1.6, 0.5, blur / size));
		if (furniture) {
			colour *= 0.95 + 0.10 * noise(along * vec2(7.0, 11.0));
		} else {
			colour *= mix(1.0, 0.88 + 0.24 * noise(along * 55.0), smoothstep(0.02, 0.005, blur));
			colour *= 0.92 + 0.14 * hash(floor(along / 0.5) + 7.0);
		}
		rough = 0.95;
		shine = 0.1;
	} else if (material == WOOD || material == TIMBER) {
		vec2 board = material == WOOD ? vec2(0.09, 1.1) : vec2(0.60, 2.4);
		vec2 q = level ? along.yx : along;
		if (furniture && !level) {
			q = along;
		}
		vec2 cell = q / board;
		cell.y += hash(vec2(floor(cell.x), 5.0));
		float grain = noise(q * vec2(90.0, 4.0)) * 0.5 + noise(q * vec2(240.0, 9.0)) * 0.5;
		float near = clamp(0.010 / max(max(fwidth(q.x), fwidth(q.y)), 1e-5), 0.0, 1.0);
		colour *= mix(1.0, 0.80 + 0.40 * grain, near);
		if (!furniture) {
			colour *= 0.86 + 0.26 * hash(floor(cell));
			colour = mix(colour, colour * 0.35, joints(vec2(cell.x * board.x, cell.y * board.y), board, 0.003) * 0.6);
		}
		rough = material == WOOD ? 0.27 : 0.45;
	} else if (material == EPOXY) {
		colour *= 0.94 + 0.10 * noise(along * 0.8);
		rough = 0.18;
	} else if (material == CONCRETE) {
		// Trowelled by hand: a cloudiness without a direction, fine grain, joints that were cut after the pouring, now and then a stain.
		float blur = max(max(fwidth(along.x), fwidth(along.y)), 1e-5), cloud = 0.0, size = 0.55;
		vec2 q = along;
		for (int k = 0; k < 4; k++) {
			q = vec2(0.8 * q.x - 0.6 * q.y, 0.6 * q.x + 0.8 * q.y) + 17.3;
			cloud += size * (noise(q * (1.1 * pow(2.3, float(k)))) - 0.5);
			size *= 0.62;
		}
		colour *= 1.0 + 0.16 * cloud;
		colour *= mix(1.0, 0.86 + 0.28 * hash(along / 0.0016), smoothstep(1.6, 0.5, blur / 0.0016)) * mix(1.0, 0.92 + 0.16 * noise(along / 0.006), smoothstep(1.2, 0.4, blur / 0.006));
		if (level && !furniture) {
			vec2 field = floor(along / 2.7), at = along - (field + 0.25 + 0.5 * vec2(hash(field + 3.0), hash(field + 8.0))) * 2.7;
			float spill = length(at) + 0.12 * (noise(along * 6.0) - 0.5) + 0.05 * (noise(along * 19.0) - 0.5), wide = 0.10 + 0.22 * hash(field + 13.0);
			colour *= 1.0 - step(0.72, hash(field + 21.0)) * (0.07 * smoothstep(wide, wide - 0.05, spill) + 0.06 * smoothstep(0.02, 0.0, abs(spill - wide + 0.02)));
			colour = mix(colour, colour * 0.42, joints(along, vec2(3.6), 0.005) * 0.8);
		}
		rough = 0.62 + 0.10 * cloud;
	} else if (material == GRID) {
		vec2 cell = along / 0.60;
		float near = clamp(0.012 / max(max(fwidth(along.x), fwidth(along.y)), 1e-5), 0.0, 1.0);
		colour *= mix(1.0, 0.90 + 0.12 * step(0.25, hash(along * 70.0)), near) * (0.97 + 0.05 * hash(floor(cell)));
		colour = mix(colour, vec3(0.42), joints(along, vec2(0.60), 0.020) * 0.8);
		rough = 0.95;
		shine = 0.1;
	} else if (material == PANEL) {
		colour = mix(colour, colour * 0.55, joints(along, vec2(0.25, 60.0), 0.006) * 0.7);
		rough = 0.4;
	} else if (material == METAL) {
		rough = 0.38;
		metal = 0.35;
	} else if (material == LAMP) {
		glow = 1.0;
	} else if (material == ACOUSTIC) {
		colour = mix(colour, colour * 0.35, joints(along, vec2(0.12, 60.0), 0.030) * 0.8);
	} else if (material == WATER) {
		vec3 eye = vec3(to_house(CAMERA_POSITION_WORLD.xz - home.xy), CAMERA_POSITION_WORLD.y - base).xzy;
		vec2 wave = vec2(0.0);
		for (int k = 0; k < 5; k++) {
			float turn = float(k) * 2.4 + 0.7, long = 2.2 + 1.9 * float(k);
			vec2 way = vec2(cos(turn), sin(turn));
			wave += way * cos(dot(place.xz, way) * long + TIME * sqrt(9.8 * long) * 0.8 + 3.0 * noise(place.xz * 0.35 + float(k))) * 0.011;
		}
		vec3 up = normalize(vec3(wave.x, 1.0, wave.y) * (paint.b < 0.004 ? vec3(0.3, 1.0, 0.3) : vec3(1.0))), ray = refract(normalize(spot - eye), up, 0.75);
		float path = 1.45 / max(-ray.y, 0.3), wide = paint.b * 25.5;
		vec2 shift = ray.xz * path, q = place.xz + shift, over = normalize(across.xz + vec2(1e-5));
		float lane = paint.r * wide + dot(shift, over);
		vec2 tile = vec2(dot(q, over), dot(q, vec2(-over.y, over.x)));
		colour = vec3(0.07, 0.38, 0.46) * (0.94 + 0.10 * hash(floor(tile / 0.20)));
		colour = mix(colour, vec3(0.05, 0.22, 0.27), joints(tile, vec2(0.20), 0.010) * 0.5);
		float line = abs(fract(lane / 2.3) - 0.5) * 2.3, blur = max(fwidth(lane), 1e-4);
		colour = mix(colour, vec3(0.015, 0.05, 0.13), smoothstep(0.125 + blur, 0.125 - blur, line) * step(0.04, paint.g) * step(paint.g, 0.96) * step(0.0, lane) * step(lane, wide));
		float net = abs(noise(q * 2.6 + wave * 40.0 + TIME * 0.25) - 0.5) * abs(noise(q * 3.4 - TIME * 0.21) - 0.5);  // where the waves gather the light
		colour *= 0.78 + 0.55 * exp(-net * 60.0);
		colour *= exp(-path * vec3(0.42, 0.055, 0.040));
		if (paint.b < 0.004) {
			colour = reactor(vec2(paint.r - 0.5, paint.g * 3.2) * length(across.xz) * 20.0, vec3(dot(ray.xz, over), dot(ray.xz, vec2(-over.y, over.x)), ray.y), length(across.xz) * 20.0, inner);
		}
		vec2 lean = vec2(home.z * up.x + home.w * up.z, -home.w * up.x + home.z * up.z);
		NORMAL = normalize((VIEW_MATRIX * vec4(lean.x, up.y, lean.y, 0.0)).xyz);
		rough = 0.05;
		shine = 0.5;
	} else if (material == GLOSS) {
		rough = 0.20;
	} else if (material == MIRROR) {
		rough = 0.03;
		metal = 1.0;
	} else if (material == STONE) {
		colour *= 0.86 + 0.24 * noise(along * 3.0);
		if (level && !furniture) {  // slabs, dark ones with light joints
			vec2 q = along;
			q.y += 0.6 * mod(floor(q.x / 0.6), 2.0);
			colour *= 0.88 + 0.22 * hash(floor(q / vec2(0.6, 1.2)) + 2.0);
			colour = mix(colour, vec3(0.20), joints(q, vec2(0.6, 1.2), 0.008) * 0.8);
		}
		rough = 0.25;
	} else if (material == PLANKS) {  // strips of carpet in greys, some of them dark
		vec2 cell = along / vec2(0.25, 1.0);
		cell.y += hash(vec2(floor(cell.x), 3.0));
		float tone = hash(floor(cell) + 11.0);
		float blur = max(max(fwidth(along.x), fwidth(along.y)), 1e-6);
		colour *= tone > 0.82 ? 0.45 : 0.80 + 0.45 * tone;
		colour *= mix(1.0, 0.86 + 0.28 * hash(vec2(along.x / 0.012, floor(cell.y))), smoothstep(0.012, 0.004, blur));
		colour *= mix(1.0, 0.76 + 0.48 * hash(along / 0.0040), smoothstep(1.6, 0.5, blur / 0.0040));
		rough = 0.95;
		shine = 0.1;
	} else if (material == SLATS) {  // timber on edge below a black void
		vec2 cell = along / vec2(0.10, 2.4);
		float grain = noise(along * vec2(90.0, 4.0));
		colour *= (0.80 + 0.35 * hash(vec2(floor(cell.x), 2.0))) * (0.85 + 0.30 * grain);
		colour = mix(colour, vec3(0.004), joints(along, vec2(0.10, 60.0), 0.045));
		rough = 0.5;
	} else if (material == PRINT) {  // paper, something glossy, or a screen
		vec4 step_ = vec4(dFdx(edge), dFdy(edge)), way = vec4(dFdx(paint.rg), dFdy(paint.rg));
		vec2 rim = clamp(0.75 * (abs(step_.xy) + abs(step_.zw)), vec2(0.0), vec2(0.5));
		vec2 across_ = vec2(abs(step_.x) > abs(step_.z) ? way.x / step_.x : way.z / (step_.z + 1e-9), abs(step_.y) > abs(step_.w) ? way.y / step_.y : way.w / (step_.w + 1e-9));
		colour = textureGrad(prints, paint.rg + (clamp(edge, rim, 1.0 - rim) - edge) * across_, way.xy, way.zw).rgb;  // a pixel on the edge would show half of the neighbour on the sheet
		rough = paint.b > 0.25 ? 0.22 : 0.8;
		if (paint.b > 0.75) {
			EMISSION = colour * lamplight * 1.1;
			colour = vec3(0.012);
		}
	}
	if (material == CLOTH) {  // blinds and curtains: some of the day comes through
		float blur = max(max(fwidth(along.x), fwidth(along.y)), 1e-6);
		colour *= mix(1.0, 0.80 + 0.40 * hash(along / 0.0011), smoothstep(1.6, 0.5, blur / 0.0011)) * (0.96 + 0.08 * noise(along * vec2(9.0, 0.8)));
		EMISSION = colour * skylight * 0.22;
		rough = 0.95;
		shine = 0.05;
		if (!furniture && n.y < -0.7) {  // a roof of glass: the sky between dark louvres
			float blade = joints(along, vec2(60.0, 1.0), 0.38), bar = joints(along, vec2(3.0, 60.0), 0.22);
			colour = mix(vec3(0.02), vec3(0.16), max(blade, bar));
			EMISSION = skylight * 0.6 * (1.0 - blade) * (1.0 - bar);
			if (paint.r > 0.95) {  // skylights: white vaults side by side, each lit by its own window
				float beam = joints(along, vec2(8.0, 1000.0), 0.4);
				colour = vec3(0.7);
				EMISSION = skylight * mix(mix(0.22, 0.42, fract(along.x / 8.0)), 0.05, beam);
			}
		}
	}
	ALBEDO = clamp(colour, 0.0, 0.95);
	ROUGHNESS = rough;
	SPECULAR = shine;
	METALLIC = metal;
	IRRADIANCE = vec4(light_on(spot, normalize(front)), 1.0);
	vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, NORMAL), 0.0)).xyz;
	RADIANCE = vec4(mirrored(spot, normalize(vec3(to_house(r.xz), r.y).xzy), rough, front.y > 0.7,
			fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))))), 1.0);
	if (material == MIRROR) {  // the light on what stands a few steps away from it
		vec3 back = normalize(vec3(to_house(r.xz), r.y).xzy);
		RADIANCE.rgb = light_on(spot + back * 3.5, -back) * 0.42;
	}
	EMISSION += glow * colour * lamplight * mix(14.0, 28.0, smoothstep(2.0, 2.3, colour.r + colour.g + colour.b)) + inner * lamplight;
	polish = SPECULAR;
}
