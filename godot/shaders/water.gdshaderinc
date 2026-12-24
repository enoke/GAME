// The surface of still and running water: a mirror at low angles, a window to the bed at steep ones, both broken by waves of many sizes.
// The mirror looks for land in the finished picture first, for what lies outside of it in the map of heights, and else sees the sky with its clouds.

#include "air.gdshaderinc"
#include "clouds.gdshaderinc"

uniform sampler2D wind_waves : filter_linear_mipmap_anisotropic, repeat_enable;  // the three pictures of worldgen/waves.py
uniform sampler2D stirred : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D patches : filter_linear_mipmap, repeat_enable;
uniform sampler2D heights : filter_linear, repeat_disable;
uniform sampler2D colours : source_color, filter_linear_mipmap, repeat_disable;
uniform bool has_colours = false;
uniform sampler2D scene_depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D scene_light : hint_screen_texture, filter_linear, repeat_disable;
uniform vec3 water_colour = vec3(0.015, 0.04, 0.04);  // linear, as seen from space
uniform float murk = 0.55;  // how quickly the bed disappears, per metre
uniform float breeze = 1.0;
uniform float grid_size = 1025.0;
uniform float grid_spacing = 60.0;
uniform float fringe = 0.0;  // how high the trees around a small water stand above the horizon, as a slope
uniform int search = 26;  // steps in the search for mirrored land
uniform int taps = 8;

global uniform vec3 open_light;

const vec2 WIND = vec2(7.0, 5.2);  // where it blows, as for the clouds

varying vec3 world;
varying vec2 tilt;  // slope of the surface towards x and z, as far as the picture can show it
varying float unseen;  // variance of all waves that are too small for it
varying float shine;  // share of the water that foam leaves open

vec2 on_grid(vec2 xz) {
	return (xz / grid_spacing + floor(grid_size * 0.5) + 0.5) / grid_size;
}

// One train of waves that runs with the wind. The slope that a smaller copy of the picture has lost is known from its square.
void _train(vec2 p, float tile, float turn, float strength, inout vec2 slope, inout float lost) {
	vec2 along = vec2(cos(turn), sin(turn)), across = vec2(-along.y, along.x);
	float speed = sqrt(9.81 * tile * 0.10 / TAU);
	vec4 wave = texture(wind_waves, vec2(dot(p, along) - speed * TIME, dot(p, across)) / tile + turn);
	vec2 s = (wave.xy * 2.0 - 1.0) * 4.0 * strength;
	slope += along * s.x + across * s.y;
	lost += max(wave.z * 8.0 * strength * strength - dot(s, s), 0.0);
}

// sheltered: 0 to 1, small near the shore. Gusts leave dark, rough patches and glassy lanes.
void add_wind(vec2 p, float sheltered, float swell, inout vec2 slope, inout float lost) {
	float blows = atan(WIND.y, WIND.x);
	vec2 drift = p - WIND * TIME * 0.25;
	vec2 lane = vec2(dot(drift, normalize(WIND)), dot(drift, normalize(vec2(-WIND.y, WIND.x))));
	float gust = texture(patches, lane / 730.0).r * 0.6 + texture(patches, lane / vec2(310.0, 190.0) + 0.3).g * 0.4;
	float strength = breeze * mix(0.25, 1.7, smoothstep(0.30, 0.72, gust)) * sheltered;
	_train(p, 2.3, blows + 0.35, 0.050 * strength, slope, lost);
	_train(p, 6.7, blows - 0.25, 0.055 * strength, slope, lost);
	_train(p, 21.0, blows + 0.14, 0.040 * strength * swell, slope, lost);
	_train(p, 67.0, blows - 0.40, 0.016 * strength * swell, slope, lost);
	_train(p, 0.62, blows + 0.10, 0.045 * strength, slope, lost);
	lost += 0.00003 + 0.0002 * strength;
}

