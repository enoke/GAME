shader_type spatial;
// Ordinary buildings of a city. One material draws tiles, plaster, brick, sheet metal, glass, arcades with shops,
// balconies, window grilles and roofs. UV: metres along the wall and above the floor. UV2: height, random number.
// COLOR: reflectance, and in alpha the kind of surface (see town.py).
#include "res://shaders/wall.gdshaderinc"
#include "shade.gdshaderinc"
#include "sunlight.gdshaderinc"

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

float inside(vec2 at, vec2 middle, vec2 half_size, float blur) {
	vec2 off = abs(at - middle) - half_size;
	return smoothstep(blur, -blur, max(off.x, off.y));
}

// A box that stands out from the wall, met by the line of sight on its way to it. at: seen from its middle, on the wall.
// Gives how far below its front the box is hit (0 to 1, more when missed), and whether at a side (1) or from above or below (2).
vec2 stands_out(vec2 at, vec2 slope, vec2 half_size, float reach) {
	vec2 start = at - slope * reach, way = slope * reach;
	vec2 speed = max(abs(way), vec2(1e-4)), side = sign(way + 1e-6);
	vec2 enter = (-half_size - start * side) / speed, leave = (half_size - start * side) / speed;
	float first = max(max(enter.x, enter.y), 0.0), last = min(min(leave.x, leave.y), 1.0);
	return first < last ? vec2(first, first == 0.0 ? 0.0 : enter.x > enter.y ? 1.0 : 2.0) : vec2(9.0, 0.0);
}

