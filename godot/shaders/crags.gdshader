shader_type spatial;
// Blocks of rock that stick out of steep walls, where the height map only knows a smooth slope.
// VERTEX: place on a block of one metre, UV2.x: number of the block.

#include "land.gdshaderinc"

uniform sampler2D grain : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float side = 48.0;
uniform float reach = 320.0;
uniform int rock = 0;  // number of the material that such blocks grow from

varying vec3 tint;
varying vec3 world;
varying vec3 skyward;

void vertex() {
	vec2 corner = MODEL_MATRIX[3].xz;
	vec2 spot = land_place(corner + 5.5, UV2.x, side);
	float dice = hash(spot * 97.0), more = hash(spot.yx * 131.0), third = hash(spot * 61.0);
	float away = distance(spot, viewer.xz);
	float left = smoothstep(reach, reach * 0.8, away);
	vec4 land = vec4(0.0, 1.0, 0.0, -1e5);
	float size = 0.0;
	if (left > 0.0 && land_material(spot, 0.5) == rock) {
		land = land_surface(spot);
		// On a wall more of the surface lies above each place on the map.
		float steep = smoothstep(0.80, 0.62, land.y);
		float crowd = smoothstep(0.25, 0.75, noise(spot / 14.0)) * 0.8 + 0.2;
		if (land.w > -9e4 && more < 0.36 * steep * crowd / max(land.y, 0.16)) {
			size = (1.0 + 4.6 * pow(third, 2.2)) * mix(0.75, 1.25, steep) * left;
			size *= smoothstep(0.0025, 0.0045, size / max(away, 1.0));
		}
	}
	if (size <= 0.0) {
		VERTEX = vec3(0.0, -1e5, 0.0);
		tint = vec3(0.0);
	} else {
		vec3 out_of = normalize(vec3(land.x, 0.25 * land.y, land.z) + 1e-4);
		vec3 along = normalize(cross(vec3(0.0, 1.0, 0.0), out_of) + vec3(0.0, (dice - 0.5) * 0.35, 0.0));
		vec3 up = normalize(cross(out_of, along));
		mat3 stand = mat3(along, up, out_of);
		vec3 stretch = vec3(mix(1.0, 1.9, dice), mix(0.55, 1.15, hash(spot * 29.0)), 0.62) * size;
		vec3 body = dice < 0.5 ? VERTEX : vec3(-VERTEX.x, VERTEX.y, VERTEX.z);
		vec3 facing = dice < 0.5 ? NORMAL : vec3(-NORMAL.x, NORMAL.y, NORMAL.z);
		VERTEX = vec3(spot.x, land.w, spot.y) + stand * (body * stretch - vec3(0.0, 0.0, 0.10 * size));
		skyward = normalize(stand * (facing / stretch));
		tint = land_colour(spot, rock) * mix(0.80, 1.18, third);
	}
	world = VERTEX;
	NORMAL = skyward;
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	vec3 n = normalize(skyward);
	vec3 w = pow(abs(n), vec3(4.0));
	w /= w.x + w.y + w.z;
	vec3 p = world / 6.0;
	vec3 skin = texture(grain, p.zy).rgb * w.x + texture(grain, p.xz).rgb * w.y + texture(grain, p.xy).rgb * w.z;
	vec3 a = texture(relief, p.zy).xyz * 2.0 - 1.0, b = texture(relief, p.xz).xyz * 2.0 - 1.0, c = texture(relief, p.xy).xyz * 2.0 - 1.0;
	n = normalize(n + (vec3(0.0, a.y, a.x) * w.x + vec3(b.x, 0.0, b.y) * w.y + vec3(c.x, c.y, 0.0) * w.z) * 0.9);
	ALBEDO = tint * skin / 0.30;
	ROUGHNESS = 0.92;
	SPECULAR = 0.25;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
