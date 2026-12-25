// What plants on the ground look like from place to place. Shared by the ground and by what grows on it, so that both have the same colour.

global uniform sampler2D land_fields : repeat_enable, filter_linear_mipmap_anisotropic;  // see pack_fields() in materials.py
global uniform sampler2D land_borders : filter_linear, repeat_disable;  // see borders() in walks.py
global uniform vec2 land_borders_middle;
global uniform float land_borders_half;  // metres from the middle of that map to its edge, 0 without one

// Metres into what is laid on the ground (x) and into houses (y), from -4 for far outside to 4.
vec2 land_border(vec2 spot) {
	spot -= land_borders_middle;
	if (max(abs(spot.x), abs(spot.y)) >= land_borders_half - 1.0) {
		return vec2(-4.0);
	}
	vec2 at = spot / (2.0 * land_borders_half) + 0.5 + 0.5 / vec2(textureSize(land_borders, 0));
	return textureLod(land_borders, at, 0.0).rg * 8.0 - 4.0;
}

// Dry and pale on ridges and steep sunny ground, dark and lush in hollows, in patches of all sizes. On average it leaves the colour alone.
vec3 land_mood(vec4 patches, vec4 wide, vec3 up, float ridge) {
	float dry = wide.r * 0.45 + patches.g * 0.35 + patches.a * 0.20 + clamp(ridge * 0.35, -0.25, 0.25) + (1.0 - up.y) * 0.25;
	return mix(vec3(0.66, 0.84, 0.72), vec3(1.42, 1.18, 1.02), smoothstep(0.15, 0.90, dry));
}

// Where the fields of the land are read once more for a lawn, every 3.7 metres.
vec2 land_close(vec2 spot) {
	return vec2(spot.x * 0.6 - spot.y * 0.8, spot.y * 0.6 + spot.x * 0.8) / 3.7;
}

global uniform float winter;  // 1 in January, 0 in July

// A lawn is cut everywhere alike, but every step another kind of grass has the upper hand, dark leaves of weeds sit between them,
// thin places dry to straw, and every tuft throws a little shade. Patches a few metres wide are thick and dark or short and pale.
// Without that it looks like cloth. fine: the fields every nine metres, close: see land_close().
vec3 land_even(vec3 mood, vec4 patches, vec4 fine, vec4 close) {
	vec3 grown = mix(vec3(0.69, 0.76, 0.67), vec3(1.24, 1.25, 0.97), smoothstep(0.15, 0.85, patches.b * 0.4 + patches.r * 0.3 + fine.g * 0.3));
	float weeds = smoothstep(0.48, 0.68, fine.g * 0.40 + close.r * 0.35 + fine.a * 0.25);
	float dry = smoothstep(0.52, 0.82, fine.r * 0.45 + close.g * 0.35 + fine.a * 0.20);
	vec3 kind = mix(vec3(0.77, 0.91, 0.87), vec3(1.24, 1.09, 0.93), smoothstep(0.22, 0.78, fine.a * 0.6 + fine.g * 0.4));
	return grown * mix(vec3(1.0), mood, 0.5) * mix(vec3(1.0), vec3(1.14, 0.97, 0.90), smoothstep(0.6, 1.0, winter)) * kind * mix(vec3(1.0), vec3(0.62, 0.74, 0.60), weeds) * mix(vec3(1.0), vec3(1.52, 1.30, 1.28), dry) * mix(0.68, 1.40, smoothstep(0.10, 0.90, close.a));
}

// Where a lawn wears thin and the soil shows: in the shade of trees and walls, and in spots here and there. sky: see sky_share().
float land_bare(vec4 patches, vec4 fine, float sky) {
	float cold = smoothstep(0.6, 1.0, winter) * smoothstep(0.25, 0.80, patches.g * 0.4 + patches.a * 0.3 + fine.b * 0.3);  // in winter it turns in patches
	return max(smoothstep(0.76, 0.20, sky + (fine.r - 0.5) * 0.40) * 0.9, max(smoothstep(0.60, 0.88, patches.g * 0.5 + fine.a * 0.5) * 0.5, cold * 0.6));
}

const vec3 STRAW = vec3(0.112, 0.092, 0.064);  // dead grass

// Grass starves clump by clump. Green islands a hand wide are left between the straw. bare: see land_bare(), close: see land_close(). Returns the share of straw.
float land_straw(float bare, vec4 close) {
	return smoothstep(-0.12, 0.12, bare * 1.1 - 0.12 - close.a * 0.7 - close.r * 0.3);
}

// The tracks of the mower, 1.2 m wide, there and back, -1 to 1. They fade where the last cut is long ago.
float land_swath(vec2 spot, vec4 patches) {
	float at = (spot.x * 0.83 + spot.y * 0.56 + 1.1 * patches.r) / 1.2;
	return clamp(sin(at * PI) * 2.2, -1.0, 1.0) * smoothstep(0.30, 0.70, patches.b);
}

// Blades shine one by one. As a whole they are no sheet that mirrors a low sun, least of all when one looks against it.
float land_shine(vec3 from_eye, vec3 sun) {
	return smoothstep(0.0, 0.6, sun.y) * (1.0 - 0.92 * smoothstep(-0.1, 0.7, dot(from_eye, sun)));
}

