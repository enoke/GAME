shader_type canvas_item;
render_mode unshaded, blend_disabled;
// Shows the sum of the frames so far as a finished picture: the light is squeezed and goes through the table of worldgen/film.py, as in the game.

uniform sampler2D sum : repeat_disable, filter_linear;
uniform sampler3D film : repeat_disable, filter_linear;
uniform float share = 1.0;
uniform float white = 12.0;

void fragment() {
	vec3 light = max(textureLod(sum, SCREEN_UV, 0.0).rgb / share, 0.0);
	light = clamp(light * (1.0 + light / (white * white)) / (1.0 + light), 0.0, 1.0);
	light = mix(12.92 * light, 1.055 * pow(light, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), light));
	COLOR = vec4(textureLod(film, light, 0.0).rgb, 1.0);
}
