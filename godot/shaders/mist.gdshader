shader_type spatial;
render_mode unshaded, fog_disabled, cull_front, depth_draw_never, depth_test_disabled, shadows_disabled, blend_premul_alpha;
// Spray around the foot of a waterfall: a box in which every ray is followed in a few steps. In it x runs along the ledge, y up, -z away from the wall.

#include "air.gdshaderinc"

uniform sampler3D noise : filter_linear, repeat_enable;
uniform sampler2D scene_depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 sunlight = vec3(3.0);  // on a white sheet that faces the sun
uniform int steps = 14;
instance uniform vec3 box = vec3(100.0);
instance uniform float drop = 50.0;
instance uniform float wide = 20.0;
instance uniform float drift = 0.5;  // where the wind carries it along the ledge
instance uniform float shade = 0.0;  // up to this height the land hides the sun

global uniform vec3 open_light;

varying vec3 there;
varying flat vec3 eye;
varying flat mat3 back;

vec3 middle() {
	return vec3(drift * 0.4 * drop, box.y * 0.5 - 0.04 * drop, -0.28 * box.z);
}

void vertex() {
	VERTEX += middle();
	there = VERTEX;
	back = transpose(mat3(MODEL_MATRIX));
	eye = back * (CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz);
}

// How dense it is without the billows. Splash where the water lands, and a bank that rises, leans with the wind and thins out.
float bank(vec3 p, out float heavy) {
	vec3 q = p / drop;
	float beside = max(abs(q.x) - 0.5 * wide / drop, 0.0);
	float up = max(q.y, 0.0);
	heavy = 1.5 * exp(-up * 8.5 - (beside * beside * 45.0 + q.z * q.z * 22.0));
	float along = max(abs(q.x - drift * (0.25 + up)) - 0.4 * wide / drop, 0.0), out_there = -q.z - 0.30 - 0.3 * up;
	return heavy + 0.11 * exp(-up * 2.4 - along * along * 2.6 - out_there * out_there * (out_there > 0.0 ? 1.9 : 7.0));
}

void fragment() {
	vec3 way = there - eye;
	float far = length(way);
	way /= far;
	vec3 slope = 1.0 / (abs(way) + 1e-5), half_box = box * 0.5;
	vec3 enter = -(eye - middle()) * sign(way) * slope - half_box * slope;
	float near = max(max(enter.x, max(enter.y, enter.z)), 0.0);
	vec4 behind = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, max(textureLod(scene_depth, SCREEN_UV, 0.0).r, 1e-7), 1.0);
	far = min(far, length(behind.xyz / behind.w));
	if (far <= near) {
		discard;
	}
	float angle = dot(back * sunward, way);
	vec3 skylight = max(open_light - sunlight * max(sunward.y, 0.0), vec3(0.0));
	float onward = 0.75 + 0.5 * angle * angle + 2.2 * pow(max(angle, 0.0), 10.0);
	float thick = 2.2 / pow(drop, 0.75);  // what a metre of the densest spray takes from a ray
	float long = (far - near) / float(steps), through = 1.0;
	vec3 light = vec3(0.0);
	float lit = 0.0;
	for (int i = 0; i < steps; i++) {
		vec3 p = eye + way * (near + long * (float(i) + 0.5));
		float heavy, smooth_part = bank(p, heavy);
		if (smooth_part < 0.004) {
			continue;
		}
		// Billows are born at the foot and roll outwards and up. Finer ones move faster.
		vec3 carried = vec3(drift * 1.4, 1.1, -1.6) * TIME;
		float puffs = textureLod(noise, (p - carried) / (drop * 0.55 + 6.0), 0.0).r * 0.62 + textureLod(noise, (p.zxy - carried.zxy * 1.9) / (drop * 0.17 + 3.0), 0.0).r * 0.38;
		float there_is = smooth_part * mix(0.15 + 1.7 * smoothstep(0.22, 0.86, puffs), 0.75 + 0.5 * puffs, clamp(heavy * 1.4, 0.0, 1.0));
		float lost = 1.0 - exp(-there_is * thick * long);
		float sunny = smoothstep(-2.0, 2.0, p.y - shade) * (0.30 + 0.70 * exp(-smooth_part * (1.6 - 0.6 * puffs)));
		light += through * lost * (sunlight * sunny * onward * 0.46 + skylight * (0.45 + 0.3 * puffs));
		lit += through * lost * smoothstep(-2.0, 2.0, p.y - shade);
		through *= 1.0 - lost;
	}
	// Every drop is a small prism: 41 to 42 degrees around the point opposite the sun.
	float ring = degrees(acos(clamp(-angle, -1.0, 1.0)));
	vec3 first = (vec3(ring) - vec3(42.0, 41.2, 40.4)) / 0.55, second = (vec3(ring) - vec3(50.6, 51.7, 53.0)) / 0.9;
	light += sunlight * lit * (0.22 * exp(-first * first) + 0.05 * exp(-second * second) + 0.02 * smoothstep(41.0, 38.0, ring));
	float cover = 1.0 - through;
	vec4 air = air_between(CAMERA_POSITION_WORLD, CAMERA_POSITION_WORLD + (transpose(back) * way) * mix(near, far, 0.4));
	ALBEDO = light * (1.0 - air.w) + air.rgb * cover;
	ALPHA = cover;
}