// How high a place lies in the pile of beds, in metres. They are slightly tilted and bent.
float land_bed_level(vec3 spot) {
	float x = spot.x, y = -spot.z;
	return spot.y + 0.20 * x + 0.12 * y + 9.0 * sin(0.011 * x + 1.7 * sin(0.007 * y)) + 6.0 * sin(0.017 * y + 1.5 * sin(0.009 * x));
}

uniform float leaves_of_rock = 0.0;  // metres from one bed to the next where the rock is slate or lies in other thin beds, else 0

// Such rock is a pile of plates. Each has its own tone, a worn upper edge and a dark gap below. Returns the tone and leans the small faces.
// foot: metres that a pixel covers. rough: height of the picture of the rock, which breaks the edges.
float land_split(vec3 spot, vec3 up, float foot, float rough, vec4 fine, inout vec3 lean) {
	float tone = 1.0;
	if (leaves_of_rock > 0.0) {
		float at = land_bed_level(spot) / leaves_of_rock + (rough - 0.5) * 0.7 + (fine.r - 0.5) * 1.6;
		at += 0.7 * sin(0.43 * at) + 0.4 * sin(0.97 * at + 2.0) + 2.4 * sin(0.11 * at + 1.0);  // thick beds and thin ones, or they would look like a net
		for (int i = 0; i < 2; i++) {
			float size = i == 0 ? 4.3 : 1.0, level = at / size, number = floor(level), part = level - number;
			float clear = smoothstep(0.45, 0.12, foot / (leaves_of_rock * size)) * smoothstep(0.97, 0.80, up.y);
			float along = abs(fract(number * 0.7549 + fine.g * 1.5 + fine.r) - 0.5) * 2.0;
			float gap = smoothstep(0.22, 0.04, part) * smoothstep(0.45, 0.75, along);  // each is open for some metres only
			tone *= mix(1.0, (0.78 + 0.44 * fract(sin(number * 12.9898) * 437.585)) * (1.0 - 0.6 * gap), clear);
			lean += vec3(0.20, 1.0, -0.12) * (smoothstep(0.70, 1.0, part) * 0.45 - gap * 0.5) * clear;
		}
	}
	return tone;
}

// Beds of harder and softer rock, -1 to 1, slightly tilted and bent. The same as beds() in terrain.py, which makes ledges of them.
float land_beds(vec3 spot) {
	float at = land_bed_level(spot);
	return tanh(1.3 * sin(0.19 * at) + sin(0.47 * at + 1.3) + 0.7 * sin(0.83 * at + 2.1));
}

// Leaves of dwarf bamboo in the sun are pale as straw. The satellite looks down into the shade between them as well and tells less.
const vec3 CANE_LEAF = vec3(2.60, 2.05, 2.25);

// A slope of it is all of one plant: whatever the maps tell of the ground below, it is only a little lighter here and darker there. grass: colour of a meadow.
vec3 land_cane_colour(vec3 here, vec3 grass) {
	return grass * mix(1.0, dot(here, vec3(0.3333)) / max(dot(grass, vec3(0.3333)), 1e-3), 0.45);
}

// How much of the green on rock is left high above the last trees, where wind and frost keep it bare. bamboo_from: see ground_cover.gd.
float land_sheltered(float height, float bamboo_from) {
	return 1.0 - 0.8 * smoothstep(bamboo_from + 800.0, bamboo_from + 1400.0, height);
}

// Above the last trees wind, frost and strong sun make the green dark and brown.
vec3 land_alpine(float height, float bamboo_from) {
	return mix(vec3(1.0), vec3(0.62, 0.50, 0.62), smoothstep(bamboo_from + 800.0, bamboo_from + 1400.0, height));
}

// What water and plants do to a wall: rain stains it, plants sit where it has steps. Returns how much is grown over.
// air: the picture of a cliff from the air. height: of the picture of the rock. level: 0 upright, 1 flat. bed: see land_beds().
float land_wall(inout vec3 colour, vec4 air, vec3 plants, float height, vec4 fine, vec4 patches, float level, float bed, float cushions) {
	// fine is the same all the way down a wall, so the cushions hang from the ledges in strips.
	float grown = smoothstep(0.45, 0.72, (1.0 - air.a) * 0.55 + (fine.r - 0.5) * 0.65 + (fine.g - 0.5) * 0.25 + (height - 0.5) * 0.25 + level * 0.45 - bed * 0.10) * cushions;
	colour *= mix(0.62, 1.25, smoothstep(0.1, 0.5, dot(air.rgb, vec3(0.333)))) * (1.0 - 0.35 * smoothstep(0.5, 0.8, patches.g)) * (1.0 + 0.16 * bed);
	colour = mix(colour, plants * min(air.rgb / 0.30, vec3(1.1)) * (0.7 + 0.6 * fine.a), grown);
	return grown;
}

// Animals and creeping soil leave steps along a slope, one above the other. Returns which way their faces look.
vec3 land_steps(vec3 spot, vec3 up, vec4 patches, float foot) {
	float amount = smoothstep(0.93, 0.85, up.y) * smoothstep(0.62, 0.72, up.y) * smoothstep(0.35, 0.65, patches.g) * smoothstep(0.30, 0.10, foot);
	float at = spot.y / 0.62 + (patches.r + patches.a * 0.25) * 5.0;
	return vec3(up.x, 0.0, up.z) * cos(at * TAU) * amount * 1.1;
}