// Light of what lies in one direction from a point on the water. spread: how far the unseen waves scatter the ray up and down.
vec3 _mirrored(vec3 from, vec3 ray, float spread, float dice, mat4 view, mat4 lens, mat4 unlens) {
	vec3 start = (view * vec4(from, 1.0)).xyz, way = mat3(view) * ray;
	float own = -start.z, t = 0.4, before = 0.0, found = -1.0, inside = 1.0;
	float grow = pow(3500.0 / 0.4, 1.0 / float(search));
	t *= mix(1.0, grow, dice);
	for (int i = 0; i < search; i++) {
		vec3 p = start + way * t;
		vec4 c = lens * vec4(p, 1.0);
		vec2 uv = c.xy / c.w * 0.5 + 0.5;
		uv.x = clamp(uv.x, 0.001, 0.999);
		if (c.w <= 0.0 || uv.y < 0.0 || uv.y > 1.0) {
			// Above the picture there is more sky, or land that has to be looked up.
			inside = c.w > 0.0 && textureLod(scene_depth, vec2(uv.x, 0.001), 0.0).r <= 1e-7 ? 1.0 : 0.0;
			break;
		}
		float deep = textureLod(scene_depth, uv, 0.0).r;
		vec4 s = unlens * vec4(uv * 2.0 - 1.0, deep, 1.0);
		float seen = deep > 1e-7 ? -s.z / s.w : 1e9;
		if (seen < -p.z && seen > own * 0.97) {
			// The surface lies between the last two places.
			float near = before, far = t;
			for (int k = 0; k < 5; k++) {
				float mid = (near + far) * 0.5;
				p = start + way * mid;
				c = lens * vec4(p, 1.0);
				uv = c.xy / c.w * 0.5 + 0.5;
				deep = textureLod(scene_depth, uv, 0.0).r;
				s = unlens * vec4(uv * 2.0 - 1.0, deep, 1.0);
				if (deep > 1e-7 && -s.z / s.w < -p.z) {
					far = mid;
				} else {
					near = mid;
				}
			}
			found = far;
			break;
		}
		before = t;
		t *= grow;
	}
	float away = found > 0.0 ? found : 3500.0;
	vec3 sum = vec3(0.0), open_way = vec3(0.0);
	float open = 0.0;
	if (inside > 0.5) {
		for (int k = 0; k < taps; k++) {
			float off = (float(k) + dice) / float(taps) * 2.0 - 1.0;
			vec3 r = ray;
			r.y = abs(r.y + spread * 1.6 * off * (0.45 + 0.55 * off * off));
			r = normalize(r);
			vec3 p = start + mat3(view) * r * away;
			vec4 c = lens * vec4(p, 1.0);
			vec2 uv = clamp(c.xy / c.w * 0.5 + 0.5, vec2(0.001), vec2(0.999));
			float deep = textureLod(scene_depth, uv, 0.0).r;
			vec4 s = unlens * vec4(uv * 2.0 - 1.0, max(deep, 1e-7), 1.0);
			if (deep <= 1e-7 || -s.z / s.w < own * 0.97) {
				open += 1.0;
				open_way += r;
			} else {
				vec4 air = air_between(from, from + r * min(length(s.xyz / s.w), 60000.0));
				sum += textureLod(scene_light, uv, 0.0).rgb * (1.0 - air.w) + air.rgb;
			}
		}
		open /= float(taps);
		sum /= float(taps);
	} else {
		// Outside of the picture the map of heights has to do. A ray that just grazes a ridge is partly blocked.
		float hidden = 0.0, walked = 45.0;
		for (int i = 0; i < 22; i++) {
			vec3 spot = from + ray * walked;
			float reach = 4.0 + walked * (0.012 + spread);
			float blocked = smoothstep(-reach, reach, textureLod(heights, on_grid(spot.xz), 0.0).r - spot.y);
			if (blocked > hidden) {
				vec3 seen = has_colours ? textureLod(colours, on_grid(spot.xz), 1.0).rgb : vec3(0.05, 0.065, 0.035);
				vec4 air = air_between(from, spot);
				sum = seen * open_light * 0.75 * (1.0 - air.w) + air.rgb;
				hidden = blocked;
				if (hidden > 0.98) {
					break;
				}
			}
			walked *= 1.35;
		}
		sum *= hidden;
		if (fringe > 0.0) {  // trees stand on no map
			float turn = atan(ray.z, ray.x), top = fringe * (0.55 + 0.9 * textureLod(patches, vec2(turn * 1.3, 0.37), 1.0).r);
			float blocked = smoothstep(-0.12, 0.12, top - ray.y / max(length(ray.xz), 0.05));
			sum = mix(sum, vec3(0.034, 0.046, 0.018) * open_light * 0.6, blocked);
			hidden = max(hidden, blocked);
		}
		open = 1.0 - hidden;
		open_way = ray;
	}
	if (open > 0.0) {
		vec3 up = normalize(open_way + vec3(0.0, 1e-4, 0.0));
		vec4 cloud = clouds_towards(from, up) * (1.0 - kind.a);
		sum += (sky_light(up) * (1.0 - cloud.a) + cloud.rgb) * open;
	}
	return sum;
}

