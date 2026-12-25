shader_type spatial;
render_mode blend_mix, cull_disabled;
// A lake is one flat rectangle. The depth map says where it is wet and how deep. A pond that comes with a model has its own outline
// and no map; there the depth is measured to the bed one sees through it.

#include "water.gdshaderinc"
#include "shade.gdshaderinc"

uniform bool mapped = true;
uniform sampler2D depth_map : filter_linear, repeat_disable;
uniform vec2 origin;       // world x, z of the first pixel
uniform float cell = 4.0;  // metres per pixel
uniform float deepest = 10.0;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec4 behind = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, max(texture(scene_depth, SCREEN_UV).r, 1e-7), 1.0);
	float gap = (-behind.z / behind.w + VERTEX.z) * max(eye.y - world.y, 0.05) / max(-VERTEX.z, 0.05);
	float deep = gap;
	if (mapped) {
		float code = texture(depth_map, ((world.xz - origin) / cell + 0.5) / vec2(textureSize(depth_map, 0))).r;
		if (code < 0.002) {
			discard;
		}
		deep = code * code * deepest;
	}
	vec2 slope = vec2(0.0);
	float lost = 0.0;
	add_wind(world.xz, mix(0.3, 1.0, smoothstep(0.0, 5.0, deep)), 1.0, slope, lost);
	tilt = slope;
	unseen = lost;
	shine = 1.0;
	float dice = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	vec3 body, glow, up;
	see_water(eye, deep, dice, SCREEN_UV, VIEW_MATRIX, PROJECTION_MATRIX, INV_PROJECTION_MATRIX, body, glow, up);
	ALBEDO = body * sky_share(world, vec3(0.0));  // under trees less light gets into it
	EMISSION = glow;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	ALPHA = smoothstep(0.0, 0.035, gap + slope.x * 0.08);
	FOG = air_fog(eye, world);
}

void light() {
	glitter(mat3(INV_VIEW_MATRIX) * LIGHT, mat3(INV_VIEW_MATRIX) * VIEW, LIGHT_COLOR * ATTENUATION, DIFFUSE_LIGHT, SPECULAR_LIGHT);
}
