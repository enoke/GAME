shader_type spatial;
render_mode unshaded, fog_disabled, cull_disabled, depth_draw_never, depth_test_disabled, shadows_disabled, blend_premul_alpha;
// Draws the clouds over the finished picture and cuts them off by whatever stands in front. From below they come out of the map.
// From within, from above and for photographs every pixel looks for itself: from a high mountain one looks down on them.

#include "air.gdshaderinc"
#include "clouds.gdshaderinc"

uniform sampler2D depth_texture : hint_depth_texture, repeat_disable, filter_nearest;
uniform bool direct = false;
uniform int steps = 90;
uniform float moment = 0.0;  // another pattern in every frame, for pictures that add up many

varying flat mat4 to_world;
varying flat mat4 to_view;

void vertex() {
	POSITION = vec4(VERTEX.xy, 0.5, 1.0);
	to_world = INV_VIEW_MATRIX;
	to_view = INV_PROJECTION_MATRIX;
}

// The underside of a closed layer: thin places let more light through.
vec4 layer_towards(vec3 eye, vec3 way, float seen) {
	float away = (base - eye.y) / max(way.y, 0.004);
	if (way.y < 0.004 || away > seen) return vec4(0.0);
	vec2 p = eye.xz + way.xz * away - moved;
	float level = log2(max(away / way.y * 0.0011 / (span / 1024.0), 1.0));
	float thin = 0.5 - textureLod(heaps, p / span, level).a;
	float small = 0.5 - textureLod(heaps, p.yx / (span * 0.29) + 0.4, level + 1.8).a;
	float clear = exp(-away / sight);
	return vec4(sky_light(way) * (1.0 + (thin * 0.75 + small * 0.28) * clear), 1.0) * smoothstep(0.0, 120.0, seen - away);
}

void fragment() {
	vec2 at = SCREEN_UV * 2.0 - 1.0;
	float depth = textureLod(depth_texture, SCREEN_UV, 0.0).r;
	vec4 spot = to_view * vec4(at, max(depth, 1e-9), 1.0);
	bool open = depth <= 1e-8;
	float seen = open ? 1e9 : length(spot.xyz / spot.w);
	vec4 ray = to_view * vec4(at, 1.0, 1.0);
	vec3 way = normalize((to_world * vec4(normalize(ray.xyz / ray.w), 0.0)).xyz);
	vec3 eye = to_world[3].xyz;
	vec4 all = vec4(0.0);
	if (direct || eye.y > base - 60.0) {
		float jump = fract(52.9829189 * fract(dot(FRAGCOORD.xy + moment * 211.0, vec2(0.06711056, 0.00583715))));
		all = cloud_colours(heaps_towards(eye, way, seen, jump, steps));
		all += (open ? ice_towards(eye, way) : vec4(0.0)) * (1.0 - all.a);
	} else if (open) {
		all = clouds_towards(eye, way);
	} else if (seen * way.y > base - eye.y) {
		all = cloud_colours(heaps_known(eye, way)) * smoothstep(0.0, 120.0, seen - (base - eye.y) / way.y);
	}
	if (!open && all.a > 0.0) {  // before a mountain the haze in front of the cloud counts as well, and nothing shines through
		float cover = min(all.a / max(exp(-abs(base - eye.y) / max(abs(way.y), 0.004) / sight), 0.02), 1.0);
		all += vec4(sky_light(vec3(way.x, max(way.y, 0.0), way.z)), 1.0) * (cover - all.a);
	}
	if (kind.a > 0.0 && eye.y < base) {
		all = mix(all, layer_towards(eye, way, seen), kind.a * fading);
	}
	all *= air_misted(eye, eye + way * min(seen, 8000.0)).w;
	if (all.a < 0.002) {
		discard;
	}
	ALBEDO = all.rgb;
	ALPHA = all.a;
}
