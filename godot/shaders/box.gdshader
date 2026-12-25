shader_type spatial;
// Buildings of a city in the distance: one box each and a small one on the roof (UV.x = 1), with bays, balconies and windows that melt into the average.

uniform float night = 0.0;

varying flat vec3 wall;
varying flat vec3 roof;
varying flat float seed;
varying vec2 place;  // metres along the wall and up, or across the roof
varying float top;
varying flat vec2 size;  // of this wall or roof in metres
varying flat float side;  // 1 on the two ends of the house, 0 on its long fronts
varying flat float hall;  // 1 for a factory
varying flat float plain;  // 1 on the small box on the roof

float hash(vec2 p) {
	uvec2 q = uvec2(ivec2(floor(p))) * uvec2(1597334673u, 3812015801u);
	uint h = (q.x ^ q.y) * 1597334673u;
	return float(h ^ (h >> 16u)) / 4294967295.0;
}

// The part of the stretch `wide` around x that lies in the first `share` of every whole number: stripes that never flicker.
float stripes(float x, float share, float wide) {
	vec2 ends = vec2(x - 0.5 * wide, x + 0.5 * wide);
	vec2 sum = floor(ends) * share + min(fract(ends), vec2(share));
	return (sum.y - sum.x) / wide;
}

void vertex() {
	wall = INSTANCE_CUSTOM.rgb;
	// Weather turns red and blue tiles to brown and grey.
	float grey = dot(wall, vec3(0.35, 0.5, 0.15));
	float strong = smoothstep(0.35, 0.75, 1.0 - min(wall.r, min(wall.g, wall.b)) / max(max(wall.r, max(wall.g, wall.b)), 0.01));
	wall = mix(wall, mix(vec3(grey), wall, 0.78) * vec3(0.95, 0.86, 0.72), strong);
	int code = int(INSTANCE_CUSTOM.a * 4095.0 + 0.5);
	vec3 steps = vec3(float(code >> 8), float(code >> 4 & 15), float(code & 15)) / 15.0;
	roof = steps * steps;
	seed = hash(MODEL_MATRIX[3].xz * 8.0);
	vec3 sides = vec3(length(MODEL_MATRIX[0]), length(MODEL_MATRIX[1]), length(MODEL_MATRIX[2]));
	plain = UV.x;
	if (UV.x > 0.5) {
		// The stairs, the machine of the lift and the tanks above a flat roof, higher on a tower.
		float rise = sides.y > 13.0 && min(sides.x, sides.z) > 7.0 && fract(seed * 53.0) < 0.8 ? 2.8 + 4.5 * fract(seed * 19.0) * step(27.0, sides.y) : 0.0;
		vec2 part = min(vec2(0.62), vec2(15.0, 10.0) / sides.xz);
		vec2 aside = (vec2(fract(seed * 31.0), fract(seed * 43.0)) - 0.5) * (1.0 - part) * 0.8;
		VERTEX.xz = VERTEX.xz * part + aside;
		VERTEX = rise > 0.0 ? vec3(VERTEX.x, 1.0 + (VERTEX.y - 1.0) * rise / sides.y, VERTEX.z) : vec3(0.0);
	}
	bool east = abs(NORMAL.x) > 0.5;
	size = vec2(east ? sides.z : sides.x, sides.y);
	side = float(size.x < (east ? sides.x : sides.z));
	place = vec2(east ? VERTEX.z * sides.z : VERTEX.x * sides.x, VERTEX.y * sides.y);
	top = NORMAL.y;
	hall = smoothstep(45.0, 60.0, min(sides.x, sides.z)) * step(sides.y, 60.0);
	if (top > 0.5) {
		size = sides.xz;
		place = VERTEX.xz * sides.xz;
	}
}

