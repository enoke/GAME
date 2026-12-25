shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled, depth_draw_never, depth_test_disabled, shadows_disabled, blend_premul_alpha;
// Lays the shade of clouds and the haze over everything solid in the finished picture, and darkens corners.

#include "air.gdshaderinc"

uniform sampler2D depth_texture : hint_depth_texture, repeat_disable, filter_nearest;
uniform float corners = 0.0;  // how dark they get
uniform float reach = 1.6;  // metres from which something still takes light away
uniform sampler2D heaps : filter_linear_mipmap, repeat_enable;  // the clouds, see clouds.gdshaderinc
uniform vec4 kind = vec4(0.0);
uniform vec3 to_sun = vec3(0.0, 1.0, 0.0);
uniform vec2 moved = vec2(0.0);
uniform float base = 1500.0;
uniform float thick = 1100.0;
uniform float span = 28000.0;
uniform float shaded = 1.0;  // what is left of the light where a cloud hides the sun

varying flat mat4 to_world;
varying flat mat4 to_view;

void vertex() {
	POSITION = vec4(VERTEX.xy, 0.5, 1.0);
	to_world = INV_VIEW_MATRIX;
	to_view = INV_PROJECTION_MATRIX;
}

// Where a pixel is, seen from the camera.
vec3 seen(vec2 uv) {
	float depth = max(textureLod(depth_texture, uv, 0.0).r, 1e-8);
	float far = 1.0 / (depth * to_view[2][3] + to_view[3][3]);
	return vec3((uv * 2.0 - 1.0) * vec2(to_view[0][0], to_view[1][1]) * far, -far);
}

// How much light a corner gets, 0 to 1. Reckoned from the depth alone: Godot's own way wants the normal of every pixel first and so draws all leaves twice, 4 ms under trees.
float corner(vec2 uv, vec2 pixel, vec2 e) {
	vec3 p = seen(uv);
	if (-p.z > 160.0) {
		return 1.0;
	}
	vec3 right = seen(uv + vec2(e.x, 0.0)) - p, left = p - seen(uv - vec2(e.x, 0.0));
	vec3 below = seen(uv + vec2(0.0, e.y)) - p, above = p - seen(uv - vec2(0.0, e.y));
	vec3 n = normalize(cross(abs(right.z) < abs(left.z) ? right : left, abs(below.z) < abs(above.z) ? below : above));
	n *= -sign(dot(n, p));
	vec2 wide = min(reach / (-p.z * to_view[1][1]) * 0.5 / e.y, 110.0) * e;
	float turn = mod(pixel.x, 2.0) * 0.785 + mod(pixel.y, 2.0) * 1.571;  // four neighbours look different ways and share what they see
	float hidden = 0.0;
	for (int i = 0; i < 8; i++) {
		float angle = float(i) * 2.4 + turn;
		vec3 v = seen(uv + vec2(cos(angle), sin(angle)) * wide * (float(i) + 0.6) / 8.0) - p;
		float d = dot(v, v);
		hidden += max(dot(v, n) / sqrt(d + 1e-6) - 0.08, 0.0) * max(1.0 - d / (reach * reach), 0.0);
	}
	hidden /= 8.0;
	hidden -= dFdxFine(hidden) * (mod(pixel.x, 2.0) - 0.5);
	hidden -= dFdyFine(hidden) * (mod(pixel.y, 2.0) - 0.5);
	return 1.0 - clamp(hidden * corners, 0.0, 0.85) * smoothstep(160.0, 90.0, -p.z);
}

// Whether a cloud stands between a place and the sun, 0 to 1.
float below_cloud(vec3 p, float level) {
	float up = base + 0.15 * thick - p.y;
	vec2 over = p.xz + to_sun.xz / max(to_sun.y, 0.06) * up - moved;
	return smoothstep(30.0, 330.0, dot(textureLod(heaps, over / span, level).rgb, kind.rgb) * thick) * step(0.0, up);
}

// Towards the sun haze glows, but not in the shade of a cloud. That makes beams between hills. A very low sun draws the shade out into stripes, so not then.
float glowing(vec3 eye, vec3 point) {
	vec3 way = point - eye;
	float away = length(way), ahead = smoothstep(0.5, 1.0, dot(way / away, to_sun)) * smoothstep(800.0, 3000.0, away) * exp(-away / 20000.0) * smoothstep(0.09, 0.17, to_sun.y);
	if (shaded > 0.99 || ahead < 0.01) {
		return 1.0;
	}
	return 1.0 - 0.6 * ahead * (below_cloud(eye + way * 0.35, 1.5) + below_cloud(eye + way * 0.65, 1.5) + below_cloud(eye + way * 0.95, 1.5)) / 3.0;
}

// Light on the land under broken clouds. Nearby the sun always shines, as if one had waited for it, since shade is dark there already and must not get darker.
float clouded(vec3 p, float away) {
	if (shaded > 0.99 || away < 250.0) {
		return 1.0;
	}
	return mix(1.0, shaded, below_cloud(p, 1.0) * smoothstep(250.0, 1100.0, away));
}

void fragment() {
	// On an edge the far side counts: its haze is the thicker one. The sky needs none, but a ridge before it does.
	float depth = textureLod(depth_texture, SCREEN_UV, 0.0).r;
	vec2 e = 1.0 / VIEWPORT_SIZE;
	for (int i = 0; i < 4; i++) {
		float beside = textureLod(depth_texture, SCREEN_UV + vec2(float(i % 2 * 2 - 1), float(i / 2 * 2 - 1)) * e * 0.75, 0.0).r;
		depth = depth <= 1e-8 ? beside : beside <= 1e-8 ? depth : min(depth, beside);
	}
	if (depth <= 1e-8) {
		discard;
	}
	vec4 spot = to_view * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	vec3 eye = to_world[3].xyz, point = (to_world * vec4(spot.xyz / spot.w, 1.0)).xyz;
	vec4 air = air_between(eye, point);
	float left = (1.0 - air.w) * clouded(point, distance(eye, point));
	ALBEDO = air.rgb * glowing(eye, point);
	ALPHA = 1.0 - (corners > 0.0 ? left * corner(SCREEN_UV, floor(FRAGCOORD.xy), e) : left);
}
