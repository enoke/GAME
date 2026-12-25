shader_type canvas_item;
render_mode unshaded, blend_disabled;
// From heights seen from above to openness. Red: share of the sky that the ground sees. Green: height of the ground.
// Blue: height from which on nothing is in the way any more. Alpha: height of what stands there.

uniform sampler2D heights : filter_linear, repeat_disable;
uniform sampler2D ground : filter_linear, repeat_disable;  // without trees and houses, coarse
uniform float pixel = 0.5;

const float AWAY[5] = {2.0, 4.5, 9.0, 18.0, 34.0};

void fragment() {
	vec2 metre = SCREEN_PIXEL_SIZE / pixel;
	float here = textureLod(heights, UV, 0.0).r;
	float turn = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	vec2 cells = vec2(textureSize(ground, 0));
	float level = textureLod(ground, (UV * (cells - 1.0) + 0.5) / cells, 0.0).r;
	float covered = smoothstep(1.5, 4.0, here - level);
	level = mix(here, level, covered);
	// A gap between crowns is no pit: leaves hang high, and what stands close by on most sides are trees.
	float close = 0.0;
	for (int i = 0; i < 8; i++) {
		float a = (float(i) + turn) * TAU / 8.0;
		close += smoothstep(3.0, 6.0, max(textureLod(heights, UV + vec2(cos(a), sin(a)) * metre * AWAY[0], 0.0).r, textureLod(heights, UV + vec2(cos(a), sin(a)) * metre * AWAY[1], 0.0).r) - level) / 8.0;
	}
	covered = max(covered, smoothstep(0.45, 0.80, close));
	float seen = 0.0, tops = 0.0;
	for (int i = 0; i < 12; i++) {
		float a = (float(i) + turn) * TAU / 12.0, steepest = 0.0, top = 0.0;
		vec2 way = vec2(cos(a), sin(a)) * metre;
		for (int k = 0; k < 5; k++) {
			float high = textureLod(heights, UV + way * AWAY[k], 0.0).r - level;
			// Under a crown light comes in from the side, between the branches of its neighbours too.
			steepest = max(steepest, (high - 0.6) / AWAY[k] * (k < 2 ? 1.0 - 0.85 * covered : 1.0));
			top = max(top, high);
		}
		seen += 1.0 - steepest * steepest / (1.0 + steepest * steepest);
		tops += top;
	}
	seen = seen / 12.0 * mix(1.0, 0.6, covered);
	COLOR = vec4(seen, level, level + max(max(tops / 12.0, here - level), 1.0), here);
}
