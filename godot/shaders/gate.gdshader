shader_type spatial;
render_mode blend_premul_alpha, cull_disabled, fog_disabled;
// The glass doors of a house whose rooms are there: one sees into the hall, and from the hall out of it.
// Every leaf is a sheet 1 wide and 1 high that the game stretches. COLOR: the frame, alpha 1 for the sheet on the right as seen from outside.
#include "res://shaders/wall.gdshaderinc"
#include "gate.gdshaderinc"
#include "shade.gdshaderinc"

varying flat vec2 size;
varying flat vec2 spot;
varying vec3 world;

void vertex() {
	size = vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz));
	spot = MODEL_MATRIX[3].xz;
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 at = UV * size, pixel = max(fwidth(at), vec2(0.0005));
	float count = max(1.0, round(size.x / 1.15)), each = size.x / count, cell = min(floor(at.x / each), count - 1.0);
	bool on_right = COLOR.a > 0.5;
	float side = on_right ? (cell < 0.5 ? -1.0 : 0.0) : (cell > count - 1.5 ? 1.0 : 0.0);
	float number = hash(floor(spot * 3.0) + vec2(cell, 7.0));
	Leaf leaf = glass_leaf(vec2(at.x - (cell + 0.5) * each, at.y), vec2(each, size.y), pixel, number, side);
	vec3 n = normalize(FRONT_FACING ? NORMAL : -NORMAL), eye = normalize(VERTEX);
	float solid = max(leaf.frame, leaf.steel);
	vec3 up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	n = normalize(n + (cross(n, up) * (hash(vec2(cell, number * 91.0)) - 0.5) + up * (hash(vec2(cell + 5.0, number * 37.0)) - 0.5)) * 0.02 * (1.0 - solid));  // no two panes stand exactly alike
	float bent = 0.04 + 0.96 * pow(1.0 - clamp(-dot(eye, n), 0.0, 1.0), 5.0);  // what a pane throws back, on both of its faces
	float clear = (1.0 - solid) * (1.0 - leaf.stuck.a);
	ALBEDO = mix(leaf.stuck.rgb * leaf.stuck.a, mix(COLOR.rgb, vec3(0.45), leaf.steel), solid);
	ALPHA = 1.0 - clear * (1.0 - min(2.0 * bent, 1.0)) * 0.86;
	ROUGHNESS = mix(0.04, 0.4, 1.0 - clear);
	METALLIC = leaf.steel * 0.8;
	SPECULAR = mix(0.4, 0.72, clear);
	NORMAL = n;
	vec4 mirror = across(world, (INV_VIEW_MATRIX * vec4(reflect(eye, n), 0.0)).xyz, max(at.y, 0.0), 0.05);
	mirror.a *= clear;
	RADIANCE = mirror;
	AO = sky_share(world, mat3(INV_VIEW_MATRIX) * n);
}
