shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
// The blades around the feet, in one small patch. Every blade finds its own place, so nothing has to be stored.
// VERTEX: across the blade (-1 to 1), along it (0 to 1), number of the blade in its tuft. UV.x: number of the tuft.

#include "land.gdshaderinc"
#include "shade.gdshaderinc"

global uniform vec3 sunward;

uniform float side = 4.0;
uniform float tufts = 1400.0;  // in a whole patch at full density
uniform float reach = 9.0;

varying vec3 root;
varying float along;
varying float rib;  // across a leaf of bamboo, -1 to 1; 2 for a blade of grass
varying vec3 skyward;  // the direction for the light in the world, the same for both sides of a leaf

// The share of its grass that is left on a lawn, see land_bare().
float left_on_lawn(vec2 spot, int material) {
	if (!land_mown(material)) {
		return 1.0;
	}
	float sky = sky_share(vec3(spot.x, land_height(round(spot / _vertex_spacing)), spot.y), vec3(0.0));
	float bare = land_bare(textureLod(land_fields, spot / 41.0, 0.0), textureLod(land_fields, spot / 9.0, 0.0), sky);
	return 1.0 - 0.95 * land_straw(bare, textureLod(land_fields, land_close(spot), 0.0));
}

void vertex() {
	vec2 corner = MODEL_MATRIX[3].xz;
	float number = UV.x, blade = VERTEX.z, edge = VERTEX.x;  // VERTEX is overwritten below
	vec2 spot = land_place(corner, number, side);
	float dice = hash(spot * 97.0), more = hash(spot.yx * 131.0 + blade);
	float away = distance(spot, viewer.xz);
	// Fewer tufts further away. A tuft shrinks before it is left out.
	float share = smoothstep(reach, 2.0, away);
	float left = smoothstep(share, share * 0.75, number / tufts);
	along = VERTEX.y;
	float tall = 0.0, broad = 0.0;
	int material = left > 0.0 ? land_material(spot, dice) : -1;
	if (material >= 0 && material < 16) {
		vec4 kind = grows[material];
		float patchy = noise(spot / 7.0) * 0.6 + noise(spot / 1.7) * 0.4;
		if (land_crowd(spot, kind.y, patchy) * left_on_lawn(spot, material) > hash(spot.yx * 53.0)) {
			tall = min(kind.x + land_unmown(spot), 0.30) * (0.35 + 0.7 * patchy) * (0.5 + 0.9 * more) * left;
			broad = kind.x < 0.10 ? 0.0030 * step(0.35, more) : 0.0;  // lawns are of grass that creeps, with short broad leaves
		}
	}
	bool cane = false;
	if (material >= 0 && material < 16) {
		float patchy = noise(spot / 7.0) * 0.6 + noise(spot / 1.7) * 0.4;
		cane = land_cane(spot, material, patchy);
		tall = cane ? land_cane_height(spot) * (0.75 + 0.5 * hash(spot * 11.0)) * left : tall;
	}
	vec4 land = tall > 0.0 ? land_surface(spot) : vec4(0.0, 1.0, 0.0, -1e5);
	root = vec3(0.0);
	if (land.w < -9e4 || land.y < 0.62) {
		VERTEX = vec3(0.0, -1e5, 0.0);
	} else {
		float turn = more * TAU + blade * 2.4;
		vec3 across = vec3(cos(turn), 0.0, sin(turn));
		vec3 lean = vec3(-across.z, 0.0, across.x);
		float bend = 0.3 + 0.9 * hash(spot * 31.0 + blade * 7.0);
		float wide = (0.0020 + broad + 0.0060 * tall) * (1.0 + away * 0.10);
		float gust = noise(spot / 9.0 - wind.xz * TIME * 1.6) * 0.8 + 0.2 * sin(TIME * 5.0 + dice * 30.0);
		vec3 at = vec3(spot.x, land.w - 0.01, spot.y) + lean * (0.01 + 0.05 * more);
		float t = along;
		at += vec3(0.0, 1.0, 0.0) * tall * (t - 0.45 * bend * t * t);
		at += (lean * bend * 0.8 + vec3(wind.x, 0.0, wind.z) * gust * 0.55 * wind.y) * tall * t * t;
		at += across * edge * wide * (1.0 - 0.5 * t);
		if (cane) {  // one leaf of a cane, somewhere between the ground and its top
			float high = sqrt(hash(spot * 13.0 + blade)), size = (0.12 + 0.09 * more) * left;
			at = vec3(spot.x, land.w + tall * (0.25 + 0.75 * high), spot.y) + lean * (0.01 + size * t) + across * edge * mix(0.012, 0.072, smoothstep(0.0, 0.5, t)) * size;
			at.y += size * (bend * 0.7 * t - 0.75 * t * t);
			at += vec3(wind.x, 0.0, wind.z) * gust * 0.10 * wind.y * high;
			along = mix(0.10, 0.80, high * high) + 0.15 * t;
		}
		VERTEX = at;
		skyward = normalize(land.xyz + lean * 0.5 * (0.3 + t) + across * edge * 0.3);
		// Every blade is lit and coloured a little differently, some are dead.
		vec3 skin = mix(vec3(0.75, 0.95, 0.75), vec3(1.20, 1.18, 0.75), hash(spot * 7.0 + blade));
		// A blade of grass is dead as a whole, a leaf of bamboo withers from its tip.
		float dead = cane ? smoothstep(0.62, 1.0, more) * (0.25 + 0.75 * t) : step(0.88, more);
		root = land_growth(spot, material, land.xyz);
		root = (cane ? land_cane_colour(root, growth[1].rgb) : root) * mix(skin, cane ? vec3(1.6, 1.35, 1.6) : vec3(2.6, 1.9, 1.7), dead) * (cane ? CANE_LEAF : vec3(1.0));
		rib = cane ? edge * (1.0 - step(0.9, t)) : 2.0;
	}
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	// Dark between the stems, light at the tips. On average it is the colour of the ground, so the edge of the grass does not show.
	ALBEDO = root * mix(0.35, 1.45, along);
	ALBEDO *= abs(rib) > 1.5 ? 1.0 : 0.82 + 0.45 * smoothstep(0.30, 0.05, abs(rib)) + 0.16 * step(0.0, rib);  // the rib, and the two halves of the leaf in a different light
	AO = mix(0.35, 1.0, along);
	AO_LIGHT_AFFECT = 0.6;
	BACKLIGHT = vec3(0.42, 0.50, 0.14) * along * sun_reach(along, sunward);  // the engine multiplies it with the colour
	ROUGHNESS = 0.5;
	SPECULAR = 0.35 * land_shine((INV_VIEW_MATRIX * vec4(-VIEW, 0.0)).xyz, sunward);
	NORMAL = normalize((VIEW_MATRIX * vec4(skyward, 0.0)).xyz);
	float sky_seen = sky_share((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, vec3(0.0));
	AO_LIGHT_AFFECT *= (1.0 - AO) / max(1.0 - AO * sky_seen, 0.01);  // the map counts for the light of the sky only
	AO *= sky_seen;
	SPECULAR *= sky_seen;
}
