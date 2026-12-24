shader_type spatial;
render_mode cull_disabled;
// Trees up close. Bark and leaves share one mesh: COLOR holds layer/32, shade, swing, and 1 for leaves.

global uniform vec3 viewer;
global uniform vec3 wind;  // x and z push, y is the strength of gusts
uniform sampler2DArray leaves : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2DArray bark : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec2 span = vec2(-1.0, 60.0);  // shown from this distance to that distance
uniform float soft = 7.0;

varying vec2 gone;  // share that is not there yet, and share that is gone already
varying flat vec3 tint;

float speckle(vec2 p) {
	return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715))));
}

void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	float away = distance(foot, viewer);
	gone = vec2(1.0 - smoothstep(span.x - soft, span.x, away), smoothstep(span.y - soft, span.y, away));
	if (max(gone.x, gone.y) > 0.999) {
		VERTEX = vec3(0.0, -1e4, 0.0);
	} else {
		float sway = COLOR.b;
		vec3 at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		float slow = sin(TIME * 0.9 + foot.x * 0.11 + foot.z * 0.07) + 0.5 * sin(TIME * 1.7 + foot.x * 0.31);
		float fast = sin(TIME * 4.1 + at.x * 1.9 + at.y * 1.3 + at.z * 2.3);
		vec3 push = vec3(wind.x, 0.0, wind.z) * (0.6 + 0.4 * slow) * sway * (0.015 * max(at.y - foot.y, 0.0) + 0.03);
		push += NORMAL * fast * sway * COLOR.a * 0.02 * wind.y;
		VERTEX += (transpose(mat3(MODEL_MATRIX)) * push) / max(dot(MODEL_MATRIX[1].xyz, MODEL_MATRIX[1].xyz), 1e-4);
	}
	tint = INSTANCE_CUSTOM.rgb;
}

void fragment() {
	// The two models that take turns share one pattern, so together they fill every pixel once.
	float grain = speckle(FRAGCOORD.xy);
	if (grain < gone.y || grain > 1.0 - gone.x) {
		discard;
	}
	float layer = round(COLOR.r * 32.0);
	vec3 colour;
	if (COLOR.a > 0.5) {
		vec4 leaf = texture(leaves, vec3(UV, layer));
		// Small copies of the picture lose thin leaves, so they count for more the smaller it gets.
		vec2 size = vec2(textureSize(leaves, 0).xy);
		vec2 dx = dFdx(UV * size), dy = dFdy(UV * size);
		float level = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
		ALPHA = clamp((leaf.a * (1.0 + level * 0.30) - 0.42) / max(fwidth(leaf.a), 0.08) + 0.5, 0.0, 1.0);
		ALPHA_SCISSOR_THRESHOLD = 0.5;
		colour = leaf.rgb * tint;
		// Light shines through leaves.
		BACKLIGHT = colour * vec3(0.85, 1.0, 0.45) * 0.45;
		ROUGHNESS = 0.62;
		SPECULAR = 0.22;
	} else {
		colour = texture(bark, vec3(UV, layer)).rgb;
		ROUGHNESS = 0.95;
		SPECULAR = 0.15;
	}
	float shade = COLOR.g;
	ALBEDO = colour * mix(0.45, 1.0, shade);
	AO = shade;
	AO_LIGHT_AFFECT = 0.35;
	// The normals describe the crown and not the single card, so they must not flip with the side one sees.
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
}
