// Single leaves that lie on paths, squares and lawns below trees. Needs land_fields from ground_look.gdshaderinc.

uniform sampler2DArray litter_pictures : source_color, filter_linear_mipmap_anisotropic, repeat_disable;  // turf.png, see litter() in worldgen/turf.py

const float LITTER = 13.0;  // its layer: four sorts of leaves above, needles, twig, straw and bamboo leaves below

float fallen_hash(vec2 p) {
	uvec2 q = uvec2(ivec2(p)) * uvec2(1597334673u, 3812015801u);
	uint h = (q.x ^ q.y) * 1597334673u;
	return float(h ^ (h >> 16u)) / 4294967295.0;
}

// Lays leaves over a colour. amount: 0 to 1, about how much of the ground they cover at most is a third. foot: metres that one pixel covers. Returns how much lies there.
float fallen_leaves(inout vec3 colour, inout vec3 lean, vec2 spot, vec2 dx, vec2 dy, float foot, float amount) {
	if (amount < 0.01) {
		return 0.0;
	}
	float far = smoothstep(0.006, 0.020, foot), covered = 0.0;
	vec3 above = colour;
	if (far < 1.0) {
		for (int i = 0; i < 3; i++) {
			vec2 at = (spot + float(i) * vec2(0.071, 0.047)) / 0.15, cell = floor(at);
			vec2 key = cell + float(i) * 517.0;
			float dice = fallen_hash(key), turn = fallen_hash(key + 71.0) * TAU, more = fallen_hash(key + 193.0);
			if (dice > amount) {
				continue;
			}
			float size = mix(0.070, 0.125, more), c = cos(turn), s = sin(turn);
			vec2 middle = (0.5 + (vec2(fallen_hash(key + 29.0), fallen_hash(key + 47.0)) - 0.5) * 0.35) * 0.15;
			vec2 off = (fract(at) * 0.15 - middle) / size;
			vec2 local = vec2(off.x * c - off.y * s, off.x * s + off.y * c) + 0.5;
			if (min(local.x, local.y) < 0.0 || max(local.x, local.y) > 1.0) {
				continue;
			}
			float sort = more < 0.92 ? floor(fract(more * 37.0) * 4.0) : 5.0;
			vec2 tile = vec2(mod(sort, 4.0) * 0.25, floor(sort / 4.0) * 0.5), scale = vec2(0.25, 0.5) / size;
			vec4 leaf = textureGrad(litter_pictures, vec3(tile + local * vec2(0.25, 0.5), LITTER), vec2(dx.x * c - dx.y * s, dx.x * s + dx.y * c) * scale, vec2(dy.x * c - dy.y * s, dy.x * s + dy.y * c) * scale);
			float here = smoothstep(0.35, 0.65, leaf.a);
			vec3 hue = mix(vec3(0.60, 0.80, 1.05), vec3(1.25, 1.45, 1.50), fract(dice * 91.0)) * (fract(dice * 53.0) > 0.90 ? vec3(0.60, 1.20, 0.55) : vec3(1.0));  // weathered to grey and straw, a few still green
			above = mix(above, leaf.rgb * hue, here);
			lean = mix(lean, vec3(local.x - 0.5, 0.0, local.y - 0.5) * 0.7, here);
			covered = max(covered, here);
		}
	}
	colour = mix(above, mix(colour, vec3(0.125, 0.085, 0.045), amount * 0.30), far);
	return covered * (1.0 - far);
}
