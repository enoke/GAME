shader_type canvas_item;
render_mode unshaded, blend_disabled;
// What lens, sensor and the camera's own processing add to a picture. Every part stays below the point where one could name it.

uniform sampler2D seen : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform float lines = 1080.0;      // height of the picture, so that a large one gets the same look
uniform float moment = 0.0;        // another pattern of grain in every picture
uniform float falloff = 0.13;      // light lost towards the corners, as the inverse square law wants it
uniform float crispness = 0.35;    // sharpening in the middle of the picture
uniform float corner_blur = 0.75;  // and what the corners lose instead
uniform float fringe = 0.65;       // pixels between red and blue in the outermost corner
uniform float clarity = 0.16;      // contrast between a spot and its surroundings
uniform float grain = 0.006;

const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);

float dice(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

// Close to a bell curve, mean 0 and width 1.
float speck(vec2 p) {
	return (dice(p) + dice(p + 71.7) + dice(p + 143.1) - 1.5) * 2.0;
}

void fragment() {
	float unit = mix(1.0, lines / 1080.0, 0.5);
	vec2 pixel = SCREEN_PIXEL_SIZE * unit;
	vec2 out_from = SCREEN_UV - 0.5;
	vec2 shape = vec2(SCREEN_PIXEL_SIZE.y / SCREEN_PIXEL_SIZE.x, 1.0);
	float r2 = dot(out_from * shape, out_from * shape) / (0.25 * dot(shape, shape));  // 1 in the corners

	vec3 colour = textureLod(seen, SCREEN_UV, 0.0).rgb;
	vec3 around = 0.25 * (textureLod(seen, SCREEN_UV + pixel * vec2(0.9, 0.4), 0.0).rgb + textureLod(seen, SCREEN_UV + pixel * vec2(-0.4, 0.9), 0.0).rgb
		+ textureLod(seen, SCREEN_UV + pixel * vec2(-0.9, -0.4), 0.0).rgb + textureLod(seen, SCREEN_UV + pixel * vec2(0.4, -0.9), 0.0).rgb);
	vec2 split = normalize(out_from + 1e-6) * SCREEN_PIXEL_SIZE * (lines / 1080.0) * fringe * 0.5 * r2 * sqrt(r2);
	vec3 sharp = colour + (colour - around) * mix(crispness, -corner_blur, r2 * r2);
	sharp.r += textureLod(seen, SCREEN_UV - split, 0.0).r - colour.r;
	sharp.b += textureLod(seen, SCREEN_UV + split, 0.0).b - colour.b;

	// Contrast with the surroundings, but no halo along the edge between a roof and the sky.
	float light = dot(sharp, LUMA);
	float wide = dot(textureLod(seen, SCREEN_UV, 4.0 + log2(lines / 1080.0)).rgb, LUMA) * 0.5 + dot(textureLod(seen, SCREEN_UV, 5.5 + log2(lines / 1080.0)).rgb, LUMA) * 0.5;
	float apart = light - wide;
	float lifted = light + apart * clarity / (1.0 + 30.0 * apart * apart) * smoothstep(0.0, 0.08, light) * smoothstep(1.0, 0.75, light);
	colour = max(sharp, 0.0) * lifted / max(light, 1e-3);

	// The glass takes light before the sensor sees it, so a white sky stays white.
	float taken = pow(1.0 + falloff * r2, -2.0 * 0.4545);
	colour *= mix(taken, 1.0, smoothstep(0.85, 1.0, light));

	vec2 spot = FRAGCOORD.xy + floor(vec2(moment * 977.0, fract(moment * 57.0) * 991.0));
	float coarse = speck(floor(spot / 1.7) + 311.0);
	float strength = grain * mix(0.5, 1.0, smoothstep(0.0, 0.25, light)) * mix(1.0, 0.35, smoothstep(0.5, 1.0, light));
	float noise = speck(spot) * 0.75 + coarse * 0.5;
	colour += strength * (noise + vec3(dice(spot + 17.0) - 0.5, 0.0, dice(spot + 29.0) - 0.5) * 0.9);
	COLOR = vec4(colour, 1.0);
}
