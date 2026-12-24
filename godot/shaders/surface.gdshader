shader_type spatial;
// Walls, roofs and floors of models. UV holds metres, COLOR the reflectance.

uniform sampler2D albedo_height : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_rough : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool textured = false;
uniform int windows = 0;  // 1 single windows, 2 bands of glass or glass walls
uniform float tile = 3.0;
uniform float roughness = 0.7;
uniform float metallic = 0.0;
uniform float glow = 0.0;
uniform float floodlight = 0.0;
instance uniform float lit = 0.0;  // lamps that shine on a whole landmark
uniform float night = 0.0;
uniform bool glazed = false;  // glass lets the sun into the house that the player is in
uniform bool doorway = false;  // stands for an open door as long as nobody is near
global uniform vec4 room_place;  // middle, cosine and sine of that house
global uniform vec4 room_size;  // half its width and depth, lowest and highest point
const float NEUTRAL = 0.30;
const vec2 BAY = vec2(2.8, 3.3);

varying vec3 world;
varying flat vec3 tint;  // not blended, so numbers drawn from it stay the same over a whole wall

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

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	tint = COLOR.rgb;
	if (glazed && IN_SHADOW_PASS && room_size.x > 0.0) {
		vec2 d = world.xz - room_place.xy;
		vec2 at = abs(vec2(d.x * room_place.z - d.y * room_place.w, d.x * room_place.w + d.y * room_place.z));
		if (at.x < room_size.x && at.y < room_size.y && world.y > room_size.z && world.y < room_size.w) {
			VERTEX = vec3(0.0);
		}
	}
	if (doorway && distance(world, CAMERA_POSITION_WORLD) < 42.0) {
		VERTEX = vec3(uintBitsToFloat(0x7FC00000u));  // one lost corner takes the whole triangle away
	}
}

void fragment() {
	vec3 colour = COLOR.rgb;
	float rough = roughness;
	vec3 n = normalize(NORMAL);
	if (textured) {
		vec2 uv = vec2(UV.x, -UV.y) / tile;
		colour *= texture(albedo_height, uv).rgb / NEUTRAL;
		// The same picture once more at another size and turned, so the repeats do not line up on large walls.
		vec2 wide = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * uv * 0.17;
		colour *= mix(1.0, dot(texture(albedo_height, wide).rgb, vec3(0.333)) / NEUTRAL, 0.45);
		vec4 bump = texture(normal_rough, uv);
		rough = bump.a;
		// Tangents from the screen, because the files carry none.
		vec3 px = dFdx(VERTEX), py = dFdy(VERTEX);
		vec2 ux = dFdx(UV), uy = dFdy(UV);
		float turn = ux.x * uy.y - uy.x * ux.y;
		if (abs(turn) > 1e-12) {
			vec3 t = normalize((px * uy.y - py * ux.y) / turn);
			vec3 b = normalize((py * ux.x - px * uy.x) / turn);
			vec3 m = bump.rgb * 2.0 - 1.0;
			n = normalize(t * m.x + b * m.y + n * m.z);
		}
	}
	// Large soft stains keep big surfaces from looking printed.
	colour *= 0.86 + 0.28 * noise(world.xz / 6.0 + world.y / 5.0);
	vec3 painted = colour;
	float metal = metallic;
	float specular = 0.4;
	vec3 light = COLOR.rgb * (glow * mix(0.3, 1.0, night) + floodlight * night * 0.9) + painted * lit * night * vec3(1.0, 0.86, 0.66);
	if (windows > 0 && UV.y > 0.0) {
		float style = fract(dot(tint, vec3(91.7, 57.3, 33.1)));
		vec2 cell = floor(UV / BAY);
		vec2 at = fract(UV / BAY);
		vec2 half_size = vec2(mix(0.20, 0.42, style), mix(0.24, 0.36, fract(style * 7.0)));
		if (windows == 2) {
			half_size = style < 0.55 ? vec2(0.52, mix(0.22, 0.32, style)) : vec2(0.465, 0.45);
		}
		vec2 off = abs(at - vec2(0.5, 0.54)) - half_size;
		// Far away the windows melt into the average instead of flickering.
		vec2 width = fwidth(UV / BAY);
		float blur = clamp(max(width.x, width.y) * 1.5, 0.004, 0.5);
		float glass = smoothstep(blur, -blur, max(off.x, off.y));
		float frame = smoothstep(0.035 + blur, 0.035 - blur, abs(max(off.x, off.y))) * step(blur, 0.05);
		float chance = hash(cell + floor(tint.rg * 400.0));
		vec3 pane = mix(vec3(0.015, 0.02, 0.026), vec3(0.10, 0.095, 0.085), step(0.72, chance) * 0.7);
		colour = mix(colour, colour * 0.55 + 0.04, frame);
		colour = mix(colour, pane, glass * (1.0 - frame * 0.8));
		rough = mix(rough, 0.07, glass);
		specular = mix(specular, 0.6, glass);
		n = normalize(mix(n, normalize(NORMAL), glass));
		light += glass * night * step(0.55, hash(cell * 1.7 + 3.0 + floor(tint.gb * 300.0))) * vec3(1.0, 0.66, 0.34) * (0.10 + 0.16 * hash(cell + 9.0));
	}
	ALBEDO = clamp(colour, 0.0, 0.95);
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = specular;
	NORMAL = n;
	EMISSION = light;
}
