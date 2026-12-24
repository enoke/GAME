shader_type spatial;
render_mode unshaded, cull_disabled;
// Takes the pictures for plant_far.gdshader. what: 0 colour, 1 direction of the leaves as seen from the camera, 2 how much sky they see.

uniform sampler2DArray leaves : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2DArray bark : source_color, filter_linear_mipmap, repeat_enable;
uniform int what = 0;

void fragment() {
	float layer = round(COLOR.r * 64.0);
	vec3 colour = texture(bark, vec3(UV, layer)).rgb;
	if (COLOR.a > 0.5) {
		vec4 leaf = texture(leaves, vec3(UV, layer));
		vec2 size = vec2(textureSize(leaves, 0).xy);
		vec2 dx = dFdx(UV * size), dy = dFdy(UV * size);
		float small = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
		if (leaf.a * (1.0 + small * 0.25) < 0.45) {
			discard;
		}
		colour = leaf.rgb;
	}
	vec3 n = normalize(FRONT_FACING ? NORMAL : -NORMAL);
	ALBEDO = what == 0 ? colour : what == 1 ? n * 0.5 + 0.5 : COLOR.ggg;
}
