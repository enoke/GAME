shader_type spatial;
// Loose stones on scree and gravel. VERTEX: place on a stone of one metre, UV2.x: number of the stone, UV2.y: its shape.

#include "land.gdshaderinc"

uniform sampler2D grain : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float side = 16.0;
uniform float stones = 256.0;
uniform float reach = 70.0;

varying vec3 tint;
varying vec3 local;

varying vec3 skyward;  // the direction for the light in the world

void vertex() {
	vec2 corner = MODEL_MATRIX[3].xz;
	float number = UV2.x;
	vec2 spot = land_place(corner + 1.5, number, side);
	float dice = hash(spot * 97.0), more = hash(spot.yx * 131.0);
	float away = distance(spot, viewer.xz);
	float left = smoothstep(reach, reach * 0.8, away);
	int material = left > 0.0 ? land_material(spot, dice) : -1;
	float size = 0.0;
	if (material >= 0 && material < 16 && grows[material].w > more * (0.4 + 1.2 * noise(spot / 5.0))) {
		// Many small ones and a few large ones.
		size = 0.07 + 0.55 * pow(hash(spot * 13.0), 5.0) + 0.12 * hash(spot * 17.0);
		size *= mix(1.0, smoothstep(0.0, 0.1, size * 30.0 / max(away, 1.0) - 0.05), step(15.0, away));
		tint = land_colour(spot, material) * (0.75 + 0.6 * hash(spot * 19.0));
	}
	vec4 land = size > 0.0 ? land_surface(spot) : vec4(0.0, 1.0, 0.0, -1e5);
	if (land.w < -9e4) {
		VERTEX = vec3(0.0, -1e5, 0.0);
	} else {
		float turn = dice * TAU, c = cos(turn), s = sin(turn);
		mat3 spin = mat3(vec3(c, 0.0, s), vec3(0.0, 1.0, 0.0), vec3(-s, 0.0, c));
		vec3 squash = vec3(1.0, mix(0.45, 0.85, more), mix(0.65, 1.0, dice));
		local = VERTEX * size * 2.0;
		VERTEX = vec3(spot.x, land.w, spot.y) + spin * (VERTEX * squash) * size * left + vec3(0.0, size * 0.12, 0.0);
		skyward = normalize(spin * (NORMAL / squash));
	}
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	vec3 w = pow(abs(skyward), vec3(4.0));
	w /= w.x + w.y + w.z;
	vec3 skin = texture(grain, local.zy).rgb * w.x + texture(grain, local.xz).rgb * w.y + texture(grain, local.xy).rgb * w.z;
	ALBEDO = tint * skin / 0.30;
	ROUGHNESS = 0.9;
	SPECULAR = 0.25;
	NORMAL = normalize((VIEW_MATRIX * vec4(skyward, 0.0)).xyz);
}
