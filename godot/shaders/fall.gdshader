shader_type spatial;
render_mode cull_disabled, depth_draw_never;
// Falling water. UV: metres across (and a thousand for every layer), seconds since the ledge. UV2: metres to the side, share of the way down.
// The pattern moves in time and not in metres, so clumps grow longer by themselves as the water gets faster.

#include "air.gdshaderinc"

uniform sampler2D pattern : filter_linear_mipmap_anisotropic, repeat_enable;  // see worldgen/waves.py

const vec2 TILE = vec2(16.0, 2.0);

varying vec2 at;
varying vec2 where;
varying float layer;
varying vec3 world;

void vertex() {
	layer = round(UV.x / 1000.0);
	at = vec2(UV.x - layer * 1000.0, UV.y);
	where = UV2;
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 place = vec2(at.x + layer * 5.3, at.y - TIME * (1.0 - layer * 0.04)) / TILE;
	vec4 water = texture(pattern, place);
	// The shape of the ledge decides where much water comes and where little: ropes and gaps that keep their place.
	float ropes = texture(pattern, vec2(at.x / 41.0 + layer * 0.07, 0.31 + TIME * 0.004)).b * 0.6 + texture(pattern, vec2(at.x / 15.0 + layer * 0.03, 0.77 - TIME * 0.007)).b * 0.4;
	float side = smoothstep(0.0, 2.4, where.x + (water.b - 0.5) * 1.6);
	float age = at.y / 3.0;
	float amount = mix(0.12, 1.6, smoothstep(0.22, 0.72, ropes)) * side;
	float much = amount * (water.r * 3.9 + 0.04 + 0.8 * age * age) - 0.62;
	// At the ledge it is still a smooth, clear sheet with streaks.
	float sheet = 1.0 - smoothstep(0.1, 0.6, at.y);
	much = mix(much, amount * (0.35 + water.a * 1.1), sheet);
	ALPHA = 1.0 - exp(-max(much, 0.0) * mix(1.0, 1.6, sheet));
	float bright = clamp(mix(water.g * 1.3, 0.35 + 0.5 * water.a, sheet), 0.0, 1.0);
	bright = mix(bright, 0.8, 0.35 * smoothstep(0.4, 1.0, age)) * mix(0.68, 1.0, smoothstep(0.25, 0.65, ropes));
	// The layers behind lie in the shade of those in front.
	ALBEDO = mix(vec3(0.93, 0.965, 0.98), vec3(0.72, 0.84, 0.82), sheet) * bright * (0.52 + 0.14 * layer);
	AO = 0.35 + 0.65 * bright;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	FOG = air_fog(CAMERA_POSITION_WORLD, world);
}

// Drops pass light on in all directions, so the water is bright from every side and glows against the sun.
void light() {
	float faced = dot(NORMAL, LIGHT), onward = pow(clamp(dot(-VIEW, LIGHT), 0.0, 1.0), 4.0);
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * (0.35 + 0.65 * clamp(abs(faced) * 0.85 + 0.15, 0.0, 1.0) + 0.6 * onward) / PI;
}
