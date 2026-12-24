shader_type spatial;
// Ordinary buildings of a city. One material draws tiles, plaster, brick, sheet metal, glass, arcades with shops,
// balconies, window grilles and roofs. UV: metres along the wall and above the floor. UV2: height, random number.
// COLOR: reflectance, and in alpha the kind of surface (see town.py).

uniform sampler2D plaster : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plaster_bump : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D brick : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D brick_bump : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D signs : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D signs_upright : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float night = 0.0;

const float BAY = 3.3;
const float ARCADE = 3.4;  // depth of the covered walk in front of the shops
const int TILED = 0, PAINTED = 1, SHEET = 2, BRICK = 3, GLASS = 4, ROOF = 5, ROOF_SHEET = 6, ROOF_TILES = 7, STEEL = 8, SHED = 9, SIGN = 10;

varying vec3 world;
varying flat vec3 base;
varying flat int code;
varying flat vec2 number;  // height of the wall in the measure of UV, random number of the building
varying flat vec3 facing;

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

float inside(vec2 at, vec2 middle, vec2 half_size, float blur) {
	vec2 off = abs(at - middle) - half_size;
	return smoothstep(blur, -blur, max(off.x, off.y));
}

vec3 shade(int i) {
	// Paint of signs, shutters and awnings.
	if (i == 0) return vec3(0.52, 0.035, 0.03);
	if (i == 1) return vec3(0.70, 0.42, 0.03);
	if (i == 2) return vec3(0.03, 0.20, 0.09);
	if (i == 3) return vec3(0.03, 0.10, 0.36);
	if (i == 4) return vec3(0.66, 0.65, 0.60);
	if (i == 5) return vec3(0.62, 0.18, 0.03);
	if (i == 6) return vec3(0.05, 0.05, 0.055);
	return vec3(0.50, 0.46, 0.36);
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	base = COLOR.rgb;
	code = int(COLOR.a * 255.0 + 0.5);
	number = UV2;
	facing = NORMAL;
}

