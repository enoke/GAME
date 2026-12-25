shader_type spatial;
// Distant terrain. The grid is flat and every vertex reads its height here.

uniform sampler2D heights : filter_nearest, repeat_disable;
uniform int grid_size = 1025;
uniform float spacing = 60.0;
uniform float near_half = 2048.0;
uniform float snow_line = 1000.0;
uniform bool has_colours = false;
uniform sampler2D colours : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 low_colour : source_color = vec3(0.20, 0.24, 0.11);
uniform vec3 high_colour : source_color = vec3(0.27, 0.25, 0.19);
uniform vec3 rock_colour : source_color = vec3(0.17, 0.16, 0.15);
uniform vec3 snow_colour : source_color = vec3(0.86, 0.89, 0.93);

varying vec3 world;
varying vec3 ground_normal;

float height_at(ivec2 cell) {
	return texelFetch(heights, clamp(cell, ivec2(0), ivec2(grid_size - 1)), 0).r;
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	ivec2 cell = ivec2(round(world.xz / spacing)) + ivec2(grid_size / 2);
	world.y = height_at(cell);
	float dx = height_at(cell + ivec2(1, 0)) - height_at(cell - ivec2(1, 0));
	float dz = height_at(cell + ivec2(0, 1)) - height_at(cell - ivec2(0, 1));
	ground_normal = normalize(vec3(-dx, 2.0 * spacing, -dz));
	// Stay below the detailed terrain where the two overlap.
	if (max(abs(world.x), abs(world.z)) < near_half - spacing) {
		world.y -= 12.0;
	}
	VERTEX = world;
	NORMAL = ground_normal;
	MODELVIEW_MATRIX = VIEW_MATRIX;
	MODELVIEW_NORMAL_MATRIX = mat3(VIEW_MATRIX);
}

float hash(vec2 p) {
	// Whole numbers, because a sine this steep differs between neighbouring cells and shows as squares.
	uvec2 q = uvec2(ivec2(floor(p))) * uvec2(1597334673u, 3812015801u);
	uint h = (q.x ^ q.y) * 1597334673u;
	return float(h ^ (h >> 16u)) / 4294967295.0;
}

float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

#include "far_land.gdshaderinc"

void fragment() {
	if (max(abs(world.x), abs(world.z)) < near_half - 2.0 * spacing) {
		discard;
	}
	float grain = noise(world.xz / 90.0) * 0.6 + noise(world.xz / 23.0) * 0.4;
	float slope = 1.0 - normalize(ground_normal).y;
	vec3 colour = mix(low_colour, high_colour, smoothstep(60.0, 600.0, world.y + grain * 150.0));
	colour = mix(colour, rock_colour, smoothstep(0.06, 0.22, slope + (grain - 0.5) * 0.08));
	if (has_colours) {
		vec2 uv = (world.xz / spacing + float(grid_size / 2) + 0.5) / float(grid_size);
		// Shift the lookup a little, so the 60 m cells of the image do not show as a grid.
		uv += (vec2(noise(world.xz / 41.0), noise(world.zx / 37.0 + 9.0)) - 0.5) * 0.9 / float(grid_size);
		vec3 up = normalize(ground_normal), colour = texture(colours, uv).rgb;
		float pixel = max(length(dFdx(world.xz)), length(dFdy(world.xz)));
		float wood = far_land(world, pixel, 260.0, up, colour);
		ALBEDO = colour;
		NORMAL = normalize(mat3(VIEW_MATRIX) * up);
		ROUGHNESS = 0.95;
		SPECULAR = mix(0.2, 0.06, wood);
	} else {
	float snow = smoothstep(snow_line - 120.0, snow_line + 120.0, world.y + (grain - 0.5) * 260.0) * (1.0 - smoothstep(0.25, 0.5, slope));
	ALBEDO = mix(colour * (0.8 + 0.4 * grain), snow_colour, snow);
	ROUGHNESS = 0.95;
	SPECULAR = 0.2;
	}
}
