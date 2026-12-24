// Shared by surface.gdshader and town.gdshader: traces of weather on walls and roofs, and what is seen in and behind glass.

global uniform vec3 open_light;  // what a white sheet on open ground throws back
global uniform vec3 sunward;
uniform sampler2D weather : filter_linear_mipmap_anisotropic, repeat_enable;  // see worldgen/weathering.py: stains, rain, blotches, grain
uniform float damp = 0.8;  // of the climate: how readily algae and moss grow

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

// Dirt, rain, algae and moss. at: metres along and up the wall, facing: how much the surface looks up (1), sideways (0) or down (-1),
// ground: height above the ground, drop: distance below the upper edge of the wall, open: share of the sky that is seen, worn: how much this material shows.
vec3 weathered(vec3 colour, inout float rough, vec2 at, float facing, float ground, float drop, float open, float worn) {
	vec2 way = vec2(at.x, -at.y);  // rain runs down in the picture
	vec4 wide = texture(weather, way / 23.0 + 0.37), middle = texture(weather, way / 6.0);
	float upright = smoothstep(0.55, 0.25, abs(facing)), top = smoothstep(0.55, 0.85, facing);
	float tone = mix(wide.r, middle.r, 0.4);
	colour *= mix(1.0, 0.74 + 0.52 * tone, worn);
	colour *= mix(vec3(1.0), mix(vec3(1.05, 1.0, 0.92), vec3(0.95, 1.0, 1.05), wide.b), 0.7 * worn);
	// Rain washes dust down from every ledge. It is strongest just below, and some stretches of a wall are spared.
	float under = exp(-max(drop, 0.0) / 1.8);
	float run = max(middle.g * 1.25, wide.g * 0.9) * mix(smoothstep(0.35, 0.75, wide.r), 1.0, under) * (0.30 + 0.85 * under);
	// Roofs turn dark with algae; where people walk they only hold on here and there.
	float trodden = smoothstep(3.0, 0.8, ground);
	float grown = damp * worn * (top * mix(smoothstep(0.25, 0.85, middle.b * 0.45 + wide.r * 0.55) * 0.75, smoothstep(0.62, 0.95, middle.b * 0.35 + wide.r * 0.65) * 0.45, trodden) + upright * under * smoothstep(0.40, 0.95, middle.b * 0.55 + wide.r * 0.6) * 0.8);
	colour = mix(colour, colour * mix(vec3(0.52, 0.47, 0.41), vec3(0.32, 0.33, 0.28), damp), clamp(run * upright * worn * 1.15, 0.0, 0.9));
	colour = mix(colour, colour * 0.25 + vec3(0.012, 0.014, 0.010), clamp(grown, 0.0, 0.85));
	// Splashes and rising damp at the foot, moss where it stays wet.
	float foot = exp(-max(ground, 0.0) / (0.18 + 0.55 * middle.r)) * upright;
	colour = mix(colour, colour * vec3(0.50, 0.45, 0.38), foot * 0.8 * worn);
	float moss = damp * worn * upright * smoothstep(1.0, 0.0, ground / (0.15 + 1.1 * wide.r)) * smoothstep(0.45, 0.8, middle.b);
	colour = mix(colour, vec3(0.050, 0.062, 0.022) * (0.55 + 0.9 * middle.a), moss * 0.65);
	// Soot and dust stay where no rain comes.
	colour *= mix(1.0, mix(0.66, 1.0, open), worn);
	rough = mix(rough, 0.92, clamp(max(moss, max(grown, foot * 0.6)), 0.0, 1.0));
	return colour;
}

