shader_type spatial;
render_mode cull_disabled;
// Asphalt with lane markings, and railway tracks. UV: metres across from the middle, metres along.
// CUSTOM0: width, metres to the next junction, style (see roads.py), whether pedestrians cross here.

uniform sampler2D albedo_height : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_rough : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D stones : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D slabs : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D slabs_bump : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;

varying flat float width;
varying float junction;
varying flat int style;
varying flat float crossed;
varying vec3 world;

float hash(vec2 p) {
	uvec2 q = uvec2(ivec2(floor(p))) * uvec2(1597334673u, 3812015801u);
	uint h = (q.x ^ q.y) * 1597334673u;
	return float(h ^ (h >> 16u)) / 4294967295.0;
}

float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	width = CUSTOM0.x;
	junction = CUSTOM0.y;
	style = int(CUSTOM0.z + 0.5);
	crossed = CUSTOM0.w;
	vec4 at = MODEL_MATRIX * vec4(VERTEX, 1.0);
	world = at.xyz;
	vec3 seen = (VIEW_MATRIX * at).xyz;
	// Closer to the eye on the same line of sight: the ground below is coarser from far away and must not cover the road.
	float away = length(seen);
	seen *= 1.0 - clamp(away * 0.004, 0.02, 1.6) / max(away, 2.0);
	VERTEX = seen;
	NORMAL = mat3(VIEW_MATRIX) * vec3(0.0, 1.0, 0.0);
	MODELVIEW_MATRIX = mat4(1.0);
	MODELVIEW_NORMAL_MATRIX = mat3(1.0);
}

float band(float x, float centre_line, float half_width, float blur) {
	return smoothstep(half_width + blur, half_width - blur, abs(x - centre_line)) * min(1.0, half_width / max(blur, 0.001));
}