// Everything that the eye gets from one point of the water, without the light that comes back out of it (that is body, a colour to be lit).
// deep: metres of water below the point. sight: view, lens and unlens matrices. uv: place in the picture.
void see_water(vec3 eye, float deep, float dice, vec2 uv, mat4 view, mat4 lens, mat4 unlens, out vec3 body, out vec3 glow, out vec3 normal) {
	vec3 look = world - eye;
	float away = length(look);
	look /= away;
	float flat_way = max(length(look.xz), 1e-4), sink = max(-look.y, 1e-4) / flat_way;
	vec2 onwards = look.xz / flat_way;
	// At low angles the front sides of the waves hide the backs, so the mirror leans towards the eye.
	float spread = sqrt(unseen * 0.5);
	vec2 slope = tilt + onwards * unseen * 0.5 / (sink + 0.8 * spread);
	slope += onwards * 2.0 * max(-dot(slope, onwards) - sink * 0.9, 0.0);
	normal = normalize(vec3(-slope.x, 1.0, -slope.y));
	float facing = clamp(dot(-look, normal), 0.0, 1.0);
	float share = 0.02 + 0.98 * pow(1.0 - facing, 5.0);
	vec3 ray = reflect(look, normal);
	ray.y = max(ray.y, 0.003);
	glow = _mirrored(world, normalize(ray), 1.7 * spread, dice, view, lens, unlens) * share;

	// The bed, seen through moving glass. Red light gets lost first, and all of it on the way down as well.
	vec2 bent = uv + (view * vec4(slope.x, 0.0, slope.y, 0.0)).xy * vec2(1.0, -1.0) * clamp(deep, 0.0, 2.0) * 0.25 / (1.0 + away * 0.5);
	float opened = textureLod(scene_depth, bent, 0.0).r;
	vec4 behind = unlens * vec4(bent * 2.0 - 1.0, max(opened, 1e-7), 1.0);
	if (-behind.z / behind.w < away * 0.5) {
		bent = uv;
	}
	float bend = sqrt(1.0 - (1.0 - look.y * look.y) / 1.77);
	vec3 hue = max(water_colour - 0.008, vec3(0.002));
	vec3 lose = murk * pow(vec3(max(hue.r, max(hue.g, hue.b))) / hue, vec3(0.4));
	vec3 kept = exp(-lose * deep * (1.0 / bend + 1.0) * 0.5);
	glow += textureLod(scene_light, bent, 0.0).rgb * kept * (1.0 - share);
	body = hue * (1.0 - kept) * (1.0 - share);
}

// Sunlight that comes back out of the water, and its glitter: the share of waves that stand just right to mirror the sun.
void glitter(vec3 to_sun_here, vec3 to_eye, vec3 light, inout vec3 diffuse, inout vec3 specular) {
	diffuse += light * max(to_sun_here.y, 0.0) / PI;
	vec3 between = normalize(to_sun_here + to_eye);
	if (between.y > 0.05 && to_sun_here.y > 0.0) {
		vec2 off = -between.xz / between.y - tilt;
		float wide = unseen + 0.00003;  // the sun is not a point
		float hit = exp(-dot(off, off) / wide) / (PI * wide);
		float share = 0.02 + 0.98 * pow(1.0 - clamp(dot(to_eye, between), 0.0, 1.0), 5.0);
		specular += shine * min(light / PI * share * hit / (4.0 * max(to_eye.y, 0.03) * pow(between.y, 4.0)), vec3(60.0));
	}
}
