shader_type spatial;
render_mode cull_disabled;
// Ferns in woods, silvergrass and weeds on open land. VERTEX: place in the plant, UV2.x: number of the plant.

#include "land.gdshaderinc"

uniform sampler2DArray leaves : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float side = 32.0;
uniform float plants = 1100.0;
uniform float reach = 80.0;
uniform float fern_layer = 11.0;
uniform float reed_layer = 12.0;
uniform float wild = 1.0;  // how much silvergrass the climate allows

varying flat float layer;
varying flat float bright;

varying vec3 skyward;  // the direction for the light in the world, the same for both sides of a leaf

void vertex() {
	vec2 corner = MODEL_MATRIX[3].xz;
	float number = UV2.x;
	vec2 spot = land_place(corner + 0.5, number, side);
	float dice = hash(spot * 97.0), more = hash(spot.yx * 131.0);
	float away = distance(spot, viewer.xz);
	float share = clamp(20.0 / max(away, 20.0), 0.0, 1.0);
	float left = smoothstep(share, share * 0.75, number / plants) * smoothstep(reach, reach * 0.8, away);
	int material = left > 0.0 ? land_material(spot, dice) : -1;
	float size = 0.0;
	layer = fern_layer;
	if (material >= 0 && material < 16) {
		float clumps = noise(spot / 11.0) * 0.7 + noise(spot / 3.0) * 0.3;
		float chance = grows[material].z;
		if (chance > 0.0 && chance * smoothstep(0.25, 0.65, clumps) > more) {
			size = mix(0.45, 1.1, hash(spot * 11.0));
		} else if (chance < 0.0 && -chance * wild * smoothstep(0.5, 0.75, clumps) > more) {
			layer = reed_layer;
			size = mix(0.8, 1.9, hash(spot * 11.0));
		}
	}
	vec4 land = size > 0.0 ? land_surface(spot) : vec4(0.0, 1.0, 0.0, -1e5);
	if (land.w < -9e4 || land.y < 0.6) {
		VERTEX = vec3(0.0, -1e5, 0.0);
	} else {
		float turn = dice * TAU, c = cos(turn), s = sin(turn);
		vec3 at = vec3(VERTEX.x * c - VERTEX.z * s, VERTEX.y, VERTEX.x * s + VERTEX.z * c) * size * left;
		float gust = noise(spot / 9.0 - wind.xz * TIME * 1.6);
		at += vec3(wind.x, 0.0, wind.z) * gust * VERTEX.y * VERTEX.y * size * 0.22 * wind.y;
		VERTEX = vec3(spot.x, land.w - 0.03, spot.y) + at;
		skyward = normalize(land.xyz + vec3(at.x, 0.0, at.z) * 0.4);
	}
	bright = 0.75 + 0.5 * hash(spot * 7.0);
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	vec4 leaf = texture(leaves, vec3(UV, layer));
	vec2 size = vec2(textureSize(leaves, 0).xy);
	vec2 dx = dFdx(UV * size), dy = dFdy(UV * size);
	float level = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
	ALPHA = clamp((leaf.a * (1.0 + level * 0.30) - 0.42) / max(fwidth(leaf.a), 0.08) + 0.5, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALBEDO = leaf.rgb * bright * mix(1.0, 0.5, UV.y * UV.y);
	BACKLIGHT = ALBEDO * 0.5;
	ROUGHNESS = 0.7;
	SPECULAR = 0.2;
	NORMAL = normalize((VIEW_MATRIX * vec4(skyward, 0.0)).xyz);
}
