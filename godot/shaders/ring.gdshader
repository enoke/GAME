shader_type spatial;
render_mode cull_disabled;
// Land beyond the loaded squares. Every ring is a flat grid whose vertices read their height here.

uniform highp sampler2D heights : filter_linear, repeat_disable;
uniform sampler2D colours : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D wet : filter_linear_mipmap, repeat_disable;
uniform int size = 4096;
uniform float spacing = 16.0;
uniform float step_size = 16.0;
uniform vec2 centre;
uniform vec4 finer;  // west, north, east, south of the next finer ring
uniform int loaded[32];
const float SQUARE = 2048.0;

varying vec3 world;

float height_at(vec2 spot) {
	return texelFetch(heights, clamp(ivec2(round(spot / spacing)) + size / 2, ivec2(0), ivec2(size - 1)), 0).r;
}

bool covered(vec2 spot) {
	ivec2 at = ivec2(floor(spot / SQUARE)) + 16;
	return uint(at.x | at.y) < 32u && (uint(loaded[at.y]) >> uint(at.x) & 1u) == 1u;
}

bool all_covered(vec2 spot, float away) {
	return covered(spot + vec2(-away, -away)) && covered(spot + vec2(away, -away)) && covered(spot + vec2(-away, away)) && covered(spot + vec2(away, away));
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec2 odd = mod(round(world.xz / step_size), 2.0) * step_size;
	vec2 out_there = abs(world.xz - centre) / step_size;
	// Towards its edge a ring takes the shape of the next coarser one.
	float t = clamp((max(out_there.x, out_there.y) - 200.0) / 50.0, 0.0, 1.0);
	world.y = mix(height_at(world.xz), (height_at(world.xz - odd) + height_at(world.xz + odd)) * 0.5, t);
	if (all_covered(world.xz, step_size * 0.5)) {
		world.y -= 14.0 + step_size;
	}
	VERTEX = world;
	NORMAL = vec3(0.0, 1.0, 0.0);
	MODELVIEW_MATRIX = VIEW_MATRIX;
	MODELVIEW_NORMAL_MATRIX = mat3(VIEW_MATRIX);
}

float hash(vec2 p) {
	uvec2 q = uvec2(ivec2(floor(p))) * uvec2(1597334673u, 3812015801u);
	uint h = (q.x ^ q.y) * 1597334673u;
	return float(h ^ (h >> 16u)) / 4294967295.0;
}

float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	float half_side = float(size) * spacing * 0.5;
	bool inside = world.x > finer.x && world.z > finer.y && world.x < finer.z && world.z < finer.w;
	if (inside || max(abs(world.x), abs(world.z)) > half_side - spacing || all_covered(world.xz, 18.0)) {
		discard;
	}
	vec2 uv = world.xz / (2.0 * half_side) + 0.5;
	vec2 on_grid = uv + 0.5 / float(size);
	vec2 e = vec2(1.0 / float(size), 0.0);
	vec3 up = normalize(vec3(textureLod(heights, on_grid - e.xy, 0.0).r - textureLod(heights, on_grid + e.xy, 0.0).r, 2.0 * spacing,
			textureLod(heights, on_grid - e.yx, 0.0).r - textureLod(heights, on_grid + e.yx, 0.0).r));
	float away = distance(world, CAMERA_POSITION_WORLD);
	float grain = noise(world.xz / 47.0) * 0.55 + noise(world.xz / 13.0) * 0.45;
	grain = mix(grain, 0.5, smoothstep(2500.0, 9000.0, away));
	float water = smoothstep(0.35, 0.6, texture(wet, uv).r);
	vec3 colour = texture(colours, uv).rgb;
	vec2 ripple = (vec2(noise(world.xz / 60.0 + TIME * 0.05), noise(world.zx / 71.0 - TIME * 0.04)) - 0.5) * 0.03;
	up = normalize(mix(up, vec3(ripple.x, 1.0, ripple.y), water));
	ALBEDO = mix(colour * (0.84 + 0.32 * grain), colour * 0.55, water);
	NORMAL = normalize((VIEW_MATRIX * vec4(up, 0.0)).xyz);
	ROUGHNESS = mix(0.95, 0.16, water);
	SPECULAR = mix(0.2, 0.5, water);
}
