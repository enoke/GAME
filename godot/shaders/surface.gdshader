shader_type spatial;
// Walls, roofs and floors of models. UV holds metres, COLOR the reflectance and in alpha how much of the sky is seen from there.
// UV2: height above the ground + 64 (0 in models that do not know it), distance below the upper edge of the wall.
#include "res://shaders/wall.gdshaderinc"
#include "shade.gdshaderinc"
#include "gate.gdshaderinc"
#include "sunlight.gdshaderinc"

uniform sampler2D albedo_height : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_rough : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D stones : hint_default_black, filter_linear_mipmap_anisotropic, repeat_enable;  // a number for every stone of the picture
uniform bool textured = false;
uniform bool shapeless = false;  // no joints or boards in the picture
uniform bool paved = false;  // stones have numbers
uniform vec4 mortar = vec4(0.0);  // reflectance of the joints, and 1 where they are not of the stuff of the stones
uniform int windows = 0;  // 1 single windows, 2 bands of glass or glass walls, 3 every sheet is one window, see WINDOW in mesh.py, 4 leaves of glass doors
uniform vec4 slabs = vec4(0.0);  // stone comes in slabs: width and height on walls, then on floors, in metres
uniform vec4 glazed_tiles = vec4(0.0);  // small tiles on a wall: width, height and joint in metres, 1 where they are laid in bond, 2 where a course of small ones lies between upright slabs
uniform float tile = 3.0;
uniform float spotty = 1.0;  // how much of the picture's light and dark is seen: paint covers most of it
uniform float roughness = 0.7;
uniform float metallic = 0.0;
uniform float relief = 1.0;  // how strongly the normals work
uniform float worn = 0.8;  // how much the material shows of the weather
uniform float glow = 0.0;
uniform float floodlight = 0.0;
instance uniform float lit = 0.0;  // lamps that shine on a whole landmark
uniform float night = 0.0;
uniform bool glass = false;
uniform bool glazed = false;  // glass lets the sun into the house that the player is in
uniform bool doorway = false;  // stands for an open door as long as nobody is near
global uniform vec4 room_place;  // middle, cosine and sine of that house
global uniform vec4 room_size;  // half its width and depth, lowest and highest point
const float NEUTRAL = 0.30;
const vec2 BAY = vec2(2.8, 3.3);
const float SILL = 0.577;  // upward part of the normal of a window sill, see ledge in landmarks/nthu/kit.py

varying vec3 world;
varying flat vec3 tint;  // not blended, so numbers drawn from it stay the same over a whole wall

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
	bool thin = IN_SHADOW_PASS && abs(NORMAL.y - SILL) < 0.012;  // sills stand out less than a grain of the shadow map, it would show as the teeth of a saw
	if (thin || doorway && distance(world, CAMERA_POSITION_WORLD) < 17.0) {
		VERTEX = vec3(uintBitsToFloat(0x7FC00000u));  // one lost corner takes the whole triangle away
	}
}

// Share of a pixel inside a box around the middle, each side blurred by its own measure, so windows far away melt into the wall.
float inside(vec2 at, vec2 half_size, vec2 blur) {
	vec2 edge = smoothstep(-blur, blur, half_size - abs(at));
	return edge.x * edge.y;
}

// Share of a pixel that a bar covers: how far its middle is, half its width, width of the pixel.
float strip(float away, float half_width, float pixel) {
	return clamp((min(away + pixel * 0.5, half_width) - max(away - pixel * 0.5, -half_width)) / pixel, 0.0, 1.0);
}

// Light of lamps that stand at the foot of a wall and shine up along it: relief shows from below, roofs stay dark.
float from_below(vec3 bumped, vec3 flat_wall) {
	return max(dot(bumped, normalize(flat_wall * vec3(0.7, 0.3, 0.7) - vec3(0.0, 0.7, 0.0))), 0.0) * 1.4;
}

// One lamp every five metres, whose cone gets wider and weaker on its way up, and larger ones that reach the top.
float cones(float along, float high) {
	float beside = (fract(along / 5.0) - 0.5) * 5.0 / (0.7 + 0.22 * high);
	return 0.35 * exp(-high / 60.0) + 0.8 * exp(-high / 9.0) * mix(1.0, 1.5 * exp(-beside * beside), exp(-high / 7.0));
}

