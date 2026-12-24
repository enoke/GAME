shader_type spatial;
render_mode blend_mix, cull_disabled, shadows_disabled;
// Ponds, rivers and the sea of a region. UV.x: how white the water is, UV2: its speed along x and z in metres per second.

#include "water.gdshaderinc"

varying vec2 flow;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	flow = UV2;
}

// The skin of running water drifts along. Two copies take turns, so it never gets stretched.
void add_current(vec2 p, vec2 ahead, float speed, float strength, inout vec2 slope, inout float lost) {
	vec2 q = vec2(dot(p, ahead), dot(p, vec2(-ahead.y, ahead.x)));
	for (int i = 0; i < 2; i++) {
		float turn = fract(TIME * 0.4 + float(i) * 0.5), weight = 1.0 - abs(turn * 2.0 - 1.0);
		vec2 moved_by = vec2(speed * (turn - 0.5) / 0.4, 0.0);
		for (int k = 0; k < 2; k++) {
			vec4 skin = texture(stirred, (q - moved_by) / (k == 0 ? vec2(4.3, 3.1) : vec2(17.0, 9.0)) + vec2(0.37, 0.11) * float(i));
			float s = strength * weight * (k == 0 ? 0.8 : 0.6);
			vec2 here = (skin.xy * 2.0 - 1.0) * 4.0 * s;
			slope += ahead * here.x + vec2(-ahead.y, ahead.x) * here.y;
			lost += max(skin.z * 8.0 * s * s - dot(here, here), 0.0);
		}
	}
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec4 behind = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, max(texture(scene_depth, SCREEN_UV).r, 1e-7), 1.0);
	// The bed as seen along the ray lies further out and deeper than below the point itself, the more the lower one looks.
	float deep = max(-behind.z / behind.w + VERTEX.z, 0.0) * max(eye.y - world.y, 0.02) / max(-VERTEX.z, 0.05);
	float white = clamp(UV.x, 0.0, 1.0), speed = length(flow);
	vec2 p = world.xz, slope = vec2(0.0), ahead = speed > 0.01 ? flow / speed : vec2(1.0, 0.0);
	float lost = 0.0;
	add_wind(p, mix(0.35, 1.0, smoothstep(0.0, 3.0, deep)) * mix(1.0, 0.5, min(speed, 1.0)), smoothstep(1.0, 0.1, speed), slope, lost);
	if (speed > 0.01) {
		add_current(p, ahead, speed, 0.03 + 0.05 * min(speed, 1.5) + 0.16 * white, slope, lost);
	}
	// White water stands where stones and steps lie below, while its lace drifts through.
	float foam = 0.0;
	if (white > 0.01) {
		vec2 q = vec2(dot(p, ahead), dot(p, vec2(-ahead.y, ahead.x)));
		float steps = texture(patches, q / vec2(23.0, 31.0)).r * 0.6 + texture(patches, q / vec2(5.5, 9.0) + 0.4).r * 0.4;
		float one = fract(TIME * 0.4), two = fract(TIME * 0.4 + 0.5);
		vec2 run = vec2(speed / 0.4, 0.0);
		vec4 a = texture(patches, (q - run * (one - 0.5)) / 6.5), b = texture(patches, (q - run * (two - 0.5)) / 6.5 + 0.37);
		vec4 drifting = mix(a, b, abs(one * 2.0 - 1.0));
		float torn = drifting.b * 0.65 + drifting.a * 0.35;
		foam = smoothstep(0.0, 0.5, white * 1.5 - 0.75 * (1.0 - steps) * (1.0 - white * white) - 0.95 * (1.0 - torn));
	}
	tilt = slope;
	unseen = lost;
	float dice = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	vec3 body, glow, up;
	see_water(eye, deep, dice, SCREEN_UV, VIEW_MATRIX, PROJECTION_MATRIX, INV_PROJECTION_MATRIX, body, glow, up);
	ALBEDO = mix(body, vec3(0.78, 0.81, 0.83), foam);
	EMISSION = glow * (1.0 - foam);
	shine = 1.0 - foam;
	NORMAL = normalize((VIEW_MATRIX * vec4(mix(vec3(0.0, 1.0, 0.0), up, foam), 0.0)).xyz);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	ALPHA = smoothstep(0.0, 0.035, deep + slope.x * 0.08);
	FOG = air_fog(eye, world);
}

void light() {
	glitter(mat3(INV_VIEW_MATRIX) * LIGHT, mat3(INV_VIEW_MATRIX) * VIEW, LIGHT_COLOR * ATTENUATION, DIFFUSE_LIGHT, SPECULAR_LIGHT);
}
