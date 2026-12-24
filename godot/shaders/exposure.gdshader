shader_type canvas_item;
render_mode unshaded, blend_add;
// Adds one frame to the sum. The frame was moved by whole pixels, which is undone here: what is left are patterns that stick to the screen, and they average out.

uniform sampler2D frame : repeat_disable, filter_nearest;
uniform ivec2 moved = ivec2(0);
uniform float share = 1.0;

void fragment() {
	COLOR = vec4(texelFetch(frame, ivec2(FRAGCOORD.xy) + moved, 0).rgb * share, 1.0);
}
