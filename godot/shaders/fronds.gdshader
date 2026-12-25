shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
// Ferns, wild ginger, elephant ears and young trees in woods, near the eye: every leaf is a strip that bends. Further away undergrowth.gdshader has pictures of them.
// VERTEX: across the leaf (-0.5 to 0.5), along it (0 to 1), number of the leaf. UV2.x: number of the plant.

#include "land.gdshaderinc"
#include "shade.gdshaderinc"

uniform sampler2DArray pictures : source_color, filter_linear_mipmap_anisotropic, repeat_disable;  // see fronds() and ears() in worldgen/turf.py
uniform vec4 herbs[32];  // two per material, see undergrowth.gdshader; -1 stands for these plants
uniform float side = 16.0;
uniform float plants = 320.0;
uniform float reach = 26.0;
uniform float warm_below = -1e9;  // metres above the sea: higher up only ferns grow

// Sword fern, broad fern, ginger, elephant ear, a tree of the first or second year.
const vec4 SHAPE[5] = vec4[5](vec4(0.58, 0.125, 9.0, 0.0), vec4(0.80, 0.25, 7.0, 0.0), vec4(0.46, 0.125, 9.0, 0.0), vec4(0.95, 0.5, 5.0, 0.45), vec4(0.15, 0.40, 9.0, 0.0));  // length, width of the picture, leaves, stem
const vec4 POSE[5] = vec4[5](vec4(0.25, 0.80, 1.05, 0.0), vec4(0.45, 0.55, 0.85, 0.0), vec4(0.45, 0.45, 1.00, 0.0), vec4(0.10, 0.45, 0.45, 1.20), vec4(0.85, 0.55, 0.60, 0.0));  // angle from upright, how much that differs, bend, kink after the stem
const vec3 WINDOW[5] = vec3[5](vec3(14.0, 0.25, 0.25), vec3(14.0, 0.5, 0.5), vec3(14.0, 0.0, 0.25), vec3(15.0, 0.0, 1.0), vec3(14.0, 0.0, 0.25));  // layer, top and height in it

varying flat float layer;
varying flat vec3 bright;
varying vec2 part;
varying vec3 facing;
varying float low;

