shader_type spatial;
render_mode fog_disabled;
// Rooms and furniture. CUSTOM0 holds the root of the colour and the number of the material, CUSTOM1 the normal and the
// distance to the nearest window. Light comes from lamps under the ceiling and through windows; both are reckoned here,
// because the sky does not shine through walls. The sun itself falls in through the windows of the outer wall.

uniform vec3 accent = vec3(0.10, 0.20, 0.24);  // the coloured band along the walls
uniform bool furniture = false;

global uniform float lamplight;  // how strong the lamps look to eyes that are used to the daylight outside
global uniform vec3 skylight;

const float NEAR = 20.0;
const int PAINT = 0, BAND = 1, WALL_TILES = 2, TERRAZZO = 3, TILES = 4, TILES_WARM = 5, VINYL = 6, CARPET = 7, WOOD = 8, EPOXY = 9, CONCRETE = 10, RUBBER = 11, GRID = 12, PANEL = 13, METAL = 14, LAMP = 15,
	TIMBER = 16, ACOUSTIC = 17, COURT = 18, WATER = 19, GLOSS = 20, STONE = 21;

varying vec3 place;
varying vec3 facing;
varying vec4 paint;
varying float away;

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

// How much of a pixel lies on the joints of a grid, without flicker far away.
float joints(vec2 p, vec2 size, float width) {
	vec2 q = p / size;
	vec2 blur = max(fwidth(q), vec2(1e-5));
	vec2 off = abs(fract(q - 0.5) - 0.5);
	vec2 w = width / size * 0.5;
	vec2 on = smoothstep(w + blur, max(w - blur, vec2(0.0)), off) * min(vec2(1.0), (w * 2.0 + 0.0) / blur + 0.25);
	return clamp(max(on.x, on.y), 0.0, 1.0);
}

void vertex() {
	paint = CUSTOM0;
	place = VERTEX;
	facing = CUSTOM1.xyz;
	NORMAL = facing;
	away = CUSTOM1.w * NEAR;
	if (furniture) {
		if (CUSTOM1.w > 0.02) {
			paint.rgb = sqrt(paint.rgb * paint.rgb * COLOR.rgb);
		}
		away = COLOR.a * NEAR;
	}
}