void fragment() {
	float x = UV.x, y = UV.y, side = width * 0.5;
	vec2 grain = vec2(fwidth(x), fwidth(y)) * 0.7 + 0.004;
	vec4 bump = texture(normal_rough, world.xz / 2.6);
	vec3 colour = texture(albedo_height, world.xz / 2.6).rgb / 0.30;
	float rough = bump.a;
	vec3 tilt = vec3(bump.r * 2.0 - 1.0, bump.b * 2.0 - 1.0, bump.g * 2.0 - 1.0);
	if (style == 4) {
		// Ballast, sleepers and two rails of the 1067 mm gauge.
		vec3 bed = texture(stones, world.xz / 1.7).rgb / 0.30 * vec3(0.17, 0.155, 0.14);
		float sleeper = band(fract(y / 0.6) - 0.5, 0.0, 0.2, grain.y / 0.6) * step(abs(x), 1.05);
		bed = mix(bed, vec3(0.26, 0.25, 0.235) * (0.8 + 0.4 * noise(world.xz * 4.0)), sleeper);
		float rail = band(abs(x), 0.567, 0.04, grain.x);
		ALBEDO = mix(bed, vec3(0.32, 0.31, 0.30), rail);
		METALLIC = rail * 0.8;
		ROUGHNESS = mix(0.95, 0.3, rail);
		SPECULAR = 0.3;
	} else if (style == 5) {
		// A pavement for walkers: a kerb, then slabs of grey with bands of brick red.
		bump = texture(slabs_bump, vec2(x, y) / 1.8);
		tilt = vec3(bump.r * 2.0 - 1.0, 1.0, bump.b * 2.0 - 1.0) * 0.5;
		vec3 slab = texture(slabs, vec2(x, y) / 1.8).rgb / 0.30;
		float quarter = hash(floor(world.xz / 260.0));
		vec3 paint = quarter < 0.4 ? vec3(0.21, 0.195, 0.18) : quarter < 0.75 ? vec3(0.23, 0.13, 0.10) : vec3(0.19, 0.175, 0.15);
		colour = slab * paint * (0.85 + 0.3 * noise(world.xz / 3.0));
		float guide = band(x, 1.35, 0.15, grain.x);  // the yellow line of studs for the blind
		colour = mix(colour, vec3(0.42, 0.29, 0.05) * (0.8 + 0.3 * step(0.5, fract(y / 0.075)) * smoothstep(0.05, 0.01, grain.y)), guide * step(0.55, quarter));
		float kerb = smoothstep(0.2 + grain.x, 0.2 - grain.x, x);
		colour = mix(colour, vec3(0.30, 0.295, 0.28) * (0.85 + 0.3 * noise(world.xz * 1.7)) * (0.75 + 0.25 * step(0.02, abs(fract(y) - 0.5) * 2.0)), kerb);
		ALBEDO = colour;
		ROUGHNESS = bump.a;
		SPECULAR = 0.3;
	} else {
		float worn = noise(world.xz / 9.0) * 0.6 + noise(world.xz / 2.3) * 0.4;
		float patch_here = step(0.83, hash(floor(vec2(x / 2.4 + 7.0, y / 7.0)) + floor(width * 31.0)));
		colour *= vec3(0.085, 0.086, 0.088) * (0.82 + 0.36 * worn) * mix(1.0, 0.72, patch_here);
		// Tyres polish two tracks per lane.
		float lane = width / max(1.0, round(width / 3.2));
		colour *= 1.0 + 0.10 * (1.0 - smoothstep(0.2, 0.5, abs(abs(fract(x / lane + 0.5 * step(0.5, fract(side / lane))) - 0.5) - 0.25) * lane));
		float white = 0.0, yellow = 0.0;
		float dash = smoothstep(0.02, 0.0, abs(fract(y / 10.0) - 0.2) - 0.2);
		float open_road = smoothstep(4.9, 5.1, junction);
		if (style != 0) {
			white = max(white, band(abs(x), side - 0.45, 0.075, grain.x) * open_road);
		}
		if (style == 1) {
			yellow = mix(band(x, 0.0, 0.06, grain.x) * dash, band(abs(x), 0.11, 0.05, grain.x), smoothstep(26.0, 24.0, junction)) * open_road;
		} else if (style == 2) {
			yellow = band(abs(x), 0.11, 0.05, grain.x) * open_road;
			float lanes = max(1.0, round((side - 0.6) / 3.2));
			float each = (side - 0.6) / lanes;
			float at = abs(x) / each;
			white = max(white, band(fract(at + 0.5) - 0.5, 0.0, 0.05 / each * 1.2, grain.x / each) * step(0.5, at) * step(at, lanes - 0.5) * mix(dash, 1.0, smoothstep(26.0, 24.0, junction)) * open_road);
		} else if (style == 3) {
			float lanes = max(1.0, round((width - 0.9) / 3.3));
			float each = (width - 0.9) / lanes;
			float at = (x + side - 0.45) / each;
			white = max(white, band(fract(at + 0.5) - 0.5, 0.0, 0.05 / each * 1.2, grain.x / each) * step(0.5, at) * step(at, lanes - 0.5) * dash * open_road);
		}
		if (crossed > 0.5 && width >= 5.5) {
			float zebra = step(0.6, junction) * step(junction, 3.6);
			white = max(white, zebra * band(fract(x / 0.8) - 0.5, 0.0, 0.25, grain.x / 0.8) * step(abs(x), side - 0.3));
			white = max(white, band(junction, 5.0, 0.18, grain.y) * step(abs(x), side - 0.45) * (style == 3 ? 1.0 : step(x, 0.0)));
		}
		float faded = 0.62 + 0.38 * smoothstep(0.25, 0.6, noise(world.xz * 3.1) * 0.5 + worn * 0.5);
		colour = mix(colour, vec3(0.62), white * faded);
		colour = mix(colour, vec3(0.62, 0.40, 0.04), yellow * faded);
		ALBEDO = colour;
		ROUGHNESS = mix(rough, 0.6, max(white, yellow));
		SPECULAR = 0.4;
	}
	vec3 up = normalize(vec3(tilt.x * 0.5, 1.0, tilt.z * 0.5));
	NORMAL = normalize((VIEW_MATRIX * vec4(up, 0.0)).xyz);
}