void fragment() {
	vec3 colour = wall;
	vec3 glow = vec3(0.0);
	if (top > 0.5) {
		// Dust and rain take the colour of a roof; a large one is grey steel with rows of machines.
		vec2 wide = max(fwidth(place), vec2(0.05));
		float big = smoothstep(500.0, 1500.0, size.x * size.y);
		vec2 rim = 0.5 * size - abs(place);
		float edge = min(rim.x, rim.y);
		colour = mix(roof, vec3(dot(roof, vec3(0.3, 0.5, 0.2))), 0.3 + 0.5 * big) * mix(1.0, 0.72, big);
		colour *= mix(0.70, 1.0, smoothstep(0.0, 6.0, edge)) * (0.86 + 0.28 * hash(vec2(floor(place.x / 17.0), floor(seed * 300.0))) * big);
		vec2 cell = place / vec2(6.5, 9.0), soft = wide / vec2(6.5, 9.0);
		float far = smoothstep(0.3, 0.8, max(soft.x, soft.y));
		vec2 off = (abs(fract(cell) - 0.5) - vec2(0.22, 0.30)) / soft;
		float block = clamp(0.5 - max(off.x, off.y), 0.0, 1.0) * step(0.70, hash(floor(cell) + floor(seed * 700.0)));
		colour = mix(colour, vec3(0.10, 0.105, 0.11), mix(block, 0.08, far) * big * smoothstep(3.0, 5.0, edge) * 0.75);
	} else {
		float up = max(place.y - 3.0, 0.0);  // the walls stand 3 m deep in the ground
		vec2 wide = max(fwidth(place), vec2(0.05));
		float tower = step(21.0, size.y);
		float office = step(0.86, fract(seed * 23.0));
		// Bays of 4 to 7 m; every second one is a recess with balconies, deep in shade above the parapets.
		float bays = 2.0 * floor(size.x / (8.0 + 6.0 * fract(seed * 37.0)) + 0.5) + 1.0;
		float bay = bays / size.x;
		vec2 at = vec2((place.x + 0.5 * size.x) * bay, up / 3.3);
		vec2 step_at = wide * vec2(bay, 1.0 / 3.3);
		float deep = mix(0.55, 0.9, fract(seed * 71.0));
		float recess = (1.0 - office) * mix(1.0 - side * 0.8, 1.0, tower) * step(1.5, bays) * stripes(at.x * 0.5 - 0.75 + deep * 0.25, deep * 0.5, step_at.x * 0.5);
		float parapet = stripes(at.y, 0.36, step_at.y);
		float open = stripes(at.y - 0.30, 0.46, step_at.y);
		float grid = stripes(at.x * 2.0 - 0.25, 0.5, step_at.x * 2.0) * mix(1.0 - side * 0.75 * step(0.35, fract(seed * 13.0)), 1.0, max(tower, office));
		float mullion = stripes(place.x / 1.8, 0.88, wide.x / 1.8);
		float pane = max(open * mix(grid, mullion, office) * (1.0 - recess), recess * (1.0 - parapet) * 0.9);
		// A factory has a ribbon of panes here and there and is else closed.
		pane = mix(pane, stripes(at.y / 3.0 - 0.45, 0.14, step_at.y / 3.0), hall);
		recess *= 1.0 - hall;
		// The last storey and the frame around the roof have no windows.
		float body = 1.0 - smoothstep(-wide.y, wide.y, place.y - size.y + 1.6);
		pane *= (1.0 - plain) * body;
		// What is too small to be seen goes over into the average.
		float far = smoothstep(0.35, 0.9, max(step_at.x, step_at.y));
		vec2 room = vec2(floor(at.x * 2.0), floor(at.y)) + floor(seed * 900.0);
		// The bays of some houses have tiles of another shade; parapets catch the light, the wall behind them lies in shade.
		vec3 second = colour * mix(vec3(0.62, 0.60, 0.58), vec3(1.18, 1.14, 1.06), step(0.5, fract(seed * 97.0)));
		colour = mix(colour, second, recess * parapet * step(0.45, fract(seed * 89.0)));
		colour *= mix(1.0, 0.55, recess * (1.0 - parapet) * body * (1.0 - plain)) * mix(1.0, 1.12, (1.0 - body) * tower);
		// Rain runs down from the roof and from every sill.
		float run = hash(vec2(floor(place.x / 1.3), floor(seed * 500.0)));
		colour *= 1.0 - mix(run * run, 0.33, smoothstep(0.4, 1.0, wide.x)) * (0.12 + 0.22 * smoothstep(14.0, 0.0, size.y - place.y));
		// Behind most panes it is dark, behind some hangs a curtain or a shutter is down.
		float shut = mix(step(0.80, hash(room + 71.0)) * (0.4 + 0.6 * hash(room + 11.0)), 0.14, far);
		colour = mix(colour, mix(vec3(0.022, 0.026, 0.030), vec3(0.30, 0.29, 0.26), shut), pane * 0.94);
		// Little sky reaches the foot of the walls between the houses.
		colour *= mix(0.62, 1.0, smoothstep(0.0, 9.0, up));
		float lit = pane * mix(step(0.62, hash(room)), 0.38, far);
		float luck = mix(hash(room + 37.0), 0.5, far);
		glow = lit * mix(vec3(1.0, 0.62, 0.30), vec3(0.80, 0.90, 1.0), smoothstep(0.45, 0.75, luck * 0.6 + fract(seed * 17.0) * 0.4)) * 0.16;
		// The lamps of the street on the lowest storeys, and here and there a sign.
		vec3 street = mix(vec3(1.0, 0.50, 0.16), vec3(1.0, 0.86, 0.66), step(0.55, fract(seed * 29.0)));
		glow += wall * street * exp(-up / 5.0) * (0.35 + 0.65 * hash(vec2(floor(place.x / 22.0), floor(seed * 400.0)))) * 0.22;
		vec2 board = abs(vec2(place.x - (fract(seed * 61.0) - 0.5) * 9.0, up - 8.0)) - vec2(0.9, 3.0);
		vec3 paint = 0.5 + 0.5 * cos(6.283 * (fract(seed * 83.0) + vec3(0.0, 0.33, 0.67)));
		glow += paint * smoothstep(wide.y, -wide.y, max(board.x, board.y)) * step(0.86, fract(seed * 47.0)) * 0.9;
	}
	ALBEDO = colour;
	ROUGHNESS = 0.8;
	SPECULAR = 0.3;
	EMISSION = glow * night;
}