// What a mirror shows besides the sky: houses and trees across the way, and the ground. For RADIANCE.
vec4 across(vec3 at, vec3 way, float ground, float rough) {
	float level = max(length(way.xz), 0.04);
	vec2 heading = way.xz / level;
	vec2 there = at.xz + heading * 24.0;
	float up = way.y / level;
	float height = ground + up * 24.0;
	// Blurred, because the line of sight sweeps over it so fast that any detail turns into upright hairs.
	vec4 shape = textureLod(weather, there / 70.0, 4.0 + rough * 4.0), small = textureLod(weather, vec2(dot(there, vec2(-heading.y, heading.x)), height) / 19.0, 5.0 + rough * 4.0);
	float roofs = 2.0 + 11.0 * shape.r + 1.6 * small.b;
	float covers = smoothstep(0.5 + rough * 9.0, -0.5 - rough * 9.0, height - roofs);
	float sunny = max(-dot(vec3(heading.x, 0.0, heading.y), sunward), 0.0) * step(0.0, sunward.y);
	vec3 thing = mix(vec3(0.045, 0.065, 0.025), mix(vec3(0.24, 0.22, 0.19), vec3(0.12, 0.10, 0.09), step(0.55, small.b)), smoothstep(0.42, 0.52, shape.b)) * (0.45 + 0.9 * small.r);
	vec3 light = open_light * (0.22 + 0.75 * sunny * smoothstep(0.35, 0.65, shape.a + small.b * 0.4));
	vec3 floor_colour = vec3(0.13, 0.12, 0.10) * open_light;
	return vec4(mix(thing * light, floor_colour, smoothstep(0.3, -0.6 - rough * 3.0, height)), covers);
}

// A room behind a pane, found by following the line of sight. at: metres on the wall, into: line of sight along, up and into the wall.
// The result is the light that comes out of it by day as a share of open_light, and in alpha whether its lamp would be lit after dark.
vec4 room(vec2 at, vec3 into, vec2 size, float number) {
	vec2 cell = floor(at / size), p = at - cell * size;
	float luck = hash(cell + number), other = fract(luck * 57.31);
	vec2 slope = into.xy / max(into.z, 0.06);
	float side = (slope.x > 0.0 ? size.x - p.x : p.x) / max(abs(slope.x), 1e-3);
	float rise = (slope.y > 0.0 ? size.y - p.y : p.y) / max(abs(slope.y), 1e-3);
	float deep = 2.6 + 3.0 * other;
	float far = min(deep, min(side, rise));
	vec2 hit = p + slope * far;
	vec3 wall = mix(vec3(0.52, 0.47, 0.39), vec3(0.42, 0.45, 0.46), fract(luck * 13.7)) * (far == side ? 0.75 : 1.0);
	if (far == rise) {
		wall = slope.y > 0.0 ? vec3(0.55) : mix(vec3(0.16, 0.10, 0.06), vec3(0.22), step(0.5, other));
	} else {
		// Things along the walls: cupboards, tables, pictures.
		vec2 grid = vec2(hit.x + far * 0.7, hit.y);
		float tall = 0.7 + 1.5 * step(0.62, hash(vec2(floor(grid.x / 0.9), luck * 991.0)));
		wall *= mix(1.0, 0.28 + 0.3 * hash(vec2(floor(grid.x / 0.9) + 7.0, luck * 313.0)), step(hit.y, tall));
	}
	return vec4(wall * (0.02 + 0.16 * exp(-far / 1.7)), step(0.55, fract(luck * 91.7)));
}

// Cloth or a blind just behind the pane: colour, and in alpha how much of the pane it covers. at: 0 to 1 over the window.
vec4 curtain(vec2 at, float number, float blur) {
	float luck = fract(number * 7.77), much = fract(number * 23.1);
	float fold = 0.78 + 0.22 * sin(at.x * (38.0 + 22.0 * much) + 5.0 * sin(at.x * 9.0 + number * 40.0)) * smoothstep(0.03, 0.006, blur);
	vec3 cloth = mix(vec3(0.46, 0.43, 0.36), mix(vec3(0.30, 0.33, 0.34), vec3(0.34, 0.20, 0.13), step(0.8, much)), step(0.6, much));
	if (luck < 0.34) {
		return vec4(cloth * fold, step(0.5 - 0.5 * (0.35 + 0.65 * much), abs(at.x - 0.5)));  // drawn to both sides
	} else if (luck < 0.52) {
		return vec4(cloth * fold, step(at.x, 0.4 + 0.75 * much));
	} else if (luck < 0.70) {
		return vec4(vec3(0.42, 0.41, 0.38) * (0.8 + 0.2 * step(0.35, fract(at.y * 26.0))), step(1.0 - 0.9 * much, at.y));  // a blind from above
	}
	return vec4(0.0);
}
