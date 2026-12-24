shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled, depth_draw_never, depth_test_disabled, shadows_disabled;
// Clouds between two heights above the sea, drawn over the finished picture and cut off by whatever stands in front.
// From a high mountain one looks down on them.

uniform sampler3D noise : filter_linear, repeat_enable;
uniform sampler2D depth_texture : hint_depth_texture, repeat_disable, filter_nearest;
uniform float cover = 0.4;      // share of the sky
uniform float base = 1500.0;    // metres above the sea
uniform float thick = 1100.0;
uniform float density = 1.0;
uniform float fading = 1.0;     // 0 when there is nothing to see
uniform int steps = 30;
uniform vec3 to_sun = vec3(0.0, 1.0, 0.0);
uniform vec3 sunlight = vec3(3.0);
uniform vec3 skylight = vec3(0.8);
uniform vec3 haze = vec3(0.6);   // colour of the air at the horizon
uniform float drift = 9.0;       // metres per second

varying flat mat4 to_world;
varying flat mat4 to_view;

void vertex() {
	POSITION = vec4(VERTEX.xy, 0.5, 1.0);
	to_world = INV_VIEW_MATRIX;
	to_view = INV_PROJECTION_MATRIX;
}

float amount(vec3 p, bool fine) {
	float h = (p.y - base) / thick;
	if (h <= 0.0 || h >= 1.0) return 0.0;
	p.xz += vec2(0.8, 0.6) * TIME * drift;
	// Large patches of more and less cloud, then heaps with a flat bottom and round tops.
	float patches = textureLod(noise, vec3(p.x / 31000.0, 0.31, p.z / 31000.0), 0.0).r;
	float here = clamp(cover * 1.25 - 0.12 + (patches - 0.5) * 0.55 * (1.0 - cover * 0.7), 0.0, 1.1);
	float heap = smoothstep(0.0, 0.10, h) * (1.0 - smoothstep(0.25, 1.0, h) * mix(1.0, 0.55, patches));
	float shape = textureLod(noise, p / vec3(6400.0, 3200.0, 6400.0), 0.0).r;
	float d = shape * heap - (1.0 - here);
	if (d <= 0.0) return 0.0;
	if (fine) {
		float crumbs = textureLod(noise, p / vec3(1300.0, 650.0, 1300.0), 0.0).g;
		d -= (1.0 - crumbs) * 0.16 * (1.0 - smoothstep(0.0, 0.35, d) * 0.7);
	}
	return clamp(d * 5.0, 0.0, 1.0);
}

// The way through the layer of heaps, and the light on it. Gives colour, share that is covered.
vec4 heaps(vec3 eye, vec3 way, float seen, float jump) {
	float up = way.y;
	float near = 0.0, far = 0.0;
	if (eye.y < base) {
		if (up < 0.004) return vec4(0.0);
		near = (base - eye.y) / up;
		far = (base + thick - eye.y) / up;
	} else if (eye.y > base + thick) {
		if (up > -0.004) return vec4(0.0);
		near = (eye.y - base - thick) / -up;
		far = (eye.y - base) / -up;
	} else {
		far = abs(up) < 1e-4 ? 60000.0 : (up > 0.0 ? base + thick - eye.y : base - eye.y) / up;
	}
	far = min(min(far, seen), 70000.0);
	near = max(near, 0.0);
	if (near >= far) return vec4(0.0);
	far = min(far, near + 9000.0);
	float step_length = (far - near) / float(steps);
	float t = near + step_length * jump;
	float through = 1.0, distance_seen = 0.0, weight = 0.0;
	vec3 light = vec3(0.0);
	float angle = dot(way, to_sun);
	float ahead = mix(0.80, 1.0, 0.5 + 0.5 * angle) + 1.4 * pow(max(angle, 0.0), 18.0);
	for (int i = 0; i < steps; i++) {
		vec3 p = eye + way * t;
		float d = amount(p, true);
		if (d > 0.001) {
			float over = amount(p + to_sun * 60.0, false) * 60.0 + amount(p + to_sun * 190.0, false) * 170.0 + amount(p + to_sun * 480.0, false) * 330.0;
			float lit = exp(-over * 0.0095) * 0.78 + 0.22 * exp(-over * 0.0018);
			float h = clamp((p.y - base) / thick, 0.0, 1.0);
			vec3 colour = sunlight * lit * ahead + skylight * mix(0.45, 1.0, sqrt(h));
			float hold = exp(-d * density * fading * step_length * 0.0125);
			light += through * (1.0 - hold) * colour;
			distance_seen += through * (1.0 - hold) * t;
			weight += through * (1.0 - hold);
			through *= hold;
			if (through < 0.02) break;
		}
		t += step_length;
	}
	if (weight < 0.003) return vec4(0.0);
	distance_seen /= weight;
	light /= weight;
	float air = 1.0 - exp(-distance_seen / 26000.0);
	return vec4(mix(light, haze, air), (1.0 - through) * (1.0 - smoothstep(30000.0, 66000.0, distance_seen)));
}

// Thin ice clouds high above everything.
float veil(vec3 eye, vec3 way) {
	if (way.y < 0.02) return 0.0;
	vec2 p = eye.xz + way.xz * (9000.0 - eye.y) / way.y + vec2(0.9, 0.2) * TIME * drift * 1.6;
	p = vec2(p.x * 0.9 + p.y * 0.44, p.y * 0.9 - p.x * 0.44);
	float bend = textureLod(noise, vec3(p / 60000.0, 0.7), 0.0).r;
	float large = textureLod(noise, vec3(p.x / 52000.0, 0.15, p.y / 30000.0 + bend * 0.3), 0.0).r;
	float threads = textureLod(noise, vec3(p.x / 21000.0 + bend * 0.5, 0.55, p.y / 2600.0 + bend), 0.0).r * 0.6 + textureLod(noise, vec3(p.x / 9000.0, 0.85, p.y / 1100.0 + bend * 2.0), 0.0).r * 0.4;
	return smoothstep(0.45, 1.0, large) * smoothstep(0.25, 0.95, threads) * 0.55 * smoothstep(0.02, 0.16, way.y) * smoothstep(8000.0, 6000.0, eye.y);
}

void fragment() {
	vec2 at = SCREEN_UV * 2.0 - 1.0;
	float depth = textureLod(depth_texture, SCREEN_UV, 0.0).r;
	vec4 spot = to_view * vec4(at, max(depth, 1e-9), 1.0);
	bool sky = depth <= 1e-8;
	float seen = sky ? 1e9 : length(spot.xyz / spot.w);
	vec4 ray = to_view * vec4(at, 1.0, 1.0);
	vec3 way = normalize((to_world * vec4(normalize(ray.xyz / ray.w), 0.0)).xyz);
	vec3 eye = to_world[3].xyz;
	float jump = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	vec4 low = heaps(eye, way, seen, jump);
	float high = sky ? veil(eye, way) : 0.0;
	float all = low.a + high * (1.0 - low.a);
	if (all < 0.003) discard;
	float angle = max(dot(way, to_sun), 0.0);
	vec3 ice = sunlight * (0.55 + 0.9 * pow(angle, 12.0)) + skylight * 0.5;
	ALBEDO = mix(ice, low.rgb, low.a / all);
	ALPHA = all;
}
