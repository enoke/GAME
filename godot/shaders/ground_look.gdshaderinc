// What plants on the ground look like from place to place. Shared by the ground and by what grows on it, so that both have the same colour.

global uniform sampler2D land_fields : repeat_enable, filter_linear_mipmap_anisotropic;  // see pack_fields() in materials.py
global uniform sampler2D land_borders : filter_linear, repeat_disable;  // see borders() in walks.py
global uniform vec2 land_borders_middle;
global uniform float land_borders_half;  // metres from the middle of that map to its edge, 0 without one

// Metres into what is laid on the ground (x) and into houses (y), from -4 for far outside to 4.
vec2 land_border(vec2 spot) {
	spot -= land_borders_middle;
	if (max(abs(spot.x), abs(spot.y)) >= land_borders_half - 1.0) {
		return vec2(-4.0);
	}
	vec2 at = spot / (2.0 * land_borders_half) + 0.5 + 0.5 / vec2(textureSize(land_borders, 0));
	return textureLod(land_borders, at, 0.0).rg * 8.0 - 4.0;
}

// Dry and pale on ridges and steep sunny ground, dark and lush in hollows, in patches of all sizes. On average it leaves the colour alone.
vec3 land_mood(vec4 patches, vec4 wide, vec3 up, float ridge) {
	float dry = wide.r * 0.45 + patches.g * 0.35 + patches.a * 0.20 + clamp(ridge * 0.35, -0.25, 0.25) + (1.0 - up.y) * 0.25;
	return mix(vec3(0.66, 0.84, 0.72), vec3(1.42, 1.18, 1.02), smoothstep(0.15, 0.90, dry));
}

// Beds of harder and softer rock, -1 to 1, slightly tilted and bent. The same as beds() in terrain.py, which makes ledges of them.
float land_beds(vec3 spot) {
	float x = spot.x, y = -spot.z;
	float at = spot.y + 0.20 * x + 0.12 * y + 9.0 * sin(0.011 * x + 1.7 * sin(0.007 * y)) + 6.0 * sin(0.017 * y + 1.5 * sin(0.009 * x));
	return tanh(1.3 * sin(0.19 * at) + sin(0.47 * at + 1.3) + 0.7 * sin(0.83 * at + 2.1));
}

// What water and plants do to a wall: rain stains it, plants sit where it has steps. Returns how much is grown over.
// air: the picture of a cliff from the air. height: of the picture of the rock. level: 0 upright, 1 flat. bed: see land_beds().
float land_wall(inout vec3 colour, vec4 air, vec3 plants, float height, vec4 fine, vec4 patches, float level, float bed, float cushions) {
	float grown = smoothstep(0.45, 0.75, (1.0 - air.a) * 0.55 + (fine.r - 0.5) * 0.35 + (height - 0.5) * 0.25 + level * 0.45 - bed * 0.10) * cushions;
	colour *= mix(0.62, 1.25, smoothstep(0.1, 0.5, dot(air.rgb, vec3(0.333)))) * (1.0 - 0.35 * smoothstep(0.5, 0.8, patches.g)) * (1.0 + 0.16 * bed);
	colour = mix(colour, plants * min(air.rgb / 0.30, vec3(1.1)) * (0.7 + 0.6 * fine.a), grown);
	return grown;
}

// Animals and creeping soil leave steps along a slope, one above the other. Returns which way their faces look.
vec3 land_steps(vec3 spot, vec3 up, vec4 patches, float foot) {
	float amount = smoothstep(0.93, 0.85, up.y) * smoothstep(0.62, 0.72, up.y) * smoothstep(0.35, 0.65, patches.g) * smoothstep(0.30, 0.10, foot);
	float at = spot.y / 0.62 + (patches.r + patches.a * 0.25) * 5.0;
	return vec3(up.x, 0.0, up.z) * cos(at * TAU) * amount * 1.1;
}
