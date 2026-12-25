// What land more than a kilometre away shows and its map cannot hold: the crowns of a wood, rills and ribs on slopes.
// Needs hash() and noise().

uniform float grown = 1.0;  // 0 where hardly a tree stands, as in Iceland: green is grass there, and nobody has laid out fields
uniform float housed = 0.0;  // 1 where houses stand on it as boxes of their own: the map has their bright roofs in its colour, the ground between is darker

// How much of a place is closed wood. Its colour tells: dark, green, and never as blue as water. Nobody mows a steep slope, so below the
// tree line all of it is wood as well, but for slides, which slid() has made bright.
float wooded(vec3 place, vec3 colour, float steep) {
	float green = max(colour.g, 0.01), wild = smoothstep(2700.0, 2200.0, place.y) * smoothstep(0.28, 0.42, steep);
	float known = smoothstep(0.095, 0.055, colour.g) * smoothstep(-0.01, 0.09, 1.0 - 0.5 * (colour.r + colour.b) / green) * smoothstep(0.0, 0.12, 1.0 - colour.b / green);
	return grown * max(known, wild * smoothstep(0.15, 0.11, colour.g));
}

// Water runs straight down a slope and cuts rills side by side. Turns `up` by their flanks and gives back -1 in their beds and 1 on the ribs.
float rills(vec2 spot, float size, inout vec3 up) {
	float steep = length(up.xz);
	vec2 side = vec2(-up.z, up.x) / max(steep, 1e-3);
	vec2 p = spot / size, cell = floor(p), part = p - cell;
	vec3 sum = vec3(0.0);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 next = vec2(float(x), float(y));
			vec2 d = part - next - 0.15 - 0.7 * vec2(hash(cell + next), hash(cell + next + 91.0));
			float weight = exp(-3.0 * dot(d, d));
			float turn = dot(d, side) * TAU;
			sum += vec3(cos(turn), sin(turn), 1.0) * weight;
		}
	}
	sum.xy /= sum.z;
	up.xz += side * sum.y * 0.75 * steep;
	return sum.x * smoothstep(0.1, 0.4, steep);
}

// Slides and scree are smeared to pale clouds on the map. How bright a slope is there tells how much of it lies bare: ragged tongues between
// green, longer in the beds of the rills. bed: from rills().
vec3 slid(vec2 spot, float steep, float bed, float pixel, vec3 colour) {
	float some = grown * smoothstep(0.22, 0.35, steep) * smoothstep(0.10, 0.13, colour.g) * smoothstep(0.45, 0.38, colour.g);
	if (some == 0.0) {
		return colour;
	}
	float ragged = colour.g - 0.03 * bed + 0.10 * (noise(spot / 70.0) - 0.5) + 0.09 * (noise(spot.yx / 21.0) - 0.5) * (1.0 - smoothstep(5.0, 20.0, pixel));
	vec3 split = mix(vec3(0.046, 0.058, 0.029), min(colour * 1.1, vec3(0.25, 0.24, 0.22)) * (0.75 + 0.5 * noise(spot / 6.0)), smoothstep(0.150, 0.185, ragged));
	return mix(colour, split, some);
}

// Crowns of a wood: domes of all sizes, high ones hide what stands beside them, each with its own tint and shade between them. pixel: metres
// that a pixel covers there. Gives back what the colour of the wood is multiplied with; its mean is one, so far away only the map is left.
vec3 crowns(vec2 spot, float size, float pixel, inout vec3 up) {
	float near = 1.0 - smoothstep(0.8, 2.5, pixel);
	vec2 p = (spot + vec2(noise(spot / 9.0), noise(spot / 8.0 + 40.0)) * 5.0 + (vec2(noise(spot / 2.1), noise(spot.yx / 1.9 + 17.0)) - 0.5) * 3.2 * near) / size;
	vec2 cell = floor(p), part = p - cell;
	float top = 0.0;
	vec2 lean = vec2(0.0), dice = vec2(0.5);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 next = vec2(float(x), float(y));
			vec2 luck = vec2(hash(cell + next), hash(cell + next + 57.0)), more = fract(luck * 23.0);
			float wide = 0.38 + 0.47 * more.x;
			vec2 d = (part - next - luck) / wide;
			float dome = 0.45 * more.y + wide * sqrt(max(1.0 - dot(d, d), 0.0));
			if (dot(d, d) < 1.0 && dome > top) {
				top = dome;
				lean = d;
				dice = fract(luck * 7.0);
			}
		}
	}
	float seen = 1.0 - smoothstep(0.3, 1.0, pixel / size);
	float boughs = 0.5 + (noise(spot / 2.3 + 7.0) * 0.6 + noise(spot.yx / 0.8) * 0.4 - 0.5) * near;
	up.xz += (lean * 0.9 + (boughs - 0.5) * 1.2) * seen;
	vec3 tint = vec3(0.70 + 0.6 * dice.x, 1.0, 1.15 - 0.3 * dice.x) * exp2((dice.y - 0.5) * 1.3);
	return mix(vec3(1.0), tint * (0.18 + 1.05 * smoothstep(0.25, 1.05, top)) * (0.45 + 1.1 * boughs) * 1.05, seen);
}

