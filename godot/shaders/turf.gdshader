shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
// Tufts of grass painted on upright cards, see worldgen/turf.py. VERTEX: across the card (-0.5 to 0.5) and up (0 to 1). UV2.x: number of the card.

#include "land.gdshaderinc"
#include "shade.gdshaderinc"

uniform sampler2DArray pictures : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 sorts[16];  // per material: picture, another one, share of the other, how much taller that is
uniform float side = 16.0;
uniform float cards = 4000.0;  // in a whole patch at full density
uniform float reach = 110.0;
uniform float bamboo_from = 1e9;  // metres above the sea where dwarf bamboo takes the place of grass

const float RICE = 6.0;
const float BAMBOO = 5.0;

varying flat float layer;
varying flat vec3 ground;
varying float beside;  // 0 in the middle of the card, 1 at its sides
varying flat float streak;
varying vec3 skyward;  // the direction for the light in the world, the same for both sides

void vertex() {
	vec2 corner = MODEL_MATRIX[3].xz;
	beside = VERTEX.x * 2.0;
	float number = UV2.x;
	vec2 spot = land_place(corner, number, side);
	float away = distance(spot, viewer.xz);
	// Fewer and wider cards further away. A card shrinks before it is left out.
	float share = pow(9.0 / max(away, 9.0), 1.15);
	float left = smoothstep(share, share * 0.75, number / cards) * smoothstep(reach, reach * 0.7, away) * smoothstep(0.8, 4.0, away);  // single blades stand at the feet
	float dice = hash(spot * 97.0), more = hash(spot.yx * 131.0);
	int material = left > 0.0 ? land_material(spot, dice) : -1;
	float tall = 0.0;
	vec4 land = vec4(0.0, 1.0, 0.0, -1e5);
	if (material >= 0 && material < 16 && grows[material].x > 0.0) {
		vec4 kind = grows[material], sort = sorts[material];
		float patchy = noise(spot / 7.0) * 0.6 + noise(spot / 1.7) * 0.4;
		if (kind.y * (0.55 + 0.9 * patchy) > hash(spot.yx * 53.0)) {
			layer = sort.x + (sort.x == 0.0 ? step(0.5, more) : 0.0);
			tall = (kind.x + land_unmown(spot)) * (0.6 + 0.8 * patchy) * (0.7 + 0.6 * more);
			if (sort.z > noise(spot / 5.0 + 40.0) * 0.45 + hash(spot * 41.0) * 0.55) {
				layer = sort.y + (sort.y == 2.0 ? step(0.5, more) : 0.0);
				tall *= sort.w;
			}
			if (layer == RICE) {  // stands in rows
				spot = (floor(spot / vec2(0.62, 0.24)) + 0.5) * vec2(0.62, 0.24);
				tall = kind.x * (0.9 + 0.2 * more);
				dice = 0.0;
			}
			land = land_surface(spot);
			if (land.w > bamboo_from + 300.0 * (patchy - 0.5) && layer != RICE) {
				layer = BAMBOO;
				tall = (0.24 + 0.55 * noise(spot / 13.0)) * (0.8 + 0.4 * more);
			}
		}
	}
	// Where one looks down on a slope, cards would lie on it like scales, and like strokes of a brush on a mown lawn.
	vec3 eye = CAMERA_POSITION_WORLD - vec3(spot.x, land.w, spot.y);
	left *= 1.0 - smoothstep(0.14, 0.42, dot(normalize(eye), land.xyz)) * max(smoothstep(7.0, 22.0, length(eye)), smoothstep(0.16, 0.09, tall));
	if (land.w < -9e4 || land.y < 0.58 || left < 0.1) {
		VERTEX = vec3(0.0, -1e5, 0.0);
	} else {
		float turn = layer == RICE ? (more - 0.5) * 0.5 : dice * TAU;
		vec3 across = vec3(cos(turn), 0.0, sin(turn)), lean = vec3(-across.z, 0.0, across.x) * (step(0.5, more) * 2.0 - 1.0);
		bool whole = layer < 3.5 || layer == RICE;  // the others are plants beside each other
		float wide = max(tall * (whole ? 2.0 : 1.0), 0.22) * (0.9 + 0.3 * dice) * (1.0 + max(away - 9.0, 0.0) * 0.014) * left;
		float t = VERTEX.y, gust = noise(spot / 9.0 - wind.xz * TIME * 1.6) * 0.8 + 0.2 * sin(TIME * 4.0 + dice * 30.0);
		vec3 at = vec3(spot.x, land.w - 0.02 - 0.05 * tall, spot.y);
		at += across * VERTEX.x * wide;
		at.y -= dot(land.xz, across.xz) / max(land.y, 0.5) * VERTEX.x * wide;  // its foot follows the slope
		at += (vec3(0.0, 1.0, 0.0) + lean * (0.12 + 0.25 * t) * (0.4 + more)) * t * tall * left;
		at += vec3(wind.x, 0.0, wind.z) * gust * 0.35 * wind.y * tall * t * t;
		VERTEX = at;
		skyward = normalize(land.xyz + (lean * 0.30 + across * UV2.y * 0.35) * smoothstep(40.0, 6.0, away));
		ground = land_growth(spot, material, land.xyz) * (0.85 + 0.3 * hash(spot * 7.0));
		if (!whole) {
			UV.x = (UV.x + step(0.5, hash(spot * 17.0))) * 0.5;
		}
	}
	streak = floor(dice * 977.0);
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	vec4 leaf = texture(pictures, vec3(UV, layer));
	vec2 size = vec2(textureSize(pictures, 0).xy);
	vec2 dx = dFdx(UV * size), dy = dFdy(UV * size);
	float level = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
	leaf.a *= smoothstep(0.0, 0.06, 1.0 - UV.y - 0.16 * noise(vec2(UV.x * 60.0, layer * 7.0)));  // no straight line along the soil
	leaf.a *= smoothstep(0.0, 0.10, 1.0 - abs(beside) - 0.30 * noise(vec2(UV.y * 14.0, beside * 2.0 + layer)) * step(layer, 1.5));
	// Smaller copies of the picture are more even, so blades would vanish with distance.
	ALPHA = clamp((leaf.a * (1.0 + level * 0.25) - 0.45) / max(fwidth(leaf.a), 0.08) + 0.5, 0.0, 1.0);
	// Further away a blade is thinner than a pixel. Upright streaks of a pixel or two then stand for the blades that are lost in the smaller copies.
	float streaks = smoothstep(1.0, 2.6, level);
	float number = floor(UV.x * size.x / exp2(floor(level) + 0.6)), blade = hash(vec2(number, streak));
	ALPHA = mix(ALPHA, clamp((leaf.a - mix(0.18, 0.85, blade)) * 6.0 + 0.5, 0.0, 1.0), streaks);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	vec3 skin = leaf.rgb * 4.0 * mix(1.0, 0.72 + 0.56 * hash(vec2(streak, number)), streaks);  // painted relative to the ground
	ALBEDO = ground * skin / (1.0 + 0.45 * max(skin - 1.0, vec3(0.0)));
	BACKLIGHT = vec3(0.26, 0.31, 0.09);  // the engine multiplies it with the colour
	AO = mix(0.85, 0.35, UV.y * UV.y);
	AO_LIGHT_AFFECT = 0.5;
	ROUGHNESS = 0.62;
	SPECULAR = 0.3;
	NORMAL = normalize((VIEW_MATRIX * vec4(skyward, 0.0)).xyz);
	float sky_seen = sky_share((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, vec3(0.0));
	AO_LIGHT_AFFECT *= (1.0 - AO) / max(1.0 - AO * sky_seen, 0.01);  // the map counts for the light of the sky only
	AO *= sky_seen;
	SPECULAR *= sky_seen;
}
