// How much of the sky a place sees between trees and houses, 0 to 1, see shade.gd. For AO in fragment(), multiplied with what is there already.

global uniform sampler2D shade_map : filter_linear, repeat_disable;
global uniform vec4 shade_place;  // middle of the map in the world, 1 / metres that it covers

// normal: upright walls look at the place in front of them. Both in the world.
float sky_share(vec3 point, vec3 normal) {
	vec2 at = (point.xz + normal.xz * 1.5 - shade_place.xz) * shade_place.w;
	vec2 border = smoothstep(0.49, 0.40, abs(at));
	vec4 map = textureLod(shade_map, at + 0.5, 0.0);
	float up = clamp((point.y - shade_place.y - map.g) / max(map.b - map.g, 1.0), 0.0, 1.0);
	float share = mix(max(map.r, 0.14), 1.0, up * up);
	return mix(1.0, share, border.x * border.y * step(1e-6, shade_place.w));
}

// A pane in a court mirrors the wings across, not the sky above them. mirror: what across() found, from the point in the direction way.
vec4 stands_before(vec4 mirror, vec3 point, vec3 normal, vec3 way) {
	float level = max(length(way.xz), 0.05), far = 3.0, hidden = 0.0, shone = 1.0, before = 1.0;
	vec2 front = (point.xz + normal.xz * 1.2 - shade_place.xz) * shade_place.w + 0.5;
	for (int k = 0; k < 8; k++) {
		vec4 map = textureLod(shade_map, front + way.xz / level * far * shade_place.w, 0.0);
		float over = smoothstep(-0.3, 0.3 + far * 0.04, map.a + shade_place.y - point.y - way.y / level * far) * (1.0 - hidden);
		hidden += over;
		shone -= over * (1.0 - before);
		before = map.r;
		far *= 1.45;
	}
	vec2 border = smoothstep(0.49, 0.40, abs(front - 0.5));
	hidden *= border.x * border.y * step(1e-6, shade_place.w);
	return vec4(mirror.rgb * mix(1.0, shone, hidden), max(mirror.a, hidden));
}

// What sunny ground in front of an upright thing throws against it, as a share of the light on open land. Under trees there is little to throw.
float ground_share(vec3 point, vec3 normal) {
	vec2 at = (point.xz + normal.xz * 5.0 - shade_place.xz) * shade_place.w;
	vec2 border = smoothstep(0.49, 0.40, abs(at));
	float lit = mix(0.5, smoothstep(0.15, 0.7, textureLod(shade_map, at + 0.5, 0.0).r), border.x * border.y);
	return 0.15 * (0.5 - 0.5 * normal.y) * lit;
}

// How much sun gets down into grass, along from 0 at the root to 1 at the tip. The lower the sun (way to it), the more the blades stand in each other's shade and only the tips glow.
float sun_reach(float along, vec3 way) {
	float edge = 0.95 - 1.5 * way.y;
	return mix(smoothstep(edge - 0.30, edge + 0.25, along), 1.0, smoothstep(0.15, 0.65, way.y));
}