// Open land is cut up by people: fields, yards and roofs side by side, trees and hedges between them, dark streets where it is grey.
vec3 plots(vec2 spot, float pixel, vec3 colour) {
	float turn = 0.6 * noise(spot / 900.0) + 0.3;
	vec2 p = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * spot / vec2(46.0, 27.0);
	p.x += 0.5 * mod(floor(p.y), 2.0);
	vec2 cell = floor(p), edge = min(p - cell, 1.0 - p + cell) * vec2(46.0, 27.0);
	float luck = hash(cell), other = hash(cell + 33.0);
	float most = max(colour.r, max(colour.g, colour.b));
	float grey = 1.0 - smoothstep(0.12, 0.35, 1.0 - min(colour.r, min(colour.g, colour.b)) / max(most, 0.01));
	float seen = 1.0 - smoothstep(9.0, 30.0, pixel);
	vec3 field = colour * mix(vec3(1.0), vec3(0.9 + 0.35 * other, 1.0, 0.95 - 0.2 * other) * (0.7 + 0.55 * luck), seen);
	field = mix(field, vec3(0.095, 0.092, 0.084) * (0.6 + 0.8 * luck), housed * 0.7 * smoothstep(0.09, 0.16, colour.g));
	float border = 1.0 - smoothstep(1.5, 3.5 + pixel, min(edge.x, edge.y));
	field = mix(field, mix(vec3(0.030, 0.042, 0.018), vec3(0.065), grey), border * seen * 0.75);
	// Trees along streets and in gardens.
	float green = smoothstep(0.60, 0.72, noise(spot / 15.0) * 0.6 + noise(spot / 6.0) * 0.4);
	return mix(field, vec3(0.034, 0.048, 0.020), green * mix(0.3, 0.75, seen));
}

// Open land that nobody uses: moss, straw and dark heath side by side, tussocks close by.
vec3 heath(vec2 spot, float pixel, vec3 colour) {
	float wide = noise(spot / 190.0) * 0.4 + noise(spot / 53.0) * 0.35 + noise(spot.yx / 17.0) * 0.25, fine = 0.0;
	vec2 p = spot;
	for (float size = 6.0; size > 0.3; size *= 0.37) {
		p = vec2(0.8 * p.x - 0.6 * p.y, 0.6 * p.x + 0.8 * p.y);
		fine += (noise(p / size) - 0.5) * (1.0 - smoothstep(0.25, 0.8, pixel / size));
	}
	return colour * mix(vec3(0.74, 0.83, 0.86), vec3(1.26, 1.14, 1.02), smoothstep(0.30, 0.70, wide)) * exp2(fine * 1.2);
}

// Land with a colour from the map: place.y is its height, `up` its slope, `colour` its reflectance. Gives back the share of wood.
float far_land(vec3 place, float pixel, float rill, inout vec3 up, inout vec3 colour) {
	vec2 spot = place.xz;
	float steep = length(up.xz), bed = 0.0;
	if (rill > pixel) {
		bed = rills(spot, rill, up) + 0.6 * rills(spot + 370.0, rill * 0.42, up);
	}
	colour = slid(spot, steep, bed, pixel, colour);
	float wood = wooded(place, colour, steep);
	float firs = grown * step(2300.0, place.y + 300.0 * noise(spot / 140.0) - 150.0);  // dark, narrow and close together
	colour *= 1.0 + 0.12 * bed;
	// Seen from space the air above a wood makes it paler and bluer than it is, and one on a steep slope nearly grey.
	float light = min(dot(colour, vec3(0.33)), 0.055);
	colour = mix(colour, mix(light * vec3(0.90, 1.12, 0.74), colour, smoothstep(0.02, 0.20, 1.0 - 0.5 * (colour.r + colour.b) / max(colour.g, 0.01))) * mix(vec3(0.78, 0.94, 0.62), vec3(0.50, 0.63, 0.50), firs), wood);
	float patches = noise(spot / 61.0) * 0.5 + noise(spot / 23.0) * 0.5;
	patches = mix(patches, 0.5, smoothstep(8.0, 30.0, pixel));
	colour *= mix(vec3(0.84 + 0.32 * patches), vec3(0.72 + 0.56 * patches, 0.80 + 0.40 * patches, 0.86 + 0.28 * patches), wood);
	float open = (1.0 - wood) * max(grown, housed) * smoothstep(1700.0, 1200.0, place.y) * smoothstep(0.055, 0.075, colour.g) * smoothstep(0.32, 0.16, length(up.xz)) * step(colour.b, colour.g * 1.05) * step(colour.g, 0.4);
	float wild = (1.0 - wood) * (1.0 - open) * step(colour.b, colour.g * 1.05) * smoothstep(0.40, 0.25, colour.g);
	colour = mix(colour, plots(spot, pixel, colour), open);
	colour = mix(colour, heath(spot, pixel, colour) * mix(0.80, 1.0, grown), wild);  // the air makes moss paler, too
	vec3 bent = up;
	colour *= mix(vec3(1.0), crowns(spot, firs > 0.5 ? 5.5 : 9.0, pixel, bent), wood);
	up = normalize(mix(up, bent, wood));
	return wood;
}
