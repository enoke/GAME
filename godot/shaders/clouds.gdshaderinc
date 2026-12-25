// Clouds: heaps between two heights, one closed layer, and ice high above. Used by the pass over the picture, by the sky for mirrors, and by the
// painter that fills a map of all directions, a strip in every frame.
// What a cloud sends to the eye is kept as shares of three lights (sun, sky, ground), so the colours can change at once while the map is older.

uniform sampler3D lumps : filter_linear, repeat_enable;
uniform sampler2D heaps : filter_linear_mipmap, repeat_enable;
uniform sampler2D ice : filter_linear_mipmap, repeat_enable;
uniform sampler2D map_a : filter_linear, repeat_enable;
uniform sampler2D map_b : filter_linear, repeat_enable;
uniform vec4 kind = vec4(0.0, 1.0, 0.0, 0.0);  // which of the maps of heaps counts; the last one is the closed layer
uniform float base = 1500.0;    // metres above the sea
uniform float thick = 1100.0;
uniform float span = 28000.0;   // metres until the heaps repeat
uniform float fading = 1.0;     // 0 when there is nothing to see
uniform float icy = 0.5;
uniform vec3 to_sun = vec3(0.0, 1.0, 0.0);
uniform vec3 sunlight = vec3(3.0);  // on a white sheet: from the sun, from the whole sky, from the ground
uniform vec3 skylight = vec3(0.8);
uniform vec3 groundlight = vec3(0.3);
uniform vec2 moved = vec2(0.0);  // metres that the wind has carried the clouds
uniform vec3 eye_a = vec3(0.0);  // from where a map was painted, and how far the clouds had moved
uniform vec3 eye_b = vec3(0.0);
uniform vec2 moved_a = vec2(0.0);
uniform vec2 moved_b = vec2(0.0);
uniform float newer = 0.0;  // share of map b
uniform float sight = 20000.0;  // metres on the way to the clouds in which haze hides them to a third

const float RISE = 1.6;  // the map is finer near the horizon

vec2 cloud_map_place(vec3 way) {
	return vec2(atan(way.z, way.x) / TAU + 0.5, pow(asin(clamp(way.y, 0.0, 1.0)) / (0.5 * PI), 1.0 / RISE));
}

vec3 cloud_map_way(vec2 place) {
	float turn = (place.x - 0.5) * TAU, rise = pow(place.y, RISE) * 0.5 * PI;
	return vec3(cos(turn) * cos(rise), sin(rise), sin(turn) * cos(rise));
}

const float THICKNESS = 0.055;  // what a metre of full cloud takes from a ray

// Metres below the surface of the cloud, negative outside. Domes stand on a common flat base; lumps of three sizes push their surface in and out.
float _depth_in_cloud(vec3 p, int fine, out float soft) {
	float h = p.y - base;
	vec2 over = p.xz - moved;
	soft = 0.0;
	vec3 q = vec3(over.x, h * 1.15, over.y);
	vec2 bend = textureLod(lumps, q / 2900.0, 0.0).rg;
	vec2 fray = fine > 0 ? textureLod(lumps, q.yxz / 640.0, 0.0).rg - vec2(0.8, 0.5) : vec2(0.0);
	vec4 map = textureLod(heaps, (over + fray.gr * vec2(110.0, 200.0) + (bend.g - 0.5) * 160.0) / span, 0.0);
	float top = max(dot(map.rgb, kind.rgb), kind.a * (0.25 + 0.55 * map.a)) * thick;
	if (top < 10.0) return -1e3;
	float rough = clamp(top, 110.0, 420.0);
	q += (bend.g - 0.5) * 260.0;
	float inside = top - h + (textureLod(lumps, q / 1500.0, 0.0).r - 0.80) * rough * 2.2;
	if (fine > 0 && inside > -rough * 0.6) {
		inside += (textureLod(lumps, q.zxy / 410.0, 0.0).r - 0.80) * rough * 1.1;
		if (fine > 1) {
			vec2 small = textureLod(lumps, q.yzx / 125.0, 0.0).rg;
			inside += (small.r - 0.80) * rough * 0.30 + (small.g - 0.5) * rough * 0.10;
		}
	}
	// Small clouds are thin veils of drops that are just coming or going.
	soft = (24.0 + 85.0 * bend.g * bend.g) * mix(3.0, 1.0, smoothstep(60.0, 420.0, top));
	// The base is flat, only a little frayed.
	return min(inside, (h - bend.r * 60.0 + 20.0) * 1.5);
}

// How much of a stretch of this length around a place lies in cloud, 0 to 1.
float _share_in_cloud(vec3 p, int fine, float long) {
	float h = p.y - base;
	if (h < 0.0 || h > thick * 1.25) return 0.0;
	float soft, inside = _depth_in_cloud(p, fine, soft);
	return clamp(inside / max(long * 1.3, soft) + 0.4, 0.0, 1.0);
}