vec3 frame_or(float style) {
	return style < 0.3 ? vec3(0.06) : style < 0.8 ? vec3(0.34, 0.35, 0.35) : vec3(0.16, 0.13, 0.10);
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
	vec3 n = normalize(NORMAL), plain = n;
	vec3 up = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	float seed = number.y;
	float away = length(VERTEX);
	vec2 width = fwidth(UV);
	float blur = max(width.x, width.y);
	vec2 fine = max(width * 0.7, vec2(0.004));  // what one pixel covers along and up the wall, in metres
	float near = smoothstep(60.0, 25.0, away);
	vec3 colour = base, light = vec3(0.0);
	float rough = 0.75, specular = 0.35, metal = 0.0, open = 1.0;
	float pane = 0.0;  // how much of the pixel is glass
	vec3 lean = vec3(0.0);  // of the surface: along the wall, up, unused
	bool wall = kind <= 4 || kind == 9;
	vec3 right = wall ? normalize(cross(up, n)) : vec3(1.0, 0.0, 0.0);
	vec3 eye = normalize(VERTEX);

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
		// Sun and rain have been at it for years, and the box shows its frame.
		float old = fract(seed * 29.0);
		colour = mix(colour, vec3(dot(colour, vec3(0.3, 0.5, 0.2))) * 1.1, 0.12 + 0.35 * old);
		colour = weathered(colour, rough, UV + seed * 70.0, 0.0, 3.0, tall - UV.y, 1.0, 0.25 + 0.5 * old);
		rough = 0.35;
		light += colour * night * step(0.3, fract(seed * 53.0)) * 0.9;
	} else if (!wall) {
		vec2 at = world.xz + seed * 90.0;
		vec4 old = texture(weather, at / 7.0), wide = texture(weather, at.yx / 26.0);
		if (kind == ROOF) {
			// Concrete with a coat against rain that has blistered, puddles that left rings of dirt, black algae.
			colour *= 0.62 + 0.55 * mix(old.r, wide.r, 0.5);
			colour = mix(colour, vec3(0.05, 0.052, 0.045), smoothstep(0.50, 0.85, old.b * 0.45 + wide.r * 0.65) * 0.75);
			colour *= 0.9 + 0.2 * old.a;
			// The seams of the sheets that were laid on it.
			float seam = smoothstep(0.03 + blur, 0.03, abs(fract(UV.x / 1.02) - 0.5) * 1.02) * smoothstep(0.3, 0.05, blur) * step(0.5, fract(seed * 19.0));
			colour *= 1.0 - 0.22 * seam;
			rough = mix(0.95, 0.55, smoothstep(0.6, 0.9, wide.b) * 0.6);
		} else if (kind == ROOF_SHEET) {
			float fade = smoothstep(0.16, 0.03, width.x), wave = UV.x * TAU / 0.25;
			lean.x = cos(wave) * 0.35 * fade;
			colour *= 1.0 - 0.22 * fade * smoothstep(0.0, 0.9, -sin(wave));
			float sheets = hash(vec2(floor(UV.x / 0.76), floor(seed * 977.0)));  // single sheets were replaced
			colour *= 0.82 + 0.3 * sheets;
			float age = fract(seed * 13.7);
			float rust = smoothstep(0.92 - 0.62 * age, 1.05 - 0.45 * age, old.b * 0.55 + texture(weather, vec2(UV.x / 3.0, UV.y / 9.0)).r * 0.55);
			colour = mix(colour, mix(vec3(0.15, 0.062, 0.028), vec3(0.24, 0.11, 0.05), old.a), rust * 0.85);
			colour *= 0.85 + 0.25 * wide.r;
			rough = mix(0.42, 0.9, rust);
			specular = 0.5;
		} else if (kind == ROOF_TILES) {
			float fade = smoothstep(0.2, 0.04, blur);
			float column = floor(UV.x / 0.24), row = floor(UV.y / 0.28);
			lean.x = cos(fract(UV.x / 0.24) * PI) * -0.7 * fade;
			colour *= mix(0.9, (0.55 + 0.55 * sin(fract(UV.x / 0.24) * PI)) * (0.75 + 0.25 * smoothstep(0.0, 0.25, fract(UV.y / 0.28))) * (0.78 + 0.44 * hash(vec2(column, row))), fade);
			colour *= 0.7 + 0.6 * wide.r;
			colour = mix(colour, vec3(0.045, 0.048, 0.035), smoothstep(0.45, 0.9, old.b * 0.5 + wide.b * 0.5) * 0.6);
			rough = 0.85;
		} else {
			// Stainless steel of water tanks: bands, dents, dull patches.
			float band = sin(UV.y * 9.0) * 0.5 + 0.5;
			colour *= 0.75 + 0.25 * old.r;
			lean.y = (band - 0.5) * 0.12;
			rough = 0.20 + 0.25 * old.b;
			metal = 0.9;
		}
	} else {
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
			vec4 laid = texture(brick, grain_uv / 1.76);
			colour = mix(vec3(0.27, 0.25, 0.21), colour, smoothstep(0.3, 0.7, laid.a)) * laid.rgb / 0.30;
			vec4 bump = texture(brick_bump, grain_uv / 1.76);
			lean.xy += (bump.xy * 2.0 - 1.0) * near;
			rough = bump.a;
		} else if (kind == TILED) {
			vec2 size = style < 0.5 ? vec2(0.235, 0.068) : vec2(0.11, 0.11);
			vec2 tile = UV / size;
			tile.x += style < 0.5 ? 0.5 * mod(floor(tile.y), 2.0) : 0.0;
			float fade = smoothstep(size.y * 0.6, size.y * 0.1, blur);
			vec2 joint = smoothstep(vec2(0.0), vec2(0.10), 0.5 - abs(fract(tile) - 0.5));
			float whim = hash(floor(tile) + 300.0);
			colour *= mix(1.0, mix(0.62, 0.86 + 0.24 * whim, min(joint.x, joint.y)), fade);
			// Here and there a tile has come off or was replaced by another one.
			colour = mix(colour, mix(vec3(0.20, 0.19, 0.17), base * 1.35, step(0.5, fract(whim * 77.0))), step(0.992, hash(floor(tile / 2.0) + 90.0)) * fade * step(0.4, fract(seed * 71.0)));
			lean.xy += (vec2(hash(floor(tile) + 11.0), hash(floor(tile) + 57.0)) - 0.5) * 0.05 * fade;
			rough = mix(0.32, 0.55, 1.0 - fade);
			specular = 0.45;
		} else if (kind == SHEET) {
			float fade = smoothstep(0.12, 0.02, width.x);
			float ribs = sin(UV.x * TAU / 0.25);
			colour *= 1.0 - 0.16 * fade * smoothstep(0.1, 0.9, -ribs);
			lean.x = cos(UV.x * TAU / 0.25) * 0.28 * fade;
			colour *= 0.86 + 0.24 * hash(vec2(floor(UV.x / 0.76), floor(seed * 677.0)));
			float age = fract(seed * 23.1);
			float rust = smoothstep(0.95 - 0.5 * age, 1.08 - 0.4 * age, texture(weather, vec2(UV.x / 2.6 + seed * 9.0, -UV.y / 9.0)).b * 0.6 + texture(weather, vec2(UV.x / 11.0, -UV.y / 14.0) + seed * 5.0).r * 0.5);
			colour = mix(colour, vec3(0.16, 0.068, 0.032), rust * 0.8);
			rough = mix(0.45, 0.9, rust);
		} else {
			vec3 texel = texture(plaster, grain_uv / 3.0).rgb / 0.30;
			colour *= mix(vec3(1.0), texel, 0.8);
			lean.xy += (texture(plaster_bump, grain_uv / 3.0).xy * 2.0 - 1.0) * near * 0.8;
		}
		// Every floor ends in a ledge from which rain runs down. Houses are differently old and not equally cared for.
		float age = fract(seed * 43.7);
		float drop = min(number.x - UV.y + 0.3, (1.0 - fract(UV.y / BAY)) * BAY + 0.5);
		vec3 bare = weathered(colour, rough, UV + vec2(seed * 331.0 + side * 57.0, seed * 171.0), 0.0, max(UV.y, 0.0), kind == GLASS ? 5.0 : drop, 1.0, kind == GLASS ? 0.25 : 0.35 + 0.6 * age);
		colour = bare;
		vec2 slope = into.xy / into.z;
		vec3 sun = (VIEW_MATRIX * vec4(sunward, 0.0)).xyz;
		vec3 from = vec3(dot(sun, right), dot(sun, up), max(dot(sun, plain), 0.04));

		// ---- upper floors
		if (above && kind != SHED && kind != GLASS) {
			float bay_kind = hash(vec2(cell.x + 7.0, floor(seed * 7919.0) + floor(side * 50.0)));
			float luck = hash(cell + floor(seed * 1777.0));
			bool blind = !front && side < 0.30 || kind == SHEET && hash(cell + floor(seed * 777.0)) < 0.55;
			bool balcony = front && style > 0.38 && bay_kind < 0.62;
			bool shut = balcony && hash(cell + floor(seed * 919.0)) < 0.5;  // many people close their balcony with windows
			vec2 spot = (at - vec2(0.5, 0.57)) * BAY;
			vec3 frame_paint = fract(seed * 61.0) < 0.55 ? vec3(0.36, 0.37, 0.37) : fract(seed * 61.0) < 0.75 ? vec3(0.09, 0.05, 0.03) : vec3(0.52, 0.52, 0.49);
			// The edge of the floor stands out a little and throws a line of shadow.
			float ledge = step(0.35, fract(seed * 83.0)) * step(float(kind), 1.5);
			float edge_line = abs(fract(UV.y / BAY + 0.5) - 0.5) * BAY;
			colour *= 1.0 - 0.45 * ledge * smoothstep(0.30 + fine.y, 0.12, edge_line) * step(0.5, fract(UV.y / BAY)) * step(0.09, edge_line);
			colour = mix(colour, bare * 1.12, ledge * smoothstep(0.09 + fine.y, 0.09 - fine.y, edge_line));
			if (!blind && balcony && !shut) {
				// A recess behind a parapet: door, window, and what people keep there.
				vec2 half_size = vec2(BAY * 0.47, 0.98), here = spot - vec2(0.0, 0.12);
				float gap = inside(here, vec2(0.0), half_size, max(fine.x, fine.y));
				vec2 room_at = here + half_size;  // from the lower left corner of the opening
				float deep = 1.15;
				float reach_x = (slope.x > 0.0 ? half_size.x * 2.0 - room_at.x : room_at.x) / max(abs(slope.x), 1e-3);
				float reach_y = (slope.y > 0.0 ? half_size.y * 2.0 - room_at.y : 9.0) / max(abs(slope.y), 1e-3);
				float hit_at = min(deep, min(reach_x, reach_y));
				vec2 hit = room_at + slope * hit_at;
				vec3 back = bare * (hit_at == deep ? 0.85 : hit_at == reach_y ? 0.95 : 0.72);
				float glassy = 0.0;
				if (hit_at == deep) {
					float door = step(abs(hit.x - 0.9), 0.75) * step(hit.y, 1.45), beside = step(abs(hit.x - 2.2), 0.45) * step(0.35, hit.y) * step(hit.y, 1.45);
					float bars = step(0.70, abs(hit.x - 0.9)) * door + step(abs(hit.x - 0.9), 0.04) * door + step(0.41, abs(hit.x - 2.2)) * beside;
					glassy = max(door, beside) * (1.0 - min(bars, 1.0));
					back = mix(back, mix(vec3(0.035), curtain(vec2(fract(hit.x / 1.5), hit.y / 1.5), luck, blur).rgb * 0.5, step(0.4, luck)), glassy);
					back = mix(back, frame_paint, min(bars, 1.0));
				}
				// Washing on a line, in the front third.
				vec2 line = room_at + slope * 0.4;
				float piece = floor(line.x / 0.42), wash = hash(vec2(piece, luck * 1000.0));
				float hangs = step(0.72, fract(luck * 37.0)) * step(wash, 0.7) * step(abs(fract(line.x / 0.42) - 0.5), 0.40) * step(1.82 - 0.35 - 0.6 * wash, line.y) * step(line.y, 1.82) * step(0.4, hit_at) * near;
				back = mix(back, mix(shade(int(wash * 11.0)), vec3(0.45), 0.55) * 0.8, hangs);
				float sunny = step(hit_at, 0.05) + inside(here + slope * hit_at + from.xy / from.z * hit_at, vec2(0.0), half_size, 0.03);
				back *= mix(0.30, 1.0, min(sunny, 1.0)) * mix(1.0, 0.62, hit_at / deep);
				float lamp = step(0.6, hash(cell + floor(seed * 555.0) + 9.0));
				light += gap * night * lamp * vec3(1.0, 0.72, 0.42) * mix(0.10, 0.5, glassy) * 0.5;
				colour = mix(colour, back, gap);
				rough = mix(rough, 0.6, gap);
				// The parapet: a wall like the rest, or a railing.
				if (fract(seed * 101.0) < 0.45) {
					float low = inside(spot, vec2(0.0, -1.30), vec2(BAY * 0.47, 0.46), max(fine.x, fine.y));
					float fade = smoothstep(0.06, 0.015, blur);
					float bars = max(step(0.40, abs(fract(UV.x / 0.12) - 0.5)), step(0.42, abs(spot.y + 1.30)));
					colour = mix(colour, mix(bare * 0.35, frame_paint, mix(0.25, bars, fade)), low);
				}
			} else if (!blind) {
				vec2 half_size = shut ? vec2(BAY * 0.45, 0.78) : (style < 0.25 ? vec2(0.43, 0.21) : vec2(mix(0.21, 0.34, bay_kind), mix(0.17, 0.24, fract(seed * 7.7)))) * BAY;
				float deep = shut ? 0.05 : 0.14;
				vec2 behind = spot + slope * deep;
				vec2 lap = half_size - abs(behind);
				float gap = inside(spot, vec2(0.0), half_size, max(fine.x, fine.y));
				float clear = inside(behind, vec2(0.0), half_size, max(fine.x, fine.y));
				// Sliding windows: two sashes in two rails, often a fixed row of panes above.
				float sashes = half_size.x > 1.0 ? 4.0 : 2.0;
				float part = abs(fract((behind.x + half_size.x) / (2.0 * half_size.x) * sashes) - 0.5) * 2.0 * half_size.x / sashes;
				float frame = 1.0 - inside(behind, vec2(0.0), half_size - 0.045, max(fine.x, fine.y));
				frame = max(frame, smoothstep(half_size.x / sashes - 0.028 - fine.x, half_size.x / sashes - 0.028 + fine.x, part));
				float high = half_size.y * (fract(seed * 47.0) < 0.6 ? 0.36 : 3.0);
				frame = max(frame, smoothstep(0.028 + fine.y, 0.028 - fine.y, abs(behind.y - high)));
				float sunny = mix(1.0, inside(behind + from.xy / from.z * deep, vec2(0.0), half_size, 0.015 + max(fine.x, fine.y)), 0.75);
				vec4 cloth = curtain(behind / half_size * 0.5 + 0.5, fract(luck * 3.3 + 0.1), blur / half_size.x);
				vec4 view = room(vec2(behind.x + BAY * 0.5, behind.y + BAY * 0.57) + cell * BAY, into, vec2(BAY), floor(seed * 400.0));
				view.rgb = mix(view.rgb, vec3(0.025), smoothstep(0.1, 0.5, blur));
				float shows = gap * clear * (1.0 - frame);
				cloth.a *= shows;
				vec3 reveal = bare * (behind.y > half_size.y ? 0.32 : behind.y < -half_size.y ? 1.05 : 0.6);
				colour = mix(colour, mix(reveal, mix(mix(vec3(0.012), cloth.rgb * 0.55, cloth.a), frame_paint, frame) * sunny, clear), gap);
				vec3 lamp = mix(vec3(1.0, 0.66, 0.34), vec3(0.85, 0.92, 1.0), step(0.6, luck));
				light += (view.rgb * open_light * (1.0 - cloth.a) * mix(vec3(1.0), vec3(0.6, 0.95, 0.85), step(0.7, fract(seed * 39.0))) + (mix(view.rgb * 1.3, cloth.rgb * 0.16, cloth.a) + 0.01) * lamp * night * view.a) * shows;
				pane = shows;
				rough = mix(rough, mix(0.4, 0.05, pane), gap);
				// Rain that ran from both ends of the sill.
				vec2 sill = spot + vec2(0.0, half_size.y);
				float runs = smoothstep(0.14, 0.0, abs(abs(spot.x) - half_size.x)) * smoothstep(-1.2, -0.05, sill.y) * step(sill.y, 0.0) * texture(weather, vec2(UV.x + seed * 40.0, -UV.y) / 2.2).r;
				colour *= 1.0 - (0.35 + 0.35 * age) * runs * (1.0 - gap);
				// A cage of bars that stands out from the wall, as many people add it.
				if (hash(cell + floor(seed * 131.0) + 50.0) < 0.36 && !shut) {
					const float REACH = 0.32;
					vec2 hull = half_size + 0.10;
					vec2 met = stands_out(spot, slope, hull, REACH);
					float fade = smoothstep(0.05, 0.012, blur);
					vec2 thrown = spot + from.xy / from.z * REACH;  // its shadow on the wall
					float net = max(smoothstep(0.42, 0.46, abs(fract(thrown.x / 0.12) - 0.5)), smoothstep(0.455, 0.48, abs(fract(thrown.y / 0.45) - 0.5)));
					colour *= 1.0 - inside(thrown, vec2(0.0), hull, 0.02) * mix(0.2, net, fade) * 0.5;
					if (met.x < 1.0) {
						vec2 touch = spot - slope * REACH * (1.0 - met.x);
						float along = met.y == 1.0 ? met.x * REACH : touch.x, over = met.y == 2.0 ? met.x * REACH : touch.y;
						float bars = max(smoothstep(0.42, 0.46, abs(fract(along / 0.12) - 0.5)), smoothstep(0.455, 0.48, abs(fract(over / 0.45) - 0.5)));
						bars = max(bars, met.y == 0.0 ? smoothstep(-0.03, -0.015, max(abs(touch.x) - hull.x, abs(touch.y) - hull.y)) : 0.0);
						vec3 iron = mix(vec3(0.42, 0.43, 0.42), vec3(0.20, 0.12, 0.08), step(0.6, age) * texture(weather, UV / 1.5).b);
						float covers = mix(met.y == 0.0 ? 0.20 : 0.45, bars, fade);
						colour = mix(colour, iron * (met.y == 2.0 ? 0.6 : 1.0), covers);
						light *= 1.0 - covers;
						pane *= 1.0 - covers;
						rough = mix(rough, 0.5, covers);
					}
				}
				if (hash(cell + floor(seed * 211.0) + 90.0) < 0.42 && !shut) {
					// The outdoor part of an air conditioner under the window, with the stain of its water.
					const float REACH = 0.30;
					vec2 place = vec2((bay_kind - 0.5) * 0.9, -half_size.y - 0.42), hull = vec2(0.40, 0.27), from_it = spot - place;
					vec2 thrown = from_it + from.xy / from.z * REACH * 0.6;
					colour *= 1.0 - 0.6 * inside(thrown, vec2(0.0), hull, 0.10);
					float wet = smoothstep(0.16, 0.0, abs(from_it.x - 0.2)) * smoothstep(-2.4, -0.2, from_it.y) * step(from_it.y, 0.0);
					colour *= 1.0 - 0.5 * wet * texture(weather, vec2(UV.x * 1.5, -UV.y * 0.3)).r;
					vec2 met = stands_out(from_it, slope, hull, REACH);
					if (met.x < 1.0) {
						vec2 touch = from_it - slope * REACH * (1.0 - met.x);
						vec3 metal_box = mix(vec3(0.50, 0.49, 0.45), vec3(0.36, 0.33, 0.27), age) * (0.8 + 0.3 * texture(weather, UV / 1.7 + seed).r);
						if (met.y == 0.0) {
							float far_out = length(touch + vec2(0.10, 0.0));
							float rings = 0.55 + 0.45 * smoothstep(0.2, 0.5, abs(fract(far_out / 0.028) - 0.5));
							metal_box = mix(metal_box, vec3(0.07) * rings * 1.6, smoothstep(0.225 + fine.x, 0.225 - fine.x, far_out));
						} else {
							metal_box *= met.y == 2.0 ? (slope.y > 0.0 ? 0.35 : 1.1) : 0.75 + 0.2 * step(0.5, fract(touch.y / 0.04));
						}
						colour = metal_box;
						light *= 0.0;
						pane = 0.0;
						rough = 0.5;
					}
				}
			}
		} else if (above && kind == SHED) {
			// A row of windows below the eaves.
			vec2 half_size = vec2(BAY * 0.46, 0.6), spot = vec2((at.x - 0.5) * BAY, UV.y - number.x + 1.7);
			float gap = inside(spot, vec2(0.0), half_size, max(fine.x, fine.y));
			vec2 behind = spot + slope * 0.08;
			float frame = max(1.0 - inside(behind, vec2(0.0), half_size - 0.05, max(fine.x, fine.y)), smoothstep(0.03 + fine.x, 0.03 - fine.x, abs(abs(behind.x) - half_size.x * 0.34)));
			pane = gap * (1.0 - frame);
			colour = mix(colour, mix(vec3(0.015), vec3(0.28), frame), gap);
			light += room(UV + slope * 0.08, into, vec2(BAY, 5.0), floor(seed * 90.0)).rgb * open_light * 0.6 * pane;
			rough = mix(rough, 0.12, gap);
		} else if (kind == GLASS && UV.y > 0.0 && !(ground_floor && shops)) {
			// Bands of glass, or a wall that is glass from top to bottom.
			vec2 sheet = vec2(1.1, 1.65), pane_at = UV / sheet;
			vec2 off = (0.5 - abs(fract(pane_at) - 0.5)) * sheet;
			float band = style < 0.6 ? inside(vec2(0.0, (at.y - 0.56) * BAY), vec2(0.0), vec2(9.0, 0.92), fine.y) : 1.0;
			float frame = max(smoothstep(0.03 + fine.x, 0.03 - fine.x, off.x), smoothstep(0.035 + fine.y, 0.035 - fine.y, off.y)) * smoothstep(0.5, 0.1, blur);
			// Behind the edge of each floor the glass has no room but a dark board.
			float board = style < 0.6 ? 0.0 : smoothstep(0.16, 0.12, abs(at.y - 0.02)) + smoothstep(0.86, 0.90, at.y);
			vec4 view = room(UV, into, vec2(BAY * 1.5, BAY), floor(seed * 700.0));
			float luck = hash(floor(pane_at) + floor(seed * 99.0));
			vec4 cloth = curtain(fract(pane_at), luck, blur);
			cloth.a *= step(luck, 0.35);
			vec3 tinted = mix(vec3(0.55, 0.85, 0.80), vec3(0.65, 0.80, 0.95), step(0.5, fract(seed * 31.0)));
			pane = band * (1.0 - frame);
			vec3 inner = mix(vec3(0.014), cloth.rgb * 0.35 * tinted, cloth.a);
			colour = mix(colour, mix(mix(inner, vec3(0.03, 0.035, 0.04), min(board, 1.0)), frame_or(style), frame), band);
			light += pane * (1.0 - min(board, 1.0)) * (1.0 - cloth.a) * tinted * (view.rgb * open_light * 0.7 + view.rgb * night * view.a * 0.9);
			rough = mix(rough, mix(0.05, 0.4, frame), band);
			specular = mix(specular, 1.0, pane);
		}

		// ---- the ground floor
		float shop_width = BAY * (1.0 + step(0.45, fract(seed * 5.13)));
		if (shops && ground_floor && kind != SHEET && kind != SHED) {
			// The covered walk: a real room behind the wall, found by following the line of sight.
			float beam = smoothstep(2.95 - blur, 2.95 + blur, UV.y);
			float column_at = abs(fract(UV.x / shop_width + 0.5) - 0.5) * shop_width;
			float solid = max(beam, smoothstep(0.26 + blur, 0.26 - blur, column_at));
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
			float shade_there = mix(0.55, 0.13, clamp(deep / ARCADE, 0.0, 1.0));
			// Dirt gathers in the corners and along the floor.
			shade_there *= 0.75 + 0.25 * smoothstep(0.0, 0.5, min(hit.y, 2.93 - hit.y));
			shade_there *= 0.7 + 0.5 * texture(weather, hit / 5.0).r;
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
				float door_open = inside(spot, vec2(0.5, 1.32), vec2(0.44, 1.32), edge * BAY) * step(luck, kind == SHED || kind == SHEET ? 0.6 : 1.0);
				float slats = 0.78 + 0.22 * smoothstep(0.2, 0.5, abs(fract(UV.y / 0.11) - 0.5) * 2.0);
				vec3 paint = mix(vec3(0.40, 0.41, 0.40), shade(int(fract(luck * 31.0) * 5.0)) * 0.6 + 0.08, step(0.55, fract(luck * 13.0)));
				// Shutters are the first to fade, rust and get dirty hands.
				paint = mix(paint, vec3(dot(paint, vec3(0.33))) * 1.1, 0.45);
				float dull = 0.6;
				paint = weathered(paint, dull, UV + luck * 60.0, 0.0, UV.y, 2.64 - UV.y, 1.0, 0.85);
				colour = mix(colour, paint * mix(0.9, slats, near), door_open);
				rough = mix(rough, 0.5, door_open);
			} else {
				float door = inside(spot, vec2(0.26, 1.08), vec2(0.15, 1.08), edge * BAY);
				float window = inside(spot, vec2(0.71, 1.55), vec2(0.21, 0.6), edge * BAY);
				vec3 leaf = mix(vec3(0.33, 0.30, 0.27), vec3(0.15, 0.06, 0.03), step(0.5, fract(luck * 19.0))) * (0.8 + 0.2 * step(0.08, fract(UV.y / 0.5)));
				colour = mix(colour, leaf, door);
				colour = mix(colour, vec3(0.02, 0.025, 0.03), window);
				rough = mix(rough, 0.08, window);
				light += window * (night * step(0.5, fract(luck * 77.0)) * vec3(1.0, 0.7, 0.4) * 0.14 + room(UV, into, vec2(BAY), floor(seed * 50.0)).rgb * open_light * 0.8);
				pane = window * 0.8;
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
			// Tubes behind the sheet shine unevenly, the sun bleaches it, dirt runs over it.
			float old = fract(luck * 29.0), dull = 0.4;
			sign_colour = mix(sign_colour, vec3(dot(sign_colour, vec3(0.3, 0.5, 0.2))) * 1.15, 0.10 + 0.40 * old);
			sign_colour = weathered(sign_colour, dull, UV + luck * 90.0, 0.0, 3.0, 4.3 - UV.y, 1.0, 0.2 + 0.55 * old);
			sign_colour *= 1.0 - 0.5 * smoothstep(0.50, 0.545, abs(UV.y - 3.7));
			colour = mix(colour, sign_colour, there);
			rough = mix(rough, 0.4, there);
			light += there * sign_colour * night * step(0.35, fract(luck * 53.0)) * 0.9;
		}
	}
	n = normalize(n + right * lean.x + (wall ? up * lean.y : vec3(0.0)));
	if (pane > 0.0) {
		vec2 sheet = floor(UV / vec2(1.1, 1.65)) + floor(seed * 100.0);
		vec3 wavy = plain + right * (hash(sheet) - 0.5) * 0.022 + up * (hash(sheet + 31.0) - 0.5) * 0.022;
		n = normalize(mix(n, wavy, pane));
		vec3 way = (INV_VIEW_MATRIX * vec4(reflect(eye, n), 0.0)).xyz;
		vec4 mirror = stands_before(across(world, way, UV.y, rough), world, mat3(INV_VIEW_MATRIX) * plain, way);
		RADIANCE = vec4(mirror.rgb, mirror.a * pane);
		specular = max(specular, mix(specular, 0.72, pane));
	}
	ALBEDO = clamp(colour, 0.0, 0.9);
	ROUGHNESS = rough;
	SPECULAR = specular;
	METALLIC = metal;
	NORMAL = n;
	AO = mix(open, 1.0, pane * 0.4);
	EMISSION = light;
	float sky_seen = sky_share((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, mat3(INV_VIEW_MATRIX) * NORMAL);
	AO *= sky_seen;
	SPECULAR *= mix(sky_seen, 1.0, pane);  // what stands around is in the mirror already
	polish = SPECULAR;
}
