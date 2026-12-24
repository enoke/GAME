shader_type spatial;
render_mode cull_disabled, depth_draw_never;
// A puff of spray that always faces the viewer. COLOR.a: how old it is.

uniform sampler3D noise : filter_linear, repeat_enable;
uniform sampler2D scene_depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform float strength = 0.11;

varying float seed;

void vertex() {
	seed = fract(INSTANCE_CUSTOM.x * 7.3 + float(INSTANCE_ID % 64) * 0.137);
	vec3 size = vec3(length(MODEL_MATRIX[0].xyz));
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(INV_VIEW_MATRIX[0].xyz * size.x, 0.0), vec4(INV_VIEW_MATRIX[1].xyz * size.x, 0.0), vec4(INV_VIEW_MATRIX[2].xyz * size.x, 0.0), MODEL_MATRIX[3]);
	NORMAL = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float round_shape = clamp(1.0 - dot(p, p), 0.0, 1.0);
	float cloud = texture(noise, vec3(UV * 0.6 + seed, seed + TIME * 0.02)).r;
	float opened = texture(scene_depth, SCREEN_UV).r;
	vec4 behind = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, opened, 1.0);
	float soft = clamp((VERTEX.z - behind.z / behind.w) / 5.0, 0.0, 1.0) * clamp((-VERTEX.z - 1.0) / 6.0, 0.0, 1.0);
	ALBEDO = vec3(0.95, 0.96, 0.97);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	ALPHA = round_shape * round_shape * smoothstep(0.30, 0.80, cloud) * soft * strength * COLOR.a;
}

// Drops throw light in all directions, most of it onwards: spray is bright from every side and glows against the sun.
void light() {
	float onward = pow(clamp(dot(-VIEW, LIGHT) * 0.5 + 0.5, 0.0, 1.0), 4.0);
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * (0.55 + 0.9 * onward) / PI;
}