void fragment() {
	int kind = code & 15;
	bool front = (code & 16) != 0, shops = (code & 32) != 0;
	vec3 n = normalize(NORMAL);
	vec3 up = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	float seed = number.y;
	float away = length(VERTEX);
	vec2 width = fwidth(UV);
	float blur = max(width.x, width.y);
	float near = smoothstep(60.0, 25.0, away);
	vec3 colour = base, light = vec3(0.0);
	float rough = 0.75, specular = 0.35, metal = 0.0, shadow = 1.0;
	vec3 lean = vec3(0.0);  // of the surface: along the wall, up, unused
	bool wall = kind <= 4 || kind == 9;
	vec3 right = wall ? normalize(cross(up, n)) : vec3(1.0, 0.0, 0.0);

	if (kind == SIGN) {
		// A box that stands out from the wall, with writing from top to bottom and light inside.
		float tall = number.x;
		int tone = int(fract(seed * 37.0) * 8.0);
		vec3 board = shade(tone);
		vec3 ink = tone == 4 || tone == 7 || tone == 1 ? shade(int(fract(seed * 91.0) * 4.0) == 1 ? 3 : int(fract(seed * 91.0) * 4.0)) : vec3(0.72, 0.70, 0.62);
		float wide = 0.80 + 0.24 * fract(seed * 5.0);
		vec2 on = vec2((UV.x - 0.45) / 0.86 + 0.5, (UV.y - tall * 0.5) / min(tall * 0.92, 3.44) + 0.5);
		float written = 0.0;
		vec3 across = cross(up, n);
		if (abs(on.x - 0.5) < 0.48 && abs(on.y - 0.5) < 0.49) {
			float word = floor(fract(seed * 173.0) * 64.0);
			vec2 uv = (vec2(mod(word, 16.0), floor(word / 16.0)) + vec2(on.x, 1.0 - on.y)) / vec2(16.0, 4.0);
			written = textureGrad(signs_upright, uv, dFdx(UV) / 13.8, dFdy(UV) / 13.8).r;
		}
		float rim = step(UV.y, 0.05) + step(tall - 0.05, UV.y);
		colour = mix(mix(board, ink, written), vec3(0.25), min(rim, 1.0));
		rough = 0.35;
		light += colour * night * step(0.3, fract(seed * 53.0)) * 0.9;
	} else if (!wall) {
		if (kind == ROOF) {
			float dirt = noise(world.xz / 2.7) * 0.6 + noise(world.xz / 0.6) * 0.4;
			colour *= 0.72 + 0.5 * dirt;
			colour = mix(colour, colour * vec3(0.42, 0.44, 0.40), smoothstep(0.55, 0.85, noise(world.xz / 5.0 + seed * 40.0)) * 0.7);
			rough = 0.92;
		} else if (kind == ROOF_SHEET) {
			float ribs = sin(UV.x * TAU / 0.33);
			float fade = smoothstep(0.16, 0.03, width.x);
			colour *= 1.0 - 0.18 * fade * smoothstep(0.2, 0.9, -ribs);
			colour = mix(colour, vec3(0.16, 0.07, 0.035), smoothstep(0.62, 0.9, noise(world.xz / 1.9 + seed * 70.0)) * 0.55 * step(0.5, fract(seed * 13.7)));
			rough = 0.5;
			specular = 0.45;
		} else if (kind == ROOF_TILES) {
			float fade = smoothstep(0.2, 0.04, blur);
			colour *= mix(1.0, (0.62 + 0.5 * abs(sin(UV.x * PI / 0.24))) * (0.8 + 0.2 * step(0.12, fract(UV.y / 0.28))), fade);
			colour *= 0.8 + 0.4 * noise(world.xz / 1.3);
			rough = 0.8;
		} else {
			colour *= 0.9 + 0.2 * noise(world.xz * 3.0 + world.y);
			rough = 0.32;
			metal = 0.8;
		}
	} else {
		vec3 eye = normalize(VERTEX);
		vec3 into = vec3(dot(eye, right), dot(eye, up), max(-dot(eye, n), 0.06));
		vec2 cell = floor(UV / BAY);
		vec2 at = fract(UV / BAY);
		float edge = clamp(blur / BAY, 0.003, 0.6);
		float side = hash(vec2(floor(atan(facing.x, facing.z) * 3.0) + 40.0, floor(seed * 9973.0)));  // the same for a whole wall
		float style = fract(seed * 17.31);
		float story = floor(number.x / BAY + 0.01);
		bool ground_floor = UV.y < BAY && UV.y > 0.0;
		bool above = UV.y >= BAY && UV.y < number.x || story < 1.5 && !front;

		// ---- the bare wall
		vec2 grain_uv = vec2(UV.x, -UV.y);
		if (kind == BRICK) {
			colour *= texture(brick, grain_uv / 1.6).rgb / 0.30;
		} else if (kind == TILED) {
			vec2 size = style < 0.5 ? vec2(0.235, 0.068) : vec2(0.11, 0.11);
			vec2 tile = UV / size;
			tile.x += style < 0.5 ? 0.5 * mod(floor(tile.y), 2.0) : 0.0;
			float fade = smoothstep(size.y * 0.6, size.y * 0.1, blur);
			vec2 joint = smoothstep(vec2(0.0), vec2(0.10), 0.5 - abs(fract(tile) - 0.5));
			colour *= mix(1.0, mix(0.72, 0.92 + 0.16 * hash(floor(tile) + 300.0), min(joint.x, joint.y)), fade);
			rough = mix(0.45, 0.6, 1.0 - fade);
			specular = 0.45;
		} else if (kind == SHEET) {
			float fade = smoothstep(0.12, 0.02, width.x);
			float ribs = sin(UV.x * TAU / 0.25);
			colour *= 1.0 - 0.16 * fade * smoothstep(0.1, 0.9, -ribs);
			lean.x = cos(UV.x * TAU / 0.25) * 0.28 * fade;
			colour = mix(colour, vec3(0.17, 0.08, 0.04), smoothstep(0.66, 0.9, noise(vec2(UV.x * 1.6, UV.y * 0.35) + seed * 50.0)) * 0.5 * step(0.55, fract(seed * 23.1)));
			rough = 0.48;
		} else {
			vec3 texel = texture(plaster, grain_uv / 3.0).rgb / 0.30;
			colour *= mix(vec3(1.0), texel, 0.8);
		}
		// Rain runs down from every ledge and leaves dark streaks.
		float drop = fract(UV.y / BAY);
		float thread = smoothstep(0.62, 0.95, noise(vec2(UV.x * 5.0 + seed * 90.0, floor(UV.y / BAY) * 7.0))) * (0.5 + 0.5 * noise(vec2(UV.x * 17.0, UV.y * 0.7)));
		colour *= 1.0 - (kind == GLASS ? 0.06 : 0.30) * thread * smoothstep(0.1, 1.0, drop);
		colour *= 1.0 - 0.16 * smoothstep(0.35, 0.75, noise(vec2(UV.x * 0.35 + seed * 31.0, UV.y * 0.22)));
		colour *= 0.88 + 0.12 * smoothstep(0.0, 1.0, UV.y);

		// ---- upper floors
		if (above && kind != SHED && kind != GLASS) {
			float bay_kind = hash(vec2(cell.x + 7.0, floor(seed * 7919.0) + floor(side * 50.0)));
			bool blind = !front && side < 0.30 || kind == SHEET && hash(cell + floor(seed * 777.0)) < 0.55;
			bool balcony = front && style > 0.38 && bay_kind < 0.62;
			if (!blind && balcony) {
				// A recess one metre deep behind a parapet.
				vec2 behind = UV + into.xy / into.z * 1.0;
				vec2 spot = fract(behind / BAY);
				float open = inside(at, vec2(0.5, 0.60), vec2(0.455, 0.27), edge);
				bool same = floor(behind.x / BAY) == cell.x && floor(behind.y / BAY) == cell.y;
				vec3 back = same ? mix(colour * 0.8, vec3(0.03, 0.034, 0.04), inside(spot, vec2(0.5, 0.42), vec2(0.30, 0.40), 0.01)) : colour * 0.55;
				float lamp = step(0.6, hash(cell + floor(seed * 555.0) + 9.0));
				light += open * night * lamp * vec3(1.0, 0.72, 0.42) * 0.16;
				colour = mix(colour, back * 0.5, open);
				rough = mix(rough, 0.6, open);
				if (hash(cell + floor(seed * 333.0)) < 0.35) {
					// Bars across the opening, as many people add them.
					float fade = smoothstep(0.05, 0.012, blur);
					float bars = max(smoothstep(0.42, 0.46, abs(fract(UV.x / 0.13) - 0.5)), smoothstep(0.46, 0.48, abs(fract(UV.y / 0.55) - 0.5)));
					colour = mix(colour, vec3(0.42, 0.43, 0.42) * shadow, open * mix(0.16, bars, fade));
				}
			} else if (!blind) {
				vec2 half_size = style < 0.25 ? vec2(0.43, 0.21) : vec2(mix(0.21, 0.34, bay_kind), mix(0.17, 0.24, fract(seed * 7.7)));
				vec2 middle = vec2(0.5, 0.57);
				float open = inside(at, middle, half_size, edge);
				float frame = open * (1.0 - inside(at, middle, half_size - 0.022, edge));
				float post = open * smoothstep(0.012 + edge, 0.012, abs(at.x - 0.5)) * step(edge, 0.05);
				// The pane lies behind the wall, which shows as a dark edge on top and at the side.
				vec2 behind = at + into.xy / into.z * 0.14 / BAY;
				float reveal = open * (1.0 - inside(behind, middle, half_size, 0.004)) * near;
				float luck = hash(cell + floor(seed * 1777.0));
				vec3 pane = mix(vec3(0.018, 0.022, 0.028), vec3(0.16, 0.15, 0.13), step(0.62, luck) * 0.6);
				colour = mix(colour, pane, open);
				rough = mix(rough, 0.06, open);
				specular = mix(specular, 0.6, open);
				colour = mix(colour, vec3(0.32, 0.33, 0.33), max(frame, post) * 0.9);
				rough = mix(rough, 0.45, max(frame, post));
				colour = mix(colour, base * 0.35, reveal);
				light += open * (1.0 - frame) * night * step(0.52, hash(cell * 1.7 + 3.0 + floor(seed * 300.0))) * mix(vec3(1.0, 0.66, 0.34), vec3(0.85, 0.92, 1.0), step(0.6, luck)) * (0.10 + 0.14 * luck);
				if (hash(cell + floor(seed * 131.0) + 50.0) < 0.4) {
					float fade = smoothstep(0.05, 0.012, blur);
					float bars = max(smoothstep(0.42, 0.46, abs(fract(UV.x / 0.12) - 0.5)), smoothstep(0.455, 0.48, abs(fract(UV.y / 0.5) - 0.5)));
					float cage = inside(at, middle, half_size + 0.03, edge);
					colour = mix(colour, vec3(0.45, 0.46, 0.45), cage * mix(0.14, bars, fade));
				}
				if (hash(cell + floor(seed * 211.0) + 90.0) < 0.42) {
					// The outdoor part of an air conditioner under the window.
					vec2 box = vec2(0.5 + (bay_kind - 0.5) * 0.3, 0.57 - half_size.y - 0.115);
					float unit = inside(at, box, vec2(0.125, 0.085), edge);
					float under = inside(at, box - vec2(-0.012, 0.03), vec2(0.135, 0.085), 0.02 + edge) * (1.0 - unit);
					colour *= 1.0 - 0.5 * under;
					float fan = smoothstep(0.066, 0.060, length((at - box + vec2(0.03, 0.0)))) * near;
					colour = mix(colour, mix(vec3(0.50, 0.50, 0.47), vec3(0.10), fan), unit);
				}
			}
		} else if (above && kind == SHED) {
			// A row of windows below the eaves.
			float open = inside(vec2(at.x, UV.y), vec2(0.5, number.x - 1.7), vec2(0.42, 0.55), edge * BAY);
			float post = step(0.44, abs(fract(at.x * 3.0) - 0.5)) * near;
			colour = mix(colour, mix(vec3(0.03, 0.035, 0.04), vec3(0.25), post), open);
			rough = mix(rough, 0.12, open);
		} else if (kind == GLASS && UV.y > 0.0 && !(ground_floor && shops)) {
			// Bands of glass, or a wall that is glass from top to bottom.
			float band = style < 0.6 ? inside(vec2(0.5, at.y), vec2(0.5, 0.56), vec2(1.0, 0.27), edge) : 1.0;
			vec2 pane_at = vec2(UV.x / 1.1, UV.y / 1.65);
			float frame = max(smoothstep(0.455, 0.475, abs(fract(pane_at.x) - 0.5)), smoothstep(0.47, 0.485, abs(fract(pane_at.y) - 0.5))) * smoothstep(0.3, 0.05, blur);
			vec3 pane = mix(vec3(0.02, 0.03, 0.035), vec3(0.05, 0.075, 0.08), hash(floor(pane_at) + floor(seed * 99.0)) * 0.6);
			colour = mix(colour, mix(pane, vec3(0.22), frame), band);
			rough = mix(rough, mix(0.05, 0.4, frame), band);
			specular = mix(specular, 0.7, band);
			light += band * (1.0 - frame) * night * step(0.6, hash(cell + floor(seed * 415.0))) * vec3(0.9, 0.95, 1.0) * 0.12;
		}

		// ---- the ground floor
		float shop_width = BAY * (1.0 + step(0.45, fract(seed * 5.13)));
		if (shops && ground_floor && kind != SHEET && kind != SHED) {
			// The covered walk: a real room behind the wall, found by following the line of sight.
			float beam = smoothstep(2.95 - blur, 2.95 + blur, UV.y);
			float column_at = abs(fract(UV.x / shop_width + 0.5) - 0.5) * shop_width;
			float solid = max(beam, smoothstep(0.26 + blur, 0.26 - blur, column_at));
			vec2 slope = into.xy / into.z;
			float deep = ARCADE;
			if (slope.y > 0.0) deep = min(deep, (2.95 - UV.y) / slope.y);
			if (slope.y < 0.0) deep = min(deep, UV.y / -slope.y);
			vec2 hit = UV + slope * deep;
			float shop = floor(hit.x / shop_width);
			float luck = hash(vec2(shop + 11.0, floor(seed * 4099.0)));
			vec3 room;
			vec3 glow = vec3(0.0);
			if (hit.y > 2.93) {
				room = vec3(0.30) * (0.9 + 0.1 * step(0.05, fract(hit.x / 0.6)));
				float tube = step(abs(deep - 1.7), 0.08) * step(abs(fract(hit.x / shop_width) - 0.5) * shop_width, 0.6);
				glow = vec3(0.9, 0.95, 1.0) * tube * mix(0.15, 1.2, night);
			} else if (hit.y < 0.02) {
				float check = mod(floor(hit.x / 0.3) + floor(deep / 0.3), 2.0);
				room = mix(vec3(0.20, 0.17, 0.15), vec3(0.27, 0.24, 0.21), check * smoothstep(0.3, 0.08, blur) + 0.5 * smoothstep(0.08, 0.3, blur));
			} else {
				vec2 spot = vec2(fract(hit.x / shop_width) * shop_width, hit.y);
				if (luck < 0.34) {
					float slats = 0.75 + 0.25 * smoothstep(0.2, 0.5, abs(fract(hit.y / 0.11) - 0.5) * 2.0);
					room = mix(vec3(0.36, 0.37, 0.36), shade(int(luck * 23.0)) * 0.7, step(0.17, luck)) * mix(0.88, slats, near);
				} else {
					float trade = fract(luck * 29.0);
					vec3 back = mix(vec3(0.33, 0.30, 0.25), vec3(0.40, 0.41, 0.40), step(0.5, fract(luck * 47.0)));
					float fine = smoothstep(0.14, 0.04, blur);
					if (trade < 0.45) {
						// Shelves full of small things.
						vec2 shelf = floor(vec2(hit.x / 0.17, hit.y / 0.36));
						vec3 goods = mix(vec3(0.24, 0.21, 0.18), shade(int(hash(shelf + shop * 17.0) * 8.0)), 0.42) * (0.55 + 0.5 * hash(shelf * 3.0));
						float filled = step(fract(hit.y / 0.36), 0.45 + 0.45 * hash(shelf * 7.0 + 2.0)) * step(abs(fract(hit.x / 0.17) - 0.5), 0.42);
						room = mix(vec3(0.17, 0.155, 0.13), mix(back * 0.35, goods, filled), fine);
					} else if (trade < 0.75) {
						// A place to eat: a steel counter, a board with dishes and prices, pale walls.
						room = back;
						float board = step(1.75, hit.y) * step(hit.y, 2.35) * step(0.3, spot.x) * step(spot.x, shop_width - 0.3);
						float text_there = step(0.45, fract(hit.x / 0.42)) * step(0.3, fract(hit.y / 0.15)) * step(0.35, hash(floor(vec2(hit.x / 0.07, hit.y / 0.15))));
						vec3 menu = luck < 0.6 ? vec3(0.42, 0.03, 0.025) : vec3(0.60, 0.58, 0.50);
						room = mix(room, mix(menu, luck < 0.6 ? vec3(0.62) : vec3(0.35, 0.03, 0.02), text_there * mix(0.35, 1.0, fine)), board);
						room = mix(room, vec3(0.27, 0.28, 0.28) * (0.8 + 0.3 * step(0.86, hit.y)), step(hit.y, 0.95) * step(spot.x, shop_width * 0.62));
					} else {
						// An office or a clinic behind frosted panes with a stripe in its colour.
						room = mix(back * 1.15, shade(int(luck * 61.0) % 6), step(abs(hit.y - 1.2), 0.14));
					}
					glow = room * mix(0.35, 1.3, night) * vec3(1.0, 0.94, 0.84);
					float mullion = step(abs(spot.x - shop_width * 0.5), 0.035) + step(2.38, spot.y) * step(spot.y, 2.44) + step(shop_width - 0.05, spot.x);
					room = mix(room, vec3(0.3), min(mullion, 1.0));
				}
			}
			// Daylight gets weaker towards the back.
			float shade_there = mix(0.62, 0.22, clamp(deep / ARCADE, 0.0, 1.0));
			colour = mix(room * shade_there, colour, solid);
			light += glow * (1.0 - solid) * 0.35;
			rough = mix(0.7, rough, solid);
			specular = mix(0.15, specular, solid);
			// A row of parked scooters and boxes hides the foot of the columns here and there.
		} else if (front && ground_floor) {
			// Garage shutters, doors and a window.
			float part = floor(UV.x / BAY);
			float luck = hash(vec2(part + 3.0, floor(seed * 2411.0)));
			vec2 spot = vec2(at.x, UV.y);
			if (luck < 0.5 || kind == SHEET || kind == SHED) {
				float open = inside(spot, vec2(0.5, 1.32), vec2(0.44, 1.32), edge * BAY) * step(luck, kind == SHED || kind == SHEET ? 0.6 : 1.0);
				float slats = 0.78 + 0.22 * smoothstep(0.2, 0.5, abs(fract(UV.y / 0.11) - 0.5) * 2.0);
				vec3 paint = mix(vec3(0.40, 0.41, 0.40), shade(int(fract(luck * 31.0) * 5.0)) * 0.6 + 0.08, step(0.55, fract(luck * 13.0)));
				colour = mix(colour, paint * mix(0.9, slats, near), open);
				rough = mix(rough, 0.5, open);
			} else {
				float door = inside(spot, vec2(0.26, 1.08), vec2(0.15, 1.08), edge * BAY);
				float window = inside(spot, vec2(0.71, 1.55), vec2(0.21, 0.6), edge * BAY);
				vec3 leaf = mix(vec3(0.33, 0.30, 0.27), vec3(0.15, 0.06, 0.03), step(0.5, fract(luck * 19.0))) * (0.8 + 0.2 * step(0.08, fract(UV.y / 0.5)));
				colour = mix(colour, leaf, door);
				colour = mix(colour, vec3(0.02, 0.025, 0.03), window);
				rough = mix(rough, 0.08, window);
				light += window * night * step(0.5, fract(luck * 77.0)) * vec3(1.0, 0.7, 0.4) * 0.14;
				float bars = smoothstep(0.42, 0.46, abs(fract(UV.x / 0.13) - 0.5));
				colour = mix(colour, vec3(0.4), window * mix(0.16, bars, smoothstep(0.05, 0.012, blur)));
			}
		}
		// Signs hang over the shops.
		if (shops && UV.y > 3.05 && UV.y < 4.35 && kind != GLASS) {
			float shop = floor(UV.x / shop_width);
			float luck = hash(vec2(shop + 11.0, floor(seed * 4099.0)));
			float there = step(0.2, luck) * inside(vec2(fract(UV.x / shop_width) * shop_width, UV.y), vec2(shop_width * 0.5, 3.7), vec2(shop_width * 0.5 - 0.12, 0.56), blur);
			int tone = int(fract(luck * 37.0) * 8.0);
			vec3 board = shade(tone);
			vec3 ink = tone == 4 || tone == 7 || tone == 1 ? shade(int(fract(luck * 91.0) * 4.0) == 1 ? 3 : int(fract(luck * 91.0) * 4.0)) : vec3(0.72, 0.70, 0.62);
			// One of 64 words, kept in shape: the board is wider than the writing.
			float word = floor(fract(luck * 173.0) * 64.0);
			vec2 on = vec2((fract(UV.x / shop_width) - 0.5) * shop_width / 0.92 / 4.0 + 0.5, (UV.y - 3.7) / 0.92 + 0.5);
			float written = 0.0;
			if (on.x > 0.01 && on.x < 0.99 && on.y > 0.02 && on.y < 0.98) {
				vec2 uv = (vec2(mod(word, 4.0), floor(word / 4.0)) + vec2(on.x, 1.0 - on.y)) / vec2(4.0, 16.0);
				written = textureGrad(signs, uv, dFdx(UV) / 14.7 * vec2(1.0, 0.0), dFdy(UV) / 14.7 * vec2(0.0, 1.0)).r;
			}
			vec3 sign_colour = mix(board, ink, written);
			colour = mix(colour, sign_colour, there);
			rough = mix(rough, 0.4, there);
			light += there * sign_colour * night * step(0.35, fract(luck * 53.0)) * 0.9;
		}
	}
	// Large soft stains keep big surfaces from looking printed.
	colour *= 0.88 + 0.24 * noise(world.xz / 6.0 + world.y / 5.0);
	ALBEDO = clamp(colour, 0.0, 0.9);
	ROUGHNESS = rough;
	SPECULAR = specular;
	METALLIC = metal;
	NORMAL = normalize(n + right * lean.x);
	EMISSION = light;
}
