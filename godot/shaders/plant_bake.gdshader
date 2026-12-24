shader_type spatial;
render_mode unshaded, cull_disabled;
// Takes the pictures for plant_far.gdshader. what: 0 colour, 1 direction of the leaves as seen from the camera, 2 shade.

uniform sampler2DArray leaves : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2DArray bark : source_color, filter_linear_mipmap, repeat_enable;
uniform int what = 0;

void fragment() {
	float layer = round(COLOR.r * 32.0);
	vec3 colour = texture(bark, vec3(UV, layer)).rgb;
	if (COLOR.a > 0.5) {
		vec4 leaf = texture(leaves, vec3(UV, layer));
		if (leaf.a < 0.4) {
			discard;
		}
		colour = leaf.rgb;
	}
	vec3 n = normalize(FRONT_FACING ? NORMAL : -NORMAL);
	ALBEDO = what == 0 ? colour : what == 1 ? n * 0.5 + 0.5 : COLOR.ggg;
}
