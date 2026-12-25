shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
// Ferns in woods, silvergrass, herbs and flowers, dwarf shrubs. VERTEX: place in the plant, UV2.x: number of the plant.

#include "land.gdshaderinc"
#include "shade.gdshaderinc"

global uniform vec3 sunward;

uniform sampler2DArray leaves : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2DArray pictures : source_color, filter_linear_mipmap_anisotropic, repeat_disable;  // two plants beside each other in every layer, see worldgen/turf.py
uniform vec4 herbs[32];  // two per material: number of the plant or -1 for ferns, share of the places taken, metres high, size of its colonies
uniform float side = 32.0;
uniform float plants = 1600.0;
uniform float reach = 80.0;
uniform float fern_layer = 11.0;

const float PLUMES = 17.0;  // silvergrass in flower; the picture before it is the same without

varying flat float sort;
varying flat vec3 bright;
varying vec3 skyward;  // the direction for the light in the world, the same for both sides of a leaf

void vertex() {
	vec2 corner = MODEL_MATRIX[3].xz;
	float number = UV2.x;
	vec2 spot = land_place(corner + 0.5, number, side);
	float dice = hash(spot * 97.0), more = hash(spot.yx * 131.0);
	float away = distance(spot, viewer.xz);
	float share = clamp(20.0 / max(away, 20.0), 0.0, 1.0);
	float left = smoothstep(share, share * 0.75, number / plants) * smoothstep(reach, reach * 0.8, away);
	int material = left > 0.0 ? land_wild(spot) : -1;
	float trodden = material >= 0 ? land_trodden(spot) : 0.0;
	float size = 0.0;
	sort = -1.0;
	if (material >= 0 && material < 16) {
		for (int i = 0; i < 2; i++) {
			vec4 herb = herbs[material * 2 + i];
			vec2 shift = spot + float(i) * 171.0 + herb.x * 37.0;
			float colony = noise(shift / max(herb.w, 1.0)) * 0.7 + noise(shift / 2.3) * 0.3;
			float rare = step(30.0, herb.w) * 0.10;  // wide colonies are few
			if (size == 0.0 && herb.y * smoothstep(0.56 + rare, 0.68 + rare, colony) * 4.0 * mix(1.0, trodden, smoothstep(0.15, 0.40, herb.z)) > hash(spot.yx * 131.0 + float(i) * 19.0)) {
				sort = herb.x;
				size = herb.z * mix(0.55, 1.2, hash(spot * 11.0));
				if (sort < 0.0) {
					size *= smoothstep(18.0, 25.0, away);  // nearer ones have real leaves, see fronds.gdshader
				}
			}
		}
	}
	if (sort >= PLUMES - 1.0 && sort <= PLUMES && land_tended(spot)) {
		size = 0.0;
	}
	vec4 land = size > 0.0 ? land_surface(spot) : vec4(0.0, 1.0, 0.0, -1e5);
	if (sort == PLUMES) {
		sort -= step(0.25, hash(spot * 23.0));
	}
	if (land.w < -9e4 || land.y < 0.6 || sort < 0.0 && land.w > ferns_until + 300.0 * (more - 0.8) || land.w > bamboo_from && (sort > PLUMES || dice > 0.06)) {
		VERTEX = vec3(0.0, -1e5, 0.0);
	} else {
		float turn = dice * TAU, c = cos(turn), s = sin(turn);
		vec3 at = vec3(VERTEX.x * c - VERTEX.z * s, VERTEX.y, VERTEX.x * s + VERTEX.z * c) * size * left;
		at.xz *= inversesqrt(share);  // few far away, but they cover as much
		float gust = noise(spot / 9.0 - wind.xz * TIME * 1.6);
		at += vec3(wind.x, 0.0, wind.z) * gust * VERTEX.y * VERTEX.y * size * 0.22 * wind.y;
		VERTEX = vec3(spot.x, land.w - 0.03 * size, spot.y) + at;
		VERTEX.y -= dot(land.xz, at.xz) / max(land.y, 0.5);
		skyward = normalize(land.xyz + vec3(at.x, 0.0, at.z) * 0.4 / size);
	}
	bright = vec3(0.75 + 0.5 * hash(spot * 7.0)) * mix(vec3(1.0), vec3(1.15, 1.0, 0.8), more);
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	bool fern = sort < 0.0;
	vec2 uv = fern ? UV : vec2((UV.x + mod(sort, 2.0)) * 0.5, UV.y);
	vec4 leaf = fern ? texture(leaves, vec3(uv, fern_layer)) : texture(pictures, vec3(uv, floor(sort * 0.5)));
	leaf.a *= smoothstep(0.0, 0.05, 1.0 - UV.y - 0.12 * noise(vec2(UV.x * 40.0, sort * 7.0)));  // no straight line along the soil
	vec2 size = fern ? vec2(textureSize(leaves, 0).xy) : vec2(textureSize(pictures, 0).xy);
	vec2 dx = dFdx(uv * size), dy = dFdy(uv * size);
	float level = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
	ALPHA = clamp((leaf.a * (1.0 + level * 0.30) - 0.42) / max(fwidth(leaf.a), 0.08) + 0.5, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALBEDO = leaf.rgb * bright;
	if (sort == PLUMES) {
		float pale = max(dot(leaf.rgb, vec3(0.333)) - 0.16, 0.0);
		float thread = min(pale * 5.0, 1.0);
		ALBEDO *= mix(vec3(1.0), vec3(1.0, 0.92, 0.78) * (0.25 + 0.75 * leaf.a), thread) / (1.0 + 6.0 * pale);  // they shade each other, and one sees the dark tuft between them
	}
	BACKLIGHT = vec3(0.42, 0.50, 0.14) * sun_reach(1.0 - UV.y, sunward);  // the engine multiplies it with the colour
	AO = mix(1.0, 0.4, UV.y * UV.y);
	AO_LIGHT_AFFECT = 0.5;
	ROUGHNESS = 0.6;
	SPECULAR = 0.3 * land_shine((INV_VIEW_MATRIX * vec4(-VIEW, 0.0)).xyz, sunward);
	NORMAL = normalize((VIEW_MATRIX * vec4(skyward, 0.0)).xyz);
	float sky_seen = sky_share((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, vec3(0.0));
	AO_LIGHT_AFFECT *= (1.0 - AO) / max(1.0 - AO * sky_seen, 0.01);  // the map counts for the light of the sky only
	AO *= sky_seen;
	SPECULAR *= sky_seen;
}