void fragment() {
	int material = int(paint.a * 32.0);
	vec3 colour = paint.rgb * paint.rgb;
	vec3 n = normalize(facing);
	bool level = abs(n.y) > 0.7;
	vec2 along = level ? place.xz : vec2(abs(n.x) > abs(n.z) ? place.z : place.x, place.y);
	float height = place.y;
	float rough = 0.75, shine = 0.35, glow = 0.0, metal = 0.0;
	if (material == PAINT || material == BAND) {
		colour *= 0.97 + 0.05 * noise(along * 0.9);
		if (material == BAND) {
			float soft = max(fwidth(height), 0.001);
			float low = smoothstep(1.12 + soft, 1.12 - soft, height);
			colour = mix(colour, accent, low * 0.85);
			colour = mix(colour, accent * 0.45, smoothstep(0.03, 0.03 - soft, abs(height - 1.14)));
			colour = mix(colour, vec3(0.045), smoothstep(0.10 + soft, 0.10 - soft, height));
			rough = mix(rough, 0.45, low);
		} else if (!furniture && !level) {
			float soft = max(fwidth(height), 0.001);
			colour = mix(colour, vec3(0.10, 0.10, 0.10), smoothstep(0.08 + soft, 0.08 - soft, height));
		}
	} else if (material == WALL_TILES) {
		colour *= 0.96 + 0.08 * hash(floor(along / vec2(0.30, 0.20)) + 3.0);
		colour = mix(colour, vec3(0.30), joints(along, vec2(0.30, 0.20), 0.006) * 0.7);
		rough = 0.16;
	} else if (material == TERRAZZO) {
		float near = clamp(0.012 / max(max(fwidth(along.x), fwidth(along.y)), 1e-5), 0.0, 1.0);
		float chip = hash(along * 85.0), other = hash(along * 47.0 + 9.0);
		vec3 stones = colour * (chip > 0.80 ? 1.35 : chip < 0.16 ? 0.52 : 1.0) * (other > 0.9 ? vec3(0.80, 0.62, 0.52) : vec3(1.0));
		colour = mix(colour, stones, near * 0.8);
		colour *= 0.93 + 0.10 * noise(along * 0.5);
		if (!furniture) {
			colour = mix(colour, vec3(0.30, 0.24, 0.12), joints(along, vec2(1.2), 0.006) * 0.55);
		}
		rough = 0.24;
	} else if (material == TILES || material == TILES_WARM) {
		float size = material == TILES ? 0.60 : 0.45;
		colour *= 0.93 + 0.10 * hash(floor(along / size)) + 0.04 * noise(along * 5.0);
		colour = mix(colour, colour * 0.45, joints(along, vec2(size), 0.005) * 0.8);
		rough = 0.20;
	} else if (material == VINYL) {
		float speck = hash(along * 60.0);
		float near = clamp(0.015 / max(max(fwidth(along.x), fwidth(along.y)), 1e-5), 0.0, 1.0);
		colour *= mix(1.0, 0.90 + 0.18 * speck, near);
		colour = mix(colour, colour * 0.7, joints(along, vec2(0.60), 0.003) * 0.5);
		rough = 0.42;
	} else if (material == CARPET) {
		float near = clamp(0.008 / max(max(fwidth(along.x), fwidth(along.y)), 1e-5), 0.0, 1.0);
		colour *= mix(1.0, 0.70 + 0.55 * hash(along * 160.0), near);
		if (!furniture) {
			colour *= 0.88 + 0.22 * hash(floor(along / 0.5) + 7.0);
		}
		rough = 0.95;
		shine = 0.1;
	} else if (material == WOOD || material == TIMBER) {
		vec2 board = material == WOOD ? vec2(0.09, 1.1) : vec2(0.60, 2.4);
		vec2 q = level ? along.yx : along;
		if (furniture && !level) {
			q = along;
		}
		vec2 cell = q / board;
		cell.y += hash(vec2(floor(cell.x), 5.0));
		float grain = noise(q * vec2(90.0, 4.0)) * 0.5 + noise(q * vec2(240.0, 9.0)) * 0.5;
		float near = clamp(0.010 / max(max(fwidth(q.x), fwidth(q.y)), 1e-5), 0.0, 1.0);
		colour *= mix(1.0, 0.80 + 0.40 * grain, near);
		if (!furniture) {
			colour *= 0.86 + 0.26 * hash(floor(cell));
			colour = mix(colour, colour * 0.35, joints(vec2(cell.x * board.x, cell.y * board.y), board, 0.003) * 0.6);
		}
		rough = material == WOOD ? 0.27 : 0.45;
	} else if (material == EPOXY) {
		colour *= 0.94 + 0.10 * noise(along * 0.8);
		rough = 0.18;
	} else if (material == CONCRETE) {
		colour *= 0.82 + 0.22 * noise(along * 0.9) + 0.10 * noise(along * 7.0);
		rough = 0.85;
	} else if (material == GRID) {
		vec2 cell = along / 0.60;
		float near = clamp(0.012 / max(max(fwidth(along.x), fwidth(along.y)), 1e-5), 0.0, 1.0);
		colour *= mix(1.0, 0.90 + 0.12 * step(0.25, hash(along * 70.0)), near) * (0.97 + 0.05 * hash(floor(cell)));
		colour = mix(colour, vec3(0.42), joints(along, vec2(0.60), 0.020) * 0.8);
		rough = 0.95;
		shine = 0.1;
	} else if (material == PANEL) {
		colour = mix(colour, colour * 0.55, joints(along, vec2(0.25, 60.0), 0.006) * 0.7);
		rough = 0.4;
	} else if (material == METAL) {
		rough = 0.38;
		metal = 0.35;
	} else if (material == LAMP) {
		glow = 1.0;
	} else if (material == ACOUSTIC) {
		colour = mix(colour, colour * 0.35, joints(along, vec2(0.12, 60.0), 0.030) * 0.8);
	} else if (material == WATER) {
		colour = vec3(0.02, 0.16, 0.22);
		rough = 0.05;
	} else if (material == GLOSS) {
		rough = 0.20;
	} else if (material == STONE) {
		colour *= 0.86 + 0.24 * noise(along * 3.0);
		rough = 0.25;
	}
	ALBEDO = clamp(colour, 0.0, 0.95);
	ROUGHNESS = rough;
	SPECULAR = shine;
	METALLIC = metal;
	// Lamps shine down: floors get most of it, ceilings only what comes back from below.
	float down = n.y > 0.0 ? mix(0.86, 1.0, n.y) : mix(0.86, 0.62, -n.y);
	if (!level) {
		down *= 0.90 + 0.05 * clamp(height, 0.0, 3.0);
	}
	vec3 light = vec3(1.0, 0.955, 0.88) * lamplight * down;
	light += skylight * (exp(-away / 3.2) * 0.75 + exp(-away / 9.0) * 0.12) * (n.y < -0.5 ? 0.6 : 1.0);
	IRRADIANCE = vec4(light, 1.0);
	RADIANCE = vec4(light * mix(0.25, 0.55, clamp(reflect(-VIEW, NORMAL).y * 0.5 + 0.5, 0.0, 1.0)), 1.0);
	EMISSION = glow * colour * lamplight * 2.6;
}
