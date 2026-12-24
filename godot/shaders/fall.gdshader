shader_type spatial;
render_mode cull_disabled, depth_draw_opaque;
// Falling water. UV: metres across, seconds since the ledge. UV2: distance from the side (0 to 1), share of the way down.
// The pattern moves in time and not in metres, so it stretches by itself as the water gets faster.

uniform sampler3D noise : filter_linear, repeat_enable;

varying vec2 at;
varying vec2 where;

void vertex() {
	at = UV;
	where = UV2;
}

void fragment() {
	float t = at.y - TIME;
	// Threads, bundles of threads, and gusts of more or less water.
	float threads = texture(noise, vec3(at.x * 0.37, t * 0.55, 0.13)).g;
	float bundles = texture(noise, vec3(at.x * 0.075, t * 0.22, 0.47)).r;
	float gusts = texture(noise, vec3(at.x * 0.021, t * 0.13, 0.81)).r;
	float water = threads * 0.45 + bundles * 0.37 + gusts * 0.18;
	float down = clamp(where.y, 0.0, 1.0);
	// At the ledge the water is a smooth green sheet, further down it breaks up into white threads.
	float broken = smoothstep(0.0, 0.05, down);
	float cut = mix(-0.2, mix(0.36, 0.50, down), broken) + (1.0 - smoothstep(0.0, 0.32, where.x)) * 0.34;
	float body = smoothstep(cut - 0.10, cut + 0.16, water);
	vec3 white = mix(vec3(0.62, 0.68, 0.70), vec3(0.90, 0.92, 0.93), smoothstep(0.35, 0.8, water));
	ALBEDO = mix(vec3(0.20, 0.25, 0.25), white, clamp(broken * 1.1, 0.0, 1.0));
	ROUGHNESS = mix(0.08, 0.75, broken);
	SPECULAR = mix(0.5, 0.15, broken);
	BACKLIGHT = vec3(0.35, 0.38, 0.40) * broken;
	NORMAL = normalize(NORMAL + vec3(threads - 0.5, 0.0, 0.0) * 0.8);
	ALPHA = body * mix(0.90, 0.72, down) * smoothstep(0.0, 0.03, where.x + 0.02);
}
