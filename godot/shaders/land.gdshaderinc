// Reads the ground of Terrain3D: its height, slope, materials and colour at any place.
// The names of the uniforms are those that ground_cover.gd fills in.

#include "ground_look.gdshaderinc"

global uniform vec3 viewer;
global uniform vec3 wind;
uniform float _vertex_spacing = 2.0;
uniform float _region_size = 1024.0;
uniform int _region_map[1024];
uniform highp sampler2DArray _height_maps : filter_nearest, repeat_disable;
uniform highp sampler2DArray _control_maps : filter_nearest, repeat_disable;
uniform highp sampler2DArray _color_maps : source_color, filter_nearest, repeat_disable;
uniform float bamboo_from = 1e9;  // metres above the sea where dwarf bamboo takes the place of grass
uniform float ferns_until = 1e9;  // metres above the sea where the woods end
uniform vec4 grows[16];  // per material: height in metres, share of the places taken, leaf litter or ferns, stones
uniform vec4 paint[16];  // per material: colour of the ground
uniform vec4 growth[16];  // per material: colour of the grass on it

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

ivec3 land_cell(vec2 cell) {
	ivec2 region = ivec2(floor(cell / _region_size)) + 16;
	if (uint(region.x | region.y) >= 32u) {
		return ivec3(0, 0, -1);
	}
	return ivec3(ivec2(mod(cell, _region_size)), _region_map[region.y * 32 + region.x] - 1);
}

float land_height(vec2 cell) {
	ivec3 at = land_cell(cell);
	return at.z < 0 ? -1e5 : texelFetch(_height_maps, at, 0).r;
}

// Height in w, upward direction in xyz. Follows the same two triangles per cell as the solid ground.
vec4 land_surface(vec2 spot) {
	vec2 cell = floor(spot / _vertex_spacing), part = fract(spot / _vertex_spacing);
	float a = land_height(cell), b = land_height(cell + vec2(1, 0)), c = land_height(cell + vec2(0, 1)), d = land_height(cell + vec2(1, 1));
	float level = mix(mix(a, b, part.x), mix(c, d, part.x), part.y);
	vec3 up = normalize(vec3(mix(a - b, c - d, part.y), _vertex_spacing, mix(a - c, b - d, part.x)));
	return vec4(up, min(min(a, b), min(c, d)) < -9e4 ? -1e5 : level);
}

bool land_mown(int material) {
	return material < 16 && grows[material].y > 0.99 && grows[material].x < 0.10;
}

// The material at a place where something can grow, else -1. Where two meet, chance decides by their shares.
int land_material(vec2 spot, float chance) {
	vec2 border = land_border(spot);
	if (max(border.x, border.y) > -0.04) {
		return -1;
	}
	ivec3 at = land_cell(round(spot / _vertex_spacing));
	if (at.z < 0 || texelFetch(_color_maps, at, 0).a < 0.01) {  // that is the bottom of a lake or river
		return -1;
	}
	uint code = floatBitsToUint(texelFetch(_control_maps, at, 0).r);
	float blend = float(code >> 14u & 0xFFu) / 255.0;
	uint base = code >> 27u & 0x1Fu, other = code >> 22u & 0x1Fu;
	// The mower also cuts what is wild between the grass of a lawn.
	return int(chance < blend && !(land_mown(int(base)) && grows[other].x > 0.10) ? other : base);
}

// Whether dwarf bamboo grows here instead of grass. Its edges wind with patchy, 0 to 1.
bool land_cane(vec2 spot, int material, float patchy) {
	float kept = grows[material].x;
	float above = land_height(round(spot / _vertex_spacing)) - bamboo_from - 300.0 * (patchy - 0.5);
	return bamboo_from < 1e5 && kept > 0.12 && kept < 0.5 && above > 0.0 && above < 1200.0;  // up to the last trees
}

// How high it stands, in metres.
float land_cane_height(vec2 spot) {
	return 0.30 + 0.40 * noise(spot / 13.0);
}

// The share of places with grass. A meadow is only thicker here and there; where little grows, it grows together and leaves bare soil between.
float land_crowd(vec2 spot, float usual, float patchy) {
	return usual * (usual < 0.3 ? 4.5 * smoothstep(0.54, 0.68, noise(spot / 1.9 + 17.0) * 0.55 + noise(spot / 0.6) * 0.20 + patchy * 0.25) : 0.55 + 0.9 * patchy);
}

// The strongest material alone, for plants too tall to stand wherever a little of their ground is mixed into a lawn.
int land_wild(vec2 spot) {
	return land_material(spot, 1.0);
}

// Whether someone mows a lawn close by. Gardeners leave no thickets there.
bool land_tended(vec2 spot) {
	for (int i = 0; i < 4; i++) {
		ivec3 at = land_cell(round((spot + (vec2(ivec2(i & 1, i >> 1)) - 0.5) * 14.0) / _vertex_spacing));
		if (at.z >= 0 && land_mown(int(floatBitsToUint(texelFetch(_control_maps, at, 0).r) >> 27u))) {
			return true;
		}
	}
	return false;
}

// Beside paths, roads and walls feet and gardeners keep the tall plants down. 0 at the edge, 1 from two metres on.
float land_trodden(vec2 spot) {
	vec2 border = land_border(spot);
	return smoothstep(-0.7, -2.2, max(border.x, border.y) + 1.2 * (noise(spot / 1.4) - 0.5));
}

// How much higher the grass stands where no mower reaches it: along kerbs and walls. In metres.
float land_unmown(vec2 spot) {
	vec2 border = land_border(spot);
	return 0.17 * smoothstep(-0.42, -0.08, max(border.x, border.y)) * smoothstep(0.30, 0.75, noise(spot / 0.9) * 0.6 + noise(spot / 6.0) * 0.4);
}

// How the colour of a place differs from that of its material. Alpha: half for dry, 1 for soaked ground halved again, see dampness() in ground.py.
vec4 land_tint(vec2 spot) {
	ivec3 at = land_cell(round(spot / _vertex_spacing));
	return at.z < 0 ? vec4(1.0, 1.0, 1.0, 0.502) : texelFetch(_color_maps, at, 0);
}

vec3 land_colour(vec2 spot, int material) {
	return paint[material].rgb * land_tint(spot).rgb;
}

// The colour of what grows at a place, on meadows the same as that of the ground below.
vec3 land_growth(vec2 spot, int material, vec3 up) {
	vec4 patches = textureLod(land_fields, spot / 41.0, 0.0);
	vec4 wide = textureLod(land_fields, vec2(spot.x * 0.8 - spot.y * 0.6, spot.y * 0.8 + spot.x * 0.6) / 530.0, 0.0);
	vec3 mood = land_mood(patches, wide, up, 0.0);
	if (land_mown(material)) {
		// A tuft has one colour, that of the lawn within a hand's breadth. That of a single point would make a scrap of paper of it.
		mood = land_even(mood, patches, textureLod(land_fields, spot / 9.0, 4.0), textureLod(land_fields, land_close(spot), 6.0)) * (1.0 + 0.06 * land_swath(spot, patches));
	}
	return growth[material].rgb * land_tint(spot).rgb * mood * (bamboo_from < 1e5 ? land_alpine(land_height(round(spot / _vertex_spacing)), bamboo_from) : vec3(1.0));
}

// Evenly spread places in a patch. The first few are spread as evenly as all of them.
vec2 land_place(vec2 corner, float number, float side) {
	vec2 start = vec2(hash(corner + 3.0), hash(corner.yx + 11.0));
	return corner + fract(start + number * vec2(0.7548776662, 0.5698402910)) * side;
}