void fragment() {
	vec3 n = normalize(NORMAL), plain = n;
	vec3 out_there = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
	// Tangents from the screen, because the files carry none.
	vec3 px = dFdx(VERTEX), py = dFdy(VERTEX);
	vec2 ux = dFdx(UV), uy = dFdy(UV);
	float turn = ux.x * uy.y - uy.x * ux.y;
	bool known = abs(turn) > 1e-12;
	vec3 t = known ? normalize((px * uy.y - py * ux.y) / turn) : vec3(1.0, 0.0, 0.0);
	vec3 b = known ? normalize((py * ux.x - px * uy.x) / turn) : vec3(0.0, 1.0, 0.0);
	vec2 width = abs(ux) + abs(uy);  // metres in one pixel

	float open = COLOR.a, ground = UV2.x > 0.0 ? UV2.x - 64.0 : 6.0, drop = UV2.x > 0.0 ? UV2.y : 6.0;
	float rough = roughness, metal = metallic, specular = 0.4, hollow = 1.0;
	vec3 colour = COLOR.rgb;
	if (metallic < 0.5) {
		// Paint fades. No wall that has stood in the sun keeps a pure colour.
		float grey = dot(colour, vec3(0.2126, 0.7152, 0.0722)), high = max(colour.r, max(colour.g, colour.b));
		float vivid = 1.0 - min(colour.r, min(colour.g, colour.b)) / max(high, 1e-3);
		colour = mix(colour, vec3(grey) * 1.05, 0.30 * vivid * vivid);
	}
	vec2 uv = vec2(UV.x, -UV.y) / tile;
	if (textured) {
		vec4 near = texture(albedo_height, uv);
		// Without the large spots of the picture itself. They come back every few metres, the traces of weather do not.
		vec3 broad = textureLod(albedo_height, uv, float(textureQueryLevels(albedo_height)) - 4.0).rgb;
		colour *= mix(vec3(1.0), near.rgb / mix(vec3(NEUTRAL), broad, 0.85), spotty);
		if (shapeless) {
			// The same picture once more at another size and turned, so the repeats do not line up on large walls.
			vec2 wide = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * uv * 0.17;
			colour *= mix(1.0, dot(texture(albedo_height, wide).rgb, vec3(0.333)) / NEUTRAL, 0.45 * spotty);
		}
		hollow = smoothstep(0.0, 0.45, near.a);
		if (paved) {
			// Every stone has a tone of its own, never the same in two repeats.
			float number = texture(stones, uv).r;
			float whim = hash(floor(uv) + 17.0);
			float clear = smoothstep(0.03, 0.01, max(width.x, width.y) / tile) * step(0.08, number);
			vec2 tone = vec2(sin(number * 91.0 + whim * 40.0), sin(number * 57.0 + whim * 71.0));
			colour *= mix(vec3(1.0), (1.0 + (0.24 - 0.10 * mortar.a) * tone.x) * mix(vec3(1.0), vec3(1.08, 1.0, 0.88), tone.y), clear);
			float joint = mix(0.22, smoothstep(0.10, 0.04, number), clear);
			colour = mix(colour, mortar.rgb * near.rgb / NEUTRAL, joint * mortar.a);
		}
	}
	if (textured || relief < 1.0) {
		vec4 bump = texture(normal_rough, uv);
		rough = textured ? bump.a : roughness * (0.8 + 0.4 * bump.a);
		vec3 m = bump.rgb * 2.0 - 1.0;
		m.xy *= relief;
		n = normalize(t * m.x + b * m.y + n * m.z);
	}
	bool upright = abs(out_there.y) < 0.3;
	vec2 slab = upright ? slabs.xy : out_there.y > 0.97 ? slabs.zw : vec2(0.0);
	if (slab.x > 0.0) {
		vec2 at = UV / slab;
		at.x += upright ? 0.5 * mod(floor(at.y), 2.0) : 0.0;  // walls are laid in bond
		vec2 away = (0.5 - abs(fract(at) - 0.5)) * slab;
		vec2 line = smoothstep(vec2(0.003) + width, vec2(0.0), away) * min(vec2(0.005) / width, vec2(1.0));
		float far = smoothstep(0.35, 0.05, max(width.x / slab.x, width.y / slab.y));
		vec2 number = floor(at) + floor(tint.rg * 700.0);
		colour *= (1.0 + (hash(number) - 0.5) * 0.20 * far) * (1.0 - 0.62 * max(line.x, line.y));
		n = normalize(n + t * (hash(number + 5.0) - 0.5) * 0.012 + b * (hash(number + 9.0) - 0.5) * 0.012);
	}
	if (glazed_tiles.x > 0.0) {
		vec2 at = UV / glazed_tiles.xy;
		bool courses = glazed_tiles.w > 1.5;
		at.x += courses ? 0.0 : 0.5 * mod(floor(at.y), 2.0) * glazed_tiles.w;
		vec2 away = (0.5 - abs(fract(at) - 0.5)) * glazed_tiles.xy, half_joint = vec2(glazed_tiles.z * 0.5);
		if (courses) {
			away.y = min(away.y, abs(fract(at.y) - 0.77) * glazed_tiles.y);
			away.x = fract(at.y) > 0.77 ? min(away.x, abs(fract(at.x) - 0.42) * glazed_tiles.x) : away.x;
		}
		// A joint thinner than a pixel still darkens it by its share.
		vec2 line = smoothstep(half_joint + width * 0.6, half_joint - width * 0.6, away) * min(vec2(glazed_tiles.z) / max(width, vec2(1e-4)), vec2(1.0));
		float joint = 1.0 - (1.0 - line.x) * (1.0 - line.y);
		float clear = smoothstep(0.9, 0.25, max(width.x / glazed_tiles.x, width.y / glazed_tiles.y));
		vec2 number = floor(at) + floor(tint.rg * 700.0);
		float whim = hash(number);
		// Boxes of tiles differ a little, and where some fell off, others were set in.
		vec2 box = vec2(UV.x / 2.6 + 0.37 * floor(UV.y / 1.3), UV.y / 1.3);
		colour *= (1.0 + (whim - 0.5) * 0.08 * clear) * (0.955 + 0.09 * hash(floor(box) + floor(tint.gb * 500.0)));
		colour *= 1.0 - 0.07 * step(0.985, hash(floor(at / vec2(5.0, 7.0)) + 63.0));
		// Cement is darker than pale tiles and paler than dark ones.
		vec3 cement = vec3(0.20, 0.19, 0.175) * mix(1.25, 0.65, smoothstep(0.10, 0.30, colour.g)) * (courses ? 0.4 : 1.0);  // slabs hang before a dark gap
		colour = mix(colour, mix(cement, colour, courses ? 0.05 : 0.25), joint * (courses ? 0.95 : 0.8));
		n = normalize(n + (t * (hash(number + 5.0) - 0.5) + b * (hash(number + 9.0) - 0.5)) * 0.03 * clear);
		rough = mix(mix(0.40, 0.30 + 0.16 * whim, clear), 0.85, joint);
		rough = mix(rough, 0.85, smoothstep(0.6, 0.9, out_there.y));  // feet and dust take the gloss from floors
		specular = 0.5;
	}
	vec2 spot = UV + tint.rg * 131.0;  // walls of different colour do not wear the same stains
	colour = weathered(colour, rough, spot, out_there.y, ground, drop, open, worn);
	vec3 bare = colour;
	vec3 light = COLOR.rgb * glow * mix(0.3, 1.0, night);
	float beamed = (floodlight + lit) * night > 0.0 ? from_below((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz, out_there) : 0.0;
	light += COLOR.rgb * floodlight * night * (0.12 + 0.6 * beamed);
	vec4 mirror = vec4(0.0);
	vec3 let_in = open_light * mix(0.2, 1.0, sky_share(world, out_there));  // rooms on a court get less of the day
	float pane = 0.0;  // how much of the pixel is glass

	vec3 eye = normalize(VERTEX);
	vec3 into = vec3(dot(eye, t), dot(eye, b), max(-dot(eye, plain), 0.06));
	if (glass) {
		pane = 1.0;
		vec3 behind = COLOR.rgb * let_in * 0.06;
		if (upright && known) {
			vec4 view = room(UV, into, vec2(4.2, 3.3), 3.0);
			behind = view.rgb * let_in * mix(vec3(1.0), COLOR.rgb / max(COLOR.g, 0.01), 0.7);
			light += view.rgb * night * view.a * vec3(1.0, 0.78, 0.52) * 0.7;
		}
		light += behind;
		// Panes are never quite flat, and no two stand exactly alike.
		vec2 sheet = floor(UV / vec2(1.4, 1.65));
		n = normalize(plain + t * (hash(sheet) - 0.5) * 0.014 + b * (hash(sheet + 31.0) - 0.5) * 0.014 + (t * (noise(UV * 0.8) - 0.5) + b * (noise(UV * 0.7 + 40.0) - 0.5)) * 0.006);
		colour = vec3(0.012);
		rough = 0.04;
	} else if ((windows == 1 || windows == 2) && UV.y > 0.0 && upright && known) {
		float style = fract(dot(tint, vec3(91.7, 57.3, 33.1))), second = fract(style * 7.0), third = fract(style * 31.0);
		vec2 cell = floor(UV / BAY), at = (UV / BAY - cell - vec2(0.5, 0.54)) * BAY;
		float number = hash(cell + floor(tint.rg * 400.0));
		vec2 half_size = vec2(mix(0.46, 0.80, style), mix(0.72, 0.95, second));
		float deep = 0.16, bar = 0.032;
		if (windows == 2) {
			half_size = style < 0.55 ? vec2(1.5, mix(0.72, 0.98, second)) : vec2(1.34, 1.50);
			deep = 0.07;
		}
		vec2 blur = max(width * 0.7, vec2(0.004));
		float gap = inside(at, half_size, blur);
		vec2 behind = at + into.xy / into.z * deep;
		float clear = inside(behind, half_size, blur);
		// The sun reaches the pane only where the wall in front does not stop it.
		vec3 sun = (VIEW_MATRIX * vec4(sunward, 0.0)).xyz;
		vec3 from = vec3(dot(sun, t), dot(sun, b), max(dot(sun, plain), 0.05));
		float sunny = mix(1.0, inside(behind + from.xy / from.z * deep, half_size, blur + 0.01), 0.75);
		vec2 lap = half_size - abs(behind);
		vec2 far = max(blur, vec2(0.0));
		float frame = 1.0 - inside(behind, half_size - 0.055, far);
		frame = max(frame, smoothstep(bar + far.x, bar - far.x, abs(windows == 2 ? abs(fract(behind.x / 1.4) - 0.5) * 1.4 - 0.7 : behind.x)));
		frame = max(frame, second < 0.6 ? smoothstep(bar + far.y, bar - far.y, abs(behind.y - half_size.y * 0.38)) : 0.0);
		vec3 paint = windows == 2 ? mix(vec3(0.05), vec3(0.32, 0.33, 0.33), step(0.5, third)) : third < 0.62 ? vec3(0.58, 0.56, 0.51) : third < 0.8 ? vec3(0.09, 0.045, 0.02) : vec3(0.10, 0.11, 0.11);
		// Surround, sill, and the rain that runs down from the ends of the sill.
		if (windows == 1) {
			float rim = inside(at, half_size + 0.13, blur) * (1.0 - gap) * step(second, 0.45);
			colour = mix(colour, mix(colour, vec3(0.42, 0.39, 0.33), 0.55), rim);
			vec2 ledge = at + vec2(0.0, half_size.y + 0.045);
			float sill = inside(ledge, vec2(half_size.x + 0.07, 0.045), blur);
			float shade = inside(ledge + vec2(0.0, 0.10), vec2(half_size.x + 0.07, 0.07), blur + 0.02) * (1.0 - sill);
			float runs = smoothstep(0.16, 0.0, abs(abs(at.x) - half_size.x)) * smoothstep(-half_size.y - 1.1, -half_size.y - 0.05, at.y) * step(at.y, -half_size.y) * texture(weather, vec2(spot.x, -spot.y) / 2.5).r;
			colour = mix(colour, bare * 1.12 + 0.03, sill * 0.8) * (1.0 - 0.45 * shade) * (1.0 - 0.55 * runs);
		}
		vec4 cloth = curtain(behind / half_size * 0.5 + 0.5, number, blur.x / half_size.x);
		vec4 view = room(vec2(behind.x + BAY.x * 0.5, behind.y + BAY.y * 0.54) + cell * BAY, into, BAY, 11.0 + floor(tint.b * 300.0));
		view.rgb = mix(view.rgb, vec3(0.025), smoothstep(0.1, 0.6, max(blur.x, blur.y)));
		vec3 body = vec3(0.012);
		if (windows == 2) {  // dyed glass colours what is seen through it, and glows a little in the sun itself
			vec3 dye = tint / max(max(tint.r, max(tint.g, tint.b)), 0.02);
			view.rgb *= dye;
			cloth.rgb *= dye;
			body += tint * 0.25;
		}
		float shows = gap * clear * (1.0 - frame);
		cloth.a *= shows;
		float side = behind.y > half_size.y ? 0.34 : behind.y < -half_size.y ? 1.05 : 0.62;
		vec3 reveal = bare * side;
		vec3 glassy = mix(body, cloth.rgb * 0.55, cloth.a);
		colour = mix(colour, mix(reveal, mix(glassy, paint, frame) * sunny, clear), gap);
		light += (view.rgb * let_in * (1.0 - cloth.a) + (mix(view.rgb * 1.3, cloth.rgb * 0.16, cloth.a) + 0.01) * night * view.a * vec3(1.0, 0.70, 0.40)) * shows;
		pane = shows;
		rough = mix(rough, 0.05, pane);
		vec3 wavy = plain + t * (hash(cell + 3.0) - 0.5) * 0.02 + b * (hash(cell + 9.0) - 0.5) * 0.02;
		n = normalize(mix(n, wavy, gap));
	} else if (windows == 3 && known) {
		// Aluminium windows: a frame with sashes that slide past each other, most with a row of fixed lights above them, some with another below.
		// The numbers on the corners count cells, the screen tells how large they really are. Every forty rows stand for another way to divide them, from the 160th on with green glass, from the 320th on with lamps that burn by day, see _sashes() in kit.py.
		vec2 real = clamp(vec2(length(px * uy.y - py * ux.y), length(py * ux.x - px * uy.x)) / abs(turn), vec2(0.1), vec2(4.0));
		vec2 size = BAY * real, cell = floor(UV / BAY), at = (fract(UV / BAY) - 0.5) * size, half_size = size * 0.5, pixel = max(width * real, vec2(0.001));
		float warm = step(320.0, cell.y);  // a restaurant: bright behind every pane, and nothing before it
		vec3 dye = cell.y >= 160.0 && warm < 0.5 ? vec3(0.40, 0.82, 0.76) : vec3(1.0);
		float style = mod(floor(cell.y / 40.0), 4.0), number = hash(cell + floor(tint.rg * 400.0)), second = fract(number * 7.13), third = fract(number * 31.7);
		float shown = max(warm, step(2.6, size.y));  // glass from floor to ceiling is a front one looks into: no screen, no curtain
		float over = style == 2.0 || size.y < 1.5 ? 9.0 : half_size.y - clamp(0.28 * size.y, 0.40, 0.75), under = style == 1.0 && size.y > 1.7 ? 0.24 * size.y - half_size.y : -9.0;
		float count = clamp(floor(size.x / (style == 1.0 || style == 3.0 ? 0.68 : 1.05) + 0.5), 1.0, 5.0), wide = size.x / count;
		float which = clamp(floor((at.x + half_size.x) / wide), 0.0, count - 1.0), beside = wide * 0.5 - abs(at.x + half_size.x - (which + 0.5) * wide);
		float upper = step(over, at.y), still = max(upper, step(at.y, under)), right = mod(which, 2.0);
		float low = max(under, -half_size.y), high = min(over, half_size.y);
		vec2 leaf = vec2(cell.x * 6.0 + which, cell.y * 3.0 + upper + still);
		// One sash in some windows is pushed back, some panes are pasted over, and here and there a board holds an air conditioner.
		float away = step(hash(cell + 21.0), 0.17) * step(1.5, count) * (1.0 - still) * step(abs(which - floor(third * count)), 0.1) * (1.0 - shown);
		float paper = step(hash(leaf + 5.0), 0.05) * (1.0 - away) * (1.0 - shown);
		float board = step(hash(cell + 33.0), 0.07) * step(1.5, count) * step(abs(which - (count - 1.0) * step(0.5, third)), 0.1) * step(min(over, half_size.y - 0.48), at.y) * (1.0 - shown);
		float edge = max(strip(half_size.x - abs(at.x), 0.045, pixel.x), strip(half_size.y - abs(at.y), 0.045, pixel.y));
		float bars = max(strip(at.y - over, 0.028, pixel.y), strip(at.y - under, 0.028, pixel.y));
		float stile = count > 1.5 ? strip(beside, 0.026, pixel.x) : 0.0;
		// Rails and stiles of the sashes stand behind the frame, one sash behind the other.
		float inner = max(strip(beside - 0.045, 0.022, pixel.x), max(strip(at.y - low - 0.075, 0.035, pixel.y), strip(high - 0.045 - at.y, 0.03, pixel.y))) * (1.0 - still) * (1.0 - away);
		float frame = max(max(edge, stile), max(bars, inner));
		// The seal, and the shade of the frame on the glass beside it.
		float seal = max(strip(beside, 0.085, pixel.x), max(strip(high - at.y, 0.10, pixel.y), strip(half_size.y - at.y, 0.09, pixel.y))) * (1.0 - frame);
		float lower = mix(1.0, 0.72, max(inner * (1.0 - max(edge, stile)), 0.0)) * mix(1.0, 0.86, right * stile);
		vec2 behind = at + into.xy / into.z * 0.10;
		vec4 cloth = curtain(behind / size + 0.5, number, pixel.x / half_size.x);
		vec2 chamber = vec2(size.x + 0.5, 3.3);
		vec4 view = room(vec2(at.x + chamber.x * 0.5, clamp(at.y + half_size.y + max(2.9 - size.y, 0.0) * 0.75, 0.0, 3.29)) + cell * chamber, into, chamber, 11.0 + floor(tint.b * 300.0));
		view.rgb = mix(view.rgb, vec3(0.03), smoothstep(0.1, 0.6, max(pixel.x, pixel.y))) * dye;
		if (warm > 0.5) {  // tubes in rows below the ceiling, and what they light
			vec2 slope = into.xy / max(into.z, 0.06);
			float deep = max(half_size.y + 0.25 - at.y, 0.0) / max(slope.y, 0.001), blur = 0.05 + pixel.y * 2.0 / max(slope.y, 0.05);
			float tube = strip(fract(deep / 2.6) * 2.6 - 1.3, 0.07, min(blur, 0.5)) * step(0.3, fract((at.x + slope.x * deep) / 1.9 + cell.x * 0.37)) * step(deep, 8.0);
			view = vec4(view.rgb * vec3(2.7, 1.75, 0.95) + vec3(0.95, 0.62, 0.30) * tube, 1.0);
		}
		cloth.rgb *= dye;
		float seen = (1.0 - frame) * (1.0 - paper) * (1.0 - board);
		pane = seen * (1.0 - away);
		// Half of many windows has a fly screen before the glass.
		float net = step(second, 0.45) * abs(right - step(0.22, second)) * (1.0 - still) * pane * (1.0 - shown);
		cloth.a *= seen * (1.0 - shown);
		// Dust and dried rain on the outside, thicker towards the lower edge.
		vec3 dusty = vec3(0.012) + 0.05 * (dye - dye.r) + vec3(0.040, 0.039, 0.036) * texture(weather, vec2(spot.x * 0.8, -spot.y * 0.25)).r * mix(1.3, 0.6, at.y / size.y + 0.5);
		vec3 filled = mix(mix(dusty, cloth.rgb * 0.68, cloth.a), vec3(0.05), net * 0.55);
		filled = mix(filled, vec3(0.34, 0.35, 0.33) * (0.85 + 0.3 * third), paper);
		filled = mix(filled, vec3(0.40, 0.40, 0.38) * (0.70 + 0.30 * step(0.4, fract(at.y * 15.0))), board);
		colour = mix(filled, colour * lower, frame) * (1.0 - 0.45 * seal);
		float working = 1.0 + 1.6 * step(0.70, fract(number * 17.3)) * (1.0 - warm);  // lamps that burn by day
		light += (view.rgb * vec3(0.90, 1.0, 0.95) * let_in * working * (1.0 - cloth.a) + (mix(view.rgb * 1.3, cloth.rgb * 0.16, cloth.a) + 0.01) * night * view.a * vec3(1.0, 0.70, 0.40)) * seen * (1.0 - 0.45 * net);
		rough = mix(rough, 0.05, pane);
		n = normalize(plain + (t * (hash(leaf + 3.0) - 0.5) + b * (hash(leaf + 9.0) - 0.5)) * 0.034 * pane + (t * (noise(UV * 0.9) - 0.5) + b * (noise(UV * 0.8 + 40.0) - 0.5)) * 0.004 * pane);
		pane *= 1.0 - 0.6 * net;
	} else if (windows == 4 && known) {
		// Glass doors, every cell a leaf, counted from the middle of the door. Behind them lies a hall that is never dark.
		vec2 real = clamp(vec2(length(px * uy.y - py * ux.y), length(py * ux.x - px * uy.x)) / abs(turn), vec2(0.1), vec2(4.0));
		vec2 size = BAY * real, pixel = max(width * real, vec2(0.001));
		float cell = floor(UV.x / BAY.x), number = hash(vec2(cell, floor(ground * 7.0) + 3.0));
		vec2 at = vec2(fract(UV.x / BAY.x) - 0.5, UV.y / BAY.y) * size;
		Leaf leaf = glass_leaf(at, size, pixel, number, cell == -1.0 ? 1.0 : cell == 0.0 ? -1.0 : 0.0);
		float solid = max(leaf.frame, leaf.steel);
		vec4 view = room(vec2(UV.x * real.x + 4.0, clamp(at.y, 0.0, size.y)), into, vec2(8.0, size.y + 0.4), 3.0);
		pane = (1.0 - solid) * (1.0 - leaf.stuck.a);
		colour = mix(mix(vec3(0.012), leaf.stuck.rgb, leaf.stuck.a), colour, solid);
		light += view.rgb * (let_in * 1.4 + night * vec3(1.0, 0.86, 0.66)) * pane;
		rough = mix(0.4, 0.05, pane);
		n = normalize(plain + (t * (hash(vec2(cell, 3.0)) - 0.5) + b * (hash(vec2(cell, 9.0)) - 0.5)) * 0.022 * pane);
	}
	if (pane > 0.0 || metal > 0.5) {
		vec3 way = (INV_VIEW_MATRIX * vec4(reflect(eye, n), 0.0)).xyz;
		mirror = stands_before(across(world, way, ground, rough), world, out_there, way);
		mirror.a *= max(pane, step(0.5, metal));
	}
	// Two panes of glass mirror twice as much as one surface of water.
	specular = mix(specular, windows == 3 ? 0.84 : glass || windows == 1 || windows == 4 ? 0.72 : 1.0, pane);
	RADIANCE = mirror;
	light += bare * lit * night * vec3(1.0, 0.80, 0.55) * (0.04 + beamed * cones(UV.x, max(ground, 0.0))) * open * (1.0 - pane);
	ALBEDO = clamp(colour, 0.0, 0.95);
	ROUGHNESS = rough;
	METALLIC = metal * (1.0 - pane);
	SPECULAR = specular;
	NORMAL = n;
	AO = mix(open, 1.0, pane * 0.5) * mix(0.55, 1.0, hollow);
	EMISSION = light;
	float sky_seen = sky_share((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, mat3(INV_VIEW_MATRIX) * NORMAL);
	AO *= sky_seen;
	SPECULAR *= mix(sky_seen, 1.0, pane);  // what stands around is in the mirror already
	polish = SPECULAR;
}
