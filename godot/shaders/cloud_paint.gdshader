shader_type canvas_item;
render_mode unshaded, blend_disabled;
// Fills one strip of the map of all directions above the horizon. See clouds.gdshaderinc.

#include "clouds.gdshaderinc"

uniform vec2 map_size;
uniform vec3 eye;
uniform int steps = 200;

void fragment() {
	float jump = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	COLOR = heaps_towards(eye, cloud_map_way(FRAGCOORD.xy / map_size), 1e9, jump, steps);
}
