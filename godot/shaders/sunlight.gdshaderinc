// Light as the engine itself reckons it (Burley, GGX), but with the shadow of the sun evened out over four pixels.
// The soft edge of a shadow is felt with few samples, turned from pixel to pixel, which shows as a cloth of dots on smooth walls. The four
// pixels of a quad turn them by a quarter each: their mean is nearly smooth and costs nothing.
// fragment() ends with `polish = SPECULAR;`, light() cannot read that by itself.
varying float polish;

float schlick(float x) {
	float m = clamp(1.0 - x, 0.0, 1.0);
	return m * m * m * m * m;
}

void light() {
	float open = ATTENUATION;
	if (LIGHT_IS_DIRECTIONAL) {
		vec2 other = 0.5 - mod(floor(FRAGCOORD.xy), 2.0);  // half the way to the other pixel of the pair
		open += dFdxFine(open) * other.x;
		open += dFdyFine(open) * other.y;
		open = clamp(open, 0.0, 1.0);
	}
	vec3 between = normalize(LIGHT + VIEW);
	float nl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	float nv = max(abs(dot(NORMAL, VIEW)), 1e-4);
	float nh = clamp(dot(NORMAL, between), 0.0, 1.0);
	float lh = clamp(dot(LIGHT, between), 0.0, 1.0);
	float bend = 2.0 * lh * lh * ROUGHNESS - 0.5;
	DIFFUSE_LIGHT += LIGHT_COLOR * (open * nl / PI * (1.0 + bend * schlick(nl)) * (1.0 + bend * schlick(nv)));
	float a = max(ROUGHNESS * ROUGHNESS, 0.002);
	float spread = a / (1.0 - nh * nh + a * a * nh * nh);
	float hidden = 0.5 / mix(2.0 * nl * nv, nl + nv, a);
	vec3 f0 = mix(vec3(0.16 * polish * polish), ALBEDO, METALLIC);
	vec3 mirror = f0 + (clamp(dot(f0, vec3(16.5)), METALLIC, 1.0) - f0) * schlick(lh);
	SPECULAR_LIGHT += LIGHT_COLOR * SPECULAR_AMOUNT * mirror * (open * nl / PI * spread * spread * hidden);
}