void vertex() {
	float number = UV2.x, leaf = VERTEX.z, x = VERTEX.x, t = VERTEX.y;
	vec2 spot = land_place(MODEL_MATRIX[3].xz + 0.5, number, side);
	float dice = hash(spot * 97.0), more = hash(spot.yx * 131.0), own = hash(spot * 61.0 + leaf * 7.0);
	float size = smoothstep(reach, reach * 0.75, distance(spot, viewer.xz));
	int material = size > 0.0 ? land_wild(spot) : -1;
	vec4 land = vec4(0.0, 1.0, 0.0, -1e5);
	bool young = false;  // these stand alone, the others in colonies
	if (material >= 0 && material < 16) {
		for (int i = 0; i < 2; i++) {
			vec4 herb = herbs[material * 2 + i];
			vec2 shift = spot + float(i) * 171.0 + herb.x * 37.0;
			float colony = noise(shift / max(herb.w, 1.0)) * 0.7 + noise(shift / 2.3) * 0.3;
			float chance = hash(spot.yx * 53.0), trodden = herb.x < 0.0 ? land_trodden(spot) : 0.0;
			if (herb.y * smoothstep(0.52, 0.68, colony) * trodden * 2.0 > chance) {
				land = land_surface(spot);
			} else if (herb.y * trodden * 0.12 > 1.0 - chance) {
				young = true;
				land = land_surface(spot);
			}
		}
	}
	if (land.w < -9e4 || land.y < 0.55 || land.w > ferns_until + 300.0 * (more - 0.8)) {
		VERTEX = vec3(0.0, -1e5, 0.0);
	} else {
		float choice = noise(spot / 6.0 + 90.0) * 0.75 + dice * 0.25;
		int kind = young ? 4 : land.w > warm_below + 300.0 * (dice - 0.5) ? 1 : choice < 0.42 ? 0 : choice < 0.52 ? 1 : choice < 0.64 ? 2 : 3;
		vec4 shape = SHAPE[kind], pose = POSE[kind];
		size *= mix(0.55, 1.15, more);
		float turn = dice * TAU + (kind == 2 ? leaf * 3.1416 + (own - 0.5) * 0.9 : leaf * 2.4 + (own - 0.5) * 0.7);
		vec3 out_ = vec3(cos(turn), 0.0, sin(turn)), across = vec3(-out_.z, 0.0, out_.x);
		float wide = shape.x * shape.y * size * (0.75 + 0.4 * own), long_ = shape.x * size * (0.70 + 0.45 * hash(spot * 71.0 + leaf));
		float start = pose.x + pose.y * own, bend = pose.z * (0.7 + 0.6 * hash(spot * 41.0 + leaf)), stem = shape.w;
		float beyond = max(t - stem, 0.0), curve = bend / (1.0 - stem), angle = t > stem || stem == 0.0 ? start + pose.w : start;
		vec2 at = vec2(sin(start), cos(start)) * min(t, stem) + vec2(cos(angle) - cos(angle + curve * beyond), sin(angle + curve * beyond) - sin(angle)) / curve;
		angle += curve * beyond;
		vec3 normal = out_ * -cos(angle) + vec3(0.0, sin(angle), 0.0);
		across = normalize(across + normal * (own - 0.5) * 0.7);
		normal = normalize(cross(across, out_ * sin(angle) + vec3(0.0, cos(angle), 0.0)));
		normal *= sign(normal.y + 1e-3);
		vec3 place = (out_ * at.x + vec3(0.0, at.y, 0.0)) * long_ + across * x * wide + normal * abs(x) * wide * 0.35;
		bool stalk = false;
		if (kind == 2 || kind == 4) {  // their leaves sit along a stem, which the first one draws
			vec3 way = vec3(sin(dice * 40.0) * 0.22, 1.0, cos(dice * 40.0) * 0.22) * size * (kind == 2 ? 0.085 : 0.042 * (0.5 + more));
			stalk = leaf < 0.5;
			place = stalk ? way * t * 8.5 + across * x * (kind == 2 ? 0.016 : 0.006) : place * (kind == 2 ? 1.0 : 1.15 - 0.07 * leaf) + way * (leaf + 0.5);
		}
		float gust = noise(spot / 9.0 - wind.xz * TIME * 1.6) * 0.7 + 0.3 * sin(TIME * 3.0 + own * 30.0);
		place += vec3(wind.x, 0.3, wind.z) * gust * wind.y * place.y * t * 0.18;
		float slope = dot(land.xz, place.xz) / max(land.y, 0.5);
		VERTEX = vec3(spot.x, land.w - 0.02, spot.y) + place - vec3(0.0, slope, 0.0);
		facing = normalize(normal - across * sign(x) * 0.45);
		low = clamp(place.y / (0.45 * size), 0.0, 1.0);
		vec3 window = WINDOW[kind];
		layer = window.x;
		part = stalk ? vec2(0.5, 0.06 + 0.02 * x) : vec2(t, window.y + window.z * (x + 0.5));
		if (leaf >= shape.z) {
			VERTEX.y = -1e5;
		}
		// Old leaves are yellow, the young ones in the middle fresh.
		bright = vec3(0.72 + 0.55 * own) * mix(vec3(1.0), vec3(1.5, 1.12, 0.7), stalk && kind == 4 ? 1.0 : step(0.90, own) * 0.8);
	}
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	vec4 leaf = texture(pictures, vec3(part, layer));
	vec2 size = vec2(textureSize(pictures, 0).xy), dx = dFdx(part * size), dy = dFdy(part * size);
	float level = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
	ALPHA = clamp((leaf.a * (1.0 + level * 0.30) - 0.42) / max(fwidth(leaf.a), 0.08) + 0.5, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALBEDO = leaf.rgb * bright;
	BACKLIGHT = vec3(0.74, 0.88, 0.25);  // the engine multiplies it with the colour
	AO = mix(0.30, 1.0, low);
	AO_LIGHT_AFFECT = 0.4;
	ROUGHNESS = 0.42;
	SPECULAR = 0.4;
	vec3 point = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 up = normalize(facing);
	up *= sign(dot(up, CAMERA_POSITION_WORLD - point) + 1e-4);
	NORMAL = normalize((VIEW_MATRIX * vec4(up, 0.0)).xyz);
	float sky_seen = sky_share(point, vec3(0.0));
	AO_LIGHT_AFFECT *= (1.0 - AO) / max(1.0 - AO * sky_seen, 0.01);  // the map counts for the light of the sky only
	AO *= sky_seen;
	SPECULAR *= sky_seen;
}
