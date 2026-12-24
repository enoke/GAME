shader_type spatial;
render_mode blend_mix, cull_disabled, shadows_disabled;
// A lake is one flat rectangle. The depth map says where it is wet and how deep.

uniform sampler2D depth_map : filter_linear, repeat_disable;
uniform sampler2D ripples : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D heights : filter_linear, repeat_disable;
uniform sampler2D colours : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D scene_depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform bool has_colours = false;
uniform vec2 origin;       // world x, z of the first pixel
uniform float cell = 4.0;  // metres per pixel
uniform float deepest = 10.0;
uniform vec3 water_colour = vec3(0.015, 0.04, 0.04);  // linear, as seen from space
uniform float murk = 0.55;  // how quickly the bed disappears, per metre
uniform float wind = 1.0;
uniform float grid_size = 1025.0;
uniform float grid_spacing = 60.0;
uniform float land_light = 1.25;  // brightness of mirrored land

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec2 on_grid(vec2 xz) {
	return (xz / grid_spacing + floor(grid_size * 0.5) + 0.5) / grid_size;
}

void fragment() {
	vec2 size = vec2(textureSize(depth_map, 0));
	float code = texture(depth_map, ((world.xz - origin) / cell + 0.5) / size).r;
	if (code < 0.002) {
		discard;
	}
	float depth = code * code * deepest;
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 look = normalize(world - eye);
	float away = distance(world, eye);

	// Ripples: two crossing trains near the viewer, slow gusts that roughen patches far away.
	vec2 p = world.xz;
	vec2 small = texture(ripples, p / 3.1 + TIME * vec2(0.021, 0.013)).xy + texture(ripples, p.yx / 5.3 - TIME * vec2(0.011, 0.017)).xy - 1.0;
	vec2 large = texture(ripples, p / 27.0 + TIME * vec2(0.004, -0.003)).xy + texture(ripples, p.yx / 71.0 + TIME * vec2(-0.0016, 0.0021)).xy - 1.0;
	float gust = smoothstep(0.35, 0.65, texture(ripples, p / 640.0 + TIME * 0.0006).x);
	float calm = 1.0 / (1.0 + away * away / 40000.0);
	float sheltered = mix(0.35, 1.0, smoothstep(0.0, 4.0, depth));
	vec2 slope = (small * 0.17 * calm + large * 0.075) * mix(0.45, 1.25, gust) * sheltered * wind;
	vec3 normal = normalize(vec3(slope.x, 1.0, slope.y));

	// Reflection. Godot mirrors the sky; the land in front of it is found by walking along the ray over the height map.
	float facing = clamp(dot(-look, normal), 0.0, 1.0);
	float fresnel = 0.02 + 0.98 * pow(1.0 - facing, 5.0);
	vec3 mirror = reflect(look, normal);
	mirror.y = max(mirror.y, 0.004);
	mirror = normalize(mirror);
	float hidden = 0.0;
	vec3 land = vec3(0.0);
	float walked = 60.0;
	for (int i = 0; i < 26; i++) {
		vec3 spot = world + mirror * walked;
		// Soft test: a ray that just grazes a ridge is partly blocked. This hides the separate steps.
		float reach = 4.0 + walked * 0.012;
		float above = textureLod(heights, on_grid(spot.xz), 0.0).r - spot.y;
		float blocked = smoothstep(-reach, reach, above);
		if (blocked > hidden) {
			vec3 seen = has_colours ? textureLod(colours, on_grid(spot.xz), 1.0).rgb : vec3(0.05, 0.065, 0.035);
			// Distant land fades into the haze.
			land = mix(seen, vec3(0.12, 0.15, 0.19), 1.0 - exp(-walked * 0.00004)) * land_light;
			hidden = blocked;
			if (hidden > 0.98) {
				break;
			}
		}
		walked *= 1.24;
	}

	// The water itself: its colour covers the bed more the longer the light travels through it.
	float path = depth / max(sqrt(1.0 - (1.0 - look.y * look.y) / 1.77), 0.2);
	float cover = 1.0 - exp(-path * murk);
	float opened = texture(scene_depth, SCREEN_UV).r;
	vec4 bed = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, opened, 1.0);
	float gap = -bed.z / bed.w + VERTEX.z;
	float edge = clamp(gap * 2.5, 0.0, 1.0);

	// What is mirrored cannot enter the water, so the two shares add up to one. The satellite colour holds
	// a little mirrored sky as well, which is taken off here.
	float solid = 1.0 - (1.0 - cover) * (1.0 - fresnel);
	vec3 body = max(water_colour - 0.008, vec3(0.002)) * mix(1.2, 0.72, clamp(depth / 5.0, 0.0, 1.0));
	ALBEDO = body * (1.0 - fresnel) * cover / max(solid, 0.001);
	NORMAL = normalize((VIEW_MATRIX * vec4(normal, 0.0)).xyz);
	ROUGHNESS = mix(0.05, 0.22, smoothstep(30.0, 2500.0, away)) + gust * 0.05;
	SPECULAR = 0.35 * (1.0 - hidden);
	METALLIC = 0.0;
	EMISSION = land * fresnel * hidden / max(solid, 0.001);
	ALPHA = solid * edge;
}