// Shares of sunlight, skylight and light from the ground, and how much is covered. All of it already multiplied by the cover, and less the farther away,
// because haze lies before it.
vec4 heaps_towards(vec3 eye, vec3 way, float seen, float jump, int steps) {
	float up = way.y, near = 0.0, far = 0.0;
	float low = base, high = base + thick * 1.25;
	if (eye.y < low) {
		if (up < 0.004) return vec4(0.0);
		near = (low - eye.y) / up;
		far = (high - eye.y) / up;
	} else if (eye.y > high) {
		if (up > -0.004) return vec4(0.0);
		near = (eye.y - high) / -up;
		far = (eye.y - low) / -up;
	} else {
		far = abs(up) < 1e-4 ? 60000.0 : (up > 0.0 ? high - eye.y : low - eye.y) / up;
	}
	far = min(min(far, seen), 70000.0);
	if (near >= far) return vec4(0.0);
	float t = near, through = 1.0;
	vec4 light = vec4(0.0);
	float angle = dot(way, to_sun);
	// Drops throw most light onwards: rims glow against the sun.
	float ahead = 0.75 + 0.25 * angle + 2.6 * pow(max(angle, 0.0), 24.0) + 0.7 * pow(max(angle, 0.0), 5.0);
	float least = max((far - near) / float(steps) * 0.12, 9.0);
	t += least * jump;
	for (int i = 0; i < steps && t < far; i++) {
		float reach = max(least, t * 0.0016);
		vec3 p = eye + way * t;
		// Wide around there is nothing.
		if (kind.a < 0.5 && dot(textureLod(heaps, (p.xz - moved) / span, 4.0).rgb, kind.rgb) < 0.004) {
			t += max(230.0, t * 0.012);
			continue;
		}
		float soft, inside = _depth_in_cloud(p, t < 12000.0 ? 2 : 1, soft);
		if (inside <= 0.0) {
			t += clamp(-inside * 0.45, reach, max(60.0, t * 0.012));  // from far away the way through the layer is long
			continue;
		}
		float d = min(inside / soft, 1.0);
		float over = 0.0, from = 0.0;
		for (int k = 0; k < 5; k++) {
			float to = 24.0 * pow(2.25, float(k));
			over += _share_in_cloud(p + to_sun * mix(from, to, 0.5), k < 2 ? 2 : k < 3 ? 1 : 0, to - from) * (to - from);
			from = to;
		}
		over *= THICKNESS;
		float h = clamp((p.y - base) / 600.0, 0.0, 1.0);
		vec3 share = vec3(0.55 * exp(-over * 0.9) * ahead + 0.45 * exp(-over * 0.20) + 0.12 * exp(-over * 0.035), mix(0.22, 0.85, sqrt(h)), 0.65 * (1.0 - h));
		float hold = exp(-d * THICKNESS * reach);
		light += through * (1.0 - hold) * exp(-t / sight) * vec4(share, 1.0);
		through *= hold;
		if (through < 0.015) break;
		t += reach;
	}
	return light;
}

// A map was painted from another place and at another time. Clouds are about as far as their base.
vec4 _old_map(sampler2D map, vec3 eye, vec3 way, vec3 was, vec2 then) {
	float away = (base + thick * 0.15 - eye.y) / max(way.y, 0.004);
	vec3 p = eye + way * away - vec3(moved.x - then.x, 0.0, moved.y - then.y) - was;
	vec2 at = cloud_map_place(normalize(p));
	float half_pixel = 0.5 / float(textureSize(map, 0).y);
	return textureLod(map, vec2(at.x, clamp(at.y, half_pixel, 1.0 - half_pixel)), 0.0);
}

// Threads of ice, nine kilometres up. Bright around the sun.
vec4 ice_towards(vec3 eye, vec3 way) {
	if (way.y < 0.02 || icy <= 0.0) return vec4(0.0);
	float away = (9500.0 - eye.y) / way.y;
	vec2 p = eye.xz + way.xz * away - moved * 1.7;
	p = vec2(p.x * 0.9 + p.y * 0.44, p.y * 0.9 - p.x * 0.44);
	float level = log2(max(away / way.y * 0.0011 / (62000.0 / float(textureSize(ice, 0).x)), 1.0));
	float threads = textureLod(ice, p / 62000.0, level).r * 0.8 + textureLod(ice, p.yx / 151000.0 + 0.3, max(level - 1.2, 1.0)).r * (0.1 + 1.2 * textureLod(ice, (p + vec2(9000.0, 31000.0)) / 21000.0, level + 1.6).r) * 0.6;
	float cover = clamp(threads, 0.0, 1.0) * icy * smoothstep(0.02, 0.14, way.y) * smoothstep(9000.0, 7000.0, eye.y);
	float angle = max(dot(way, to_sun), 0.0);
	return vec4(sunlight * (0.32 + 0.35 * pow(angle, 6.0) + 0.9 * pow(angle, 40.0)) + skylight * 0.4, 1.0) * cover;
}

vec4 cloud_colours(vec4 shares) {
	return vec4(sunlight * shares.r + skylight * shares.g + groundlight * shares.b, shares.a) * fading;
}

// The same as heaps_towards(), from the map.
vec4 heaps_known(vec3 eye, vec3 way) {
	vec4 low = newer < 1.0 ? _old_map(map_a, eye, way, eye_a, moved_a) : vec4(0.0);
	return newer > 0.0 ? mix(low, _old_map(map_b, eye, way, eye_b, moved_b), newer) : low;
}

// Everything above the eye, from the map. Colour times cover, and cover.
vec4 clouds_towards(vec3 eye, vec3 way) {
	vec4 above = ice_towards(eye, way);
	if (way.y > 0.004 && eye.y < base) {
		vec4 low = cloud_colours(heaps_known(eye, way));
		above = low + above * (1.0 - low.a);
	}
	return above;
}
