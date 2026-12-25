shader_type spatial;
render_mode cull_disabled;
// Asphalt with lane markings, and railway tracks. UV: metres across from the middle, metres along.
// CUSTOM0: width, metres to the next junction, style (see roads.py), and a number: 1 where pedestrians cross, 2 where a yellow grid keeps a mouth free too, 4 and 8 more where cars stand at the left and right edge. On a median 1 where plants grow.

#include "shade.gdshaderinc"
#include "sunlight.gdshaderinc"

uniform sampler2D albedo_height : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_rough : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D stones : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D slabs : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D slabs_bump : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D wear : filter_linear_mipmap_anisotropic, repeat_enable;  // see markings.py: cracks, stains, grit, tarred joints
uniform sampler2D symbols : filter_linear_mipmap_anisotropic, repeat_disable;
const int AHEAD = 0, LEFT = 1, AHEAD_LEFT = 3, AHEAD_RIGHT = 4, SLOW = 5, SCOOTER = 7, FIFTY = 8;

varying flat float width;
varying float junction;
varying flat int style;
varying flat float crossed;
varying flat vec2 stand;  // whether cars stand at the left and at the right edge
varying vec3 world;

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

void vertex() {
	width = CUSTOM0.x;
	junction = CUSTOM0.y;
	style = int(CUSTOM0.z + 0.5);
	int code = int(CUSTOM0.w + 0.5);
	crossed = float(code & 3);
	stand = vec2(float((code >> 2) & 1), float((code >> 3) & 1));
	vec4 at = MODEL_MATRIX * vec4(VERTEX, 1.0);
	world = at.xyz;
	vec3 seen = (VIEW_MATRIX * at).xyz;
	// Closer to the eye on the same line of sight: the ground below is coarser from far away and must not cover the road.
	float away = length(seen);
	seen *= 1.0 - clamp(away * 0.004, 0.02, 1.6) / max(away, 2.0);
	VERTEX = seen;
	NORMAL = mat3(VIEW_MATRIX) * vec3(0.0, 1.0, 0.0);
	MODELVIEW_MATRIX = mat4(1.0);
	MODELVIEW_NORMAL_MATRIX = mat3(1.0);
}

float band(float x, float centre_line, float half_width, float blur) {
	return smoothstep(half_width + blur, half_width - blur, abs(x - centre_line)) * min(1.0, half_width / max(blur, 0.001));
}

// One picture from the sheet of what is painted on roads. at: metres from its middle to the right and ahead, as the driver sees it.
float symbol(int which, vec2 at, vec2 size) {
	vec2 spot = vec2(at.x, -at.y) / size + 0.5;
	if (spot.x < 0.0 || spot.y < 0.0 || spot.x > 1.0 || spot.y > 1.0) {
		return 0.0;
	}
	vec2 place = (vec2(float(which % 8), float(which / 8)) + clamp(spot, 0.01, 0.99)) / vec2(8.0, 2.0);
	return textureGrad(symbols, place, dFdx(at) * vec2(1.0, -1.0) / size / vec2(8.0, 2.0), dFdy(at) * vec2(1.0, -1.0) / size / vec2(8.0, 2.0)).r;
}

void fragment() {
	float x = UV.x, y = UV.y, side = width * 0.5;
	if (style == 0 && abs(x) > side - 0.02 - 0.05 * noise(world.xz / 0.35) - 0.03 * noise(world.xz / 0.09)) {
		discard;  // lanes without a kerb fray by a few centimetres
	}
	vec2 grain = vec2(fwidth(x), fwidth(y)) * 0.7 + 0.004;
	vec4 bump = texture(normal_rough, world.xz / 2.6);
	vec3 colour = texture(albedo_height, world.xz / 2.6).rgb / 0.30;
	float rough = bump.a;
	vec3 tilt = vec3(bump.r * 2.0 - 1.0, bump.b * 2.0 - 1.0, bump.g * 2.0 - 1.0);
	if (style == 4) {
		// Ballast, sleepers and two rails of the 1067 mm gauge.
		vec3 bed = texture(stones, world.xz / 1.7).rgb / 0.30 * vec3(0.17, 0.155, 0.14);
		float sleeper = band(fract(y / 0.6) - 0.5, 0.0, 0.2, grain.y / 0.6) * step(abs(x), 1.05);
		bed = mix(bed, vec3(0.26, 0.25, 0.235) * (0.8 + 0.4 * noise(world.xz * 4.0)), sleeper);
		float rail = band(abs(x), 0.567, 0.04, grain.x);
		ALBEDO = mix(bed, vec3(0.32, 0.31, 0.30), rail);
		METALLIC = rail * 0.8;
		ROUGHNESS = mix(0.95, 0.3, rail);
		SPECULAR = 0.3;
	} else if (style == 5) {
		// A pavement for walkers: a kerb, then slabs of grey with bands of brick red.
		bump = texture(slabs_bump, vec2(x, y) / 1.8);
		tilt = vec3(bump.r * 2.0 - 1.0, 1.0, bump.b * 2.0 - 1.0) * 0.5;
		vec3 slab = texture(slabs, vec2(x, y) / 1.8).rgb / 0.30;
		float quarter = hash(floor(world.xz / 260.0));
		vec3 paint = quarter < 0.4 ? vec3(0.21, 0.195, 0.18) : quarter < 0.75 ? vec3(0.23, 0.13, 0.10) : vec3(0.19, 0.175, 0.15);
		colour = slab * paint * (0.85 + 0.3 * noise(world.xz / 3.0));
		float guide = band(x, 1.35, 0.15, grain.x);  // the yellow line of studs for the blind
		colour = mix(colour, vec3(0.42, 0.29, 0.05) * (0.8 + 0.3 * step(0.5, fract(y / 0.075)) * smoothstep(0.05, 0.01, grain.y)), guide * step(0.55, quarter));
		float kerb = smoothstep(0.2 + grain.x, 0.2 - grain.x, x);
		colour = mix(colour, vec3(0.30, 0.295, 0.28) * (0.85 + 0.3 * noise(world.xz * 1.7)) * (0.75 + 0.25 * step(0.02, abs(fract(y) - 0.5) * 2.0)), kerb);
		ALBEDO = colour;
		ROUGHNESS = bump.a;
		SPECULAR = 0.3;
	} else if (style == 7) {
		// Between two carriageways: kerb stones around a bed of low plants, or a wall of concrete where cars are fast.
		float stone = crossed > 0.5 ? smoothstep(side - 0.16 - grain.x, side - 0.16 + grain.x, abs(x)) : 1.0;
		vec3 concrete = vec3(0.27, 0.265, 0.25) * (0.75 + 0.35 * noise(world.xz * 1.7)) * (0.7 + 0.3 * step(0.012, abs(fract(y) - 0.5)));
		concrete *= 0.75 + 0.25 * smoothstep(0.0, 0.5, noise(vec2(y * 2.0, world.y * 0.6)));  // rain leaves dark runs
		vec4 leaf = texture(stones, world.xz / 0.55 + 0.3 * noise(world.xz * 3.0));
		float clump = noise(world.xz * 2.3) * 0.6 + noise(world.xz * 7.0) * 0.4;
		vec3 plants = mix(vec3(0.030, 0.045, 0.014), vec3(0.095, 0.130, 0.040), clump) * leaf.rgb / 0.30;
		plants = mix(plants, vec3(0.10, 0.075, 0.050) * leaf.rgb / 0.30, smoothstep(0.62, 0.75, noise(world.xz / 1.9 + 4.0)));
		ALBEDO = mix(plants, concrete, stone);
		ROUGHNESS = 0.9;
		SPECULAR = 0.3;
	} else {
		vec4 close = texture(wear, world.xz / 5.3), middle = texture(wear, world.zx / 17.0), wide = texture(wear, world.xz / 61.0);
		float near = smoothstep(0.03, 0.008, grain.x);
		float block = hash(floor(vec2(y / 130.0, width * 7.0)) + 5.0);  // the city renews one stretch after the other
		float old = clamp(0.35 + 0.8 * block + 0.5 * (wide.g - 0.5), 0.1, 1.0);
		colour *= mix(vec3(0.050, 0.051, 0.054), vec3(0.084, 0.082, 0.079), old) * (0.86 + 0.28 * mix(middle.g, close.g, 0.35));
		rough = mix(rough, 0.95, old * 0.5);
		// Tyres polish two tracks per lane, oil drips between them.
		float lanes = style == 2 ? max(1.0, round((side - 0.6) / 3.2)) : style == 3 ? max(1.0, round((width - 0.9) / 3.3)) : 1.0;
		float each = style == 3 ? (width - 0.9) / lanes : style == 0 ? width : (side - 0.6) / lanes;
		float at_lane = style == 3 ? (x + side - 0.45) / each : style == 0 ? x / each + 0.5 : abs(x) / each;
		float off = (fract(at_lane) - 0.5) * each;
		float tracks = smoothstep(0.42, 0.12, abs(abs(off) - 0.78)), drip = smoothstep(0.55, 0.1, abs(off));
		colour *= 1.0 + (0.13 * tracks - 0.20 * drip * smoothstep(0.3, 0.8, middle.g)) * step(3.0, width);
		// Trenches for pipes and holes were filled with newer asphalt, sealed with tar around the edge.
		vec2 field = vec2((x + side) / 2.9, y / 11.0), plot = floor(field);
		float luck = hash(plot + floor(width * 31.0));
		vec2 half_size = vec2(0.45 + 0.9 * fract(luck * 71.0), 0.7 + 4.2 * fract(luck * 13.0) * fract(luck * 13.0));
		vec2 from_middle = abs((field - plot - 0.5) * vec2(2.9, 11.0)) - half_size + (close.b - 0.5) * 0.03;
		float beyond = max(from_middle.x, from_middle.y);
		float filled = smoothstep(grain.y, -grain.y, beyond) * step(luck, 0.09);
		colour *= mix(1.0, mix(0.68, 1.10, step(0.6, fract(luck * 29.0))) * mix(1.0, 0.85 + 0.3 * close.b, near), filled);
		float seal = band(beyond, 0.0, 0.035, grain.y) * step(luck, 0.09) * 0.75;
		// The base has given way in a few places only, there the surface is crazed. Elsewhere a long crack comes every forty metres or so.
		float weak = smoothstep(0.80, 0.90, noise(world.xz / 38.0 + 7.0)) * smoothstep(0.25, 0.5, old);
		float crack = texture(wear, world.xz / 9.7).r * weak * (1.0 - filled);
		float part = floor(y / 40.0), fate = hash(vec2(part, floor(width * 23.0) + 11.0)), in_part = fract(y / 40.0) * 40.0;
		float bend = 0.7 * noise(world.xz / 2.3) + 0.16 * noise(world.xz / 0.4) + 0.04 * noise(world.xz / 0.07), thin = 0.004 + 0.006 * noise(world.xz / 1.1);
		float lengthwise = band(x, (fract(fate * 7.0) - 0.5) * width * 0.7 + bend - 0.45, thin, grain.x) * smoothstep(0.0, 1.0, in_part - 30.0 * fract(fate * 13.0)) * smoothstep(0.0, 2.0, 30.0 * fract(fate * 13.0) + 4.0 + 12.0 * fate - in_part);
		float across = band(in_part, 4.0 + 32.0 * fract(fate * 5.0) + bend, thin, grain.y);
		crack = max(crack, 0.85 * max(lengthwise * step(fate, 0.55), across * step(0.35, fate)) * (1.0 - filled));
		float tar = max(seal, texture(wear, world.zx / 26.0).a * step(0.75, fract(block * 17.0)) * smoothstep(0.45, 0.6, wide.b));
		colour *= 1.0 - 0.62 * clamp(crack, 0.0, 1.0);
		colour = mix(colour, vec3(0.022, 0.022, 0.024), tar * 0.85);
		rough = mix(rough, 0.45, tar);
		if (style == 0) {  // earth and dry leaves gather where no wheel rolls
			float dust = smoothstep(0.55, 0.0, side - abs(x)) * smoothstep(0.30, 0.75, 0.6 * close.b + 0.4 * noise(world.xz / 1.6));
			colour = mix(colour, vec3(0.105, 0.082, 0.056), 0.65 * dust);
		}

		// ---- paint
		float white = 0.0, yellow = 0.0, red = 0.0;
		float dash = smoothstep(0.02, 0.0, abs(fract(y / 10.0) - 0.2) - 0.2);
		float open_road = smoothstep(4.9, 5.1, junction);
		// Where the next junction lies ahead of a driver on the right half, this is how far he is to the right.
		float way = sign(dFdx(junction) * dFdx(y) + dFdy(junction) * dFdy(y));
		float right = -x * way, ahead = -junction;
		bool comes = style == 3 ? way < 0.0 : right > 0.0;
		float along = floor(y / 64.0), rule = hash(vec2(along, floor(width * 13.0) + step(0.0, x) * 9.0));
		bool campus = style == 6, ditched = crossed > 0.5 && width >= 5.5 && block < (campus ? 0.5 : 0.8);
		if (style != 0 || width > 5.0) {
			// No stopping (red), or only for a moment (yellow), or a plain edge.
			bool stop = junction < 14.0 || rule < 0.38;
			float edge = band(abs(x), side - (campus && !ditched ? 0.16 : 0.52), 0.055, grain.x) * smoothstep(0.4, 0.6, junction);
			red = stop ? edge : 0.0;
			yellow = !stop && (campus || rule < 0.52) ? edge : 0.0;
			float bays = x < 0.0 ? stand.x : stand.y;
			red *= 1.0 - bays;
			yellow *= 1.0 - bays;
			white = bays * step(abs(x), side - 0.2) * max(band(abs(x), side - 2.2, 0.05, grain.x), step(side - 2.2, abs(x)) * band(fract((y - 0.9) / 6.2 + 0.5) - 0.5, 0.0, 0.05 / 6.2, grain.y / 6.2));
			white += !stop && !campus && rule >= 0.52 && style != 0 ? band(abs(x), side - 0.52, 0.075, grain.x) * open_road : 0.0;
		}
		if (style == 1) {
			yellow = max(yellow, mix(band(x, 0.0, 0.06, grain.x) * dash, band(abs(x), 0.11, 0.05, grain.x), smoothstep(26.0, 24.0, junction)) * open_road);
		} else if (style == 2 || campus && width > 6.4 && stand.x + stand.y < 0.5) {
			yellow = max(yellow, band(abs(x), 0.11, 0.05, grain.x) * open_road);
		}
		if (style == 2 || style == 3) {
			float line = band(fract(at_lane + 0.5) - 0.5, 0.0, 0.05 / each * 1.2, grain.x / each) * step(0.5, at_lane) * step(at_lane, lanes - 0.5);
			white = max(white, line * (style == 2 ? mix(dash, 1.0, smoothstep(26.0, 24.0, junction)) : dash) * open_road);
		}
		if (crossed > 0.5 && width >= 5.5) {
			float zebra = step(0.6, junction) * step(junction, 3.6);
			zebra *= step(0.35, rule) + (campus ? 0.0 : 1.0);
			zebra = min(zebra, 1.0) * step(abs(x), side - 0.6);
			if (campus && fract(block * 29.0) < 0.45) {  // broad slanting bars of yellow
				yellow = max(yellow, zebra * band(fract((x + junction) / 1.15) - 0.5, 0.0, 0.25, grain.x / 1.15));
			} else {
				white = max(white, zebra * band(fract(x / 0.8) - 0.5, 0.0, 0.2, grain.x / 0.8));
			}
			bool boxed = width >= 9.0;  // scooters wait in a box of their own in front of the cars
			float stop_at = boxed ? 8.4 : 5.0;
			float lane_part = step(abs(x), side - 0.6) * (comes ? 1.0 : 0.0) * (style == 3 ? 1.0 : step(0.2, right));
			white = max(white, band(junction, stop_at, 0.15, grain.y) * lane_part);
			if (boxed && comes) {
				white = max(white, band(junction, 4.7, 0.10, grain.y) * lane_part);
				float inner = style == 3 ? off : right - side * 0.5;
				white = max(white, symbol(SCOOTER, vec2(inner, ahead + 6.5), vec2(1.3, 2.7)));
			}
			if (comes && style >= 1 && width >= 7.0 && !campus) {
				float number = floor(at_lane);
				int arrow = lanes < 1.5 ? AHEAD : number < 0.5 ? (style == 3 ? AHEAD_LEFT : LEFT) : number > lanes - 1.5 ? AHEAD_RIGHT : AHEAD;
				float across = style == 3 ? off * -way : off;
				white = max(white, symbol(arrow, vec2(across, ahead + stop_at + 6.5), vec2(1.1, 4.6)));
				white = max(white, symbol(SLOW, vec2(across, ahead + 39.0), vec2(1.7, 4.2)) * step(0.55, rule));
			}
		}
		if (crossed > 1.5) {  // a yellow grid before the mouth of a side road: nobody may stop on it
			float within = min(-junction, side - 0.45 - abs(x));
			vec2 slant = abs(fract(vec2(x + y, x - y) / 2.6) - 0.5);
			float net = max(smoothstep(0.035 + grain.x / 2.6, 0.035 - grain.x / 2.6, 0.5 - slant.x), smoothstep(0.035 + grain.x / 2.6, 0.035 - grain.x / 2.6, 0.5 - slant.y));
			yellow = max(yellow, step(0.0, within) * max(net, band(within, 0.09, 0.09, grain.x)));
		}
		if (campus && junction > 14.0 && fract(rule * 37.0) < 0.6) {
			white = max(white, symbol(SLOW, vec2(-off, -sign(x) * (fract(y / 64.0) - 0.5) * 64.0), vec2(1.5, 2.4)));
		} else if (style >= 1 && junction > 45.0 && fract(rule * 37.0) < 0.35) {
			float heading = style == 3 ? 1.0 : sign(x);
			white = max(white, symbol(FIFTY + (width < 8.0 ? 2 : width < 14.0 ? 1 : 0), vec2(style == 3 ? off : off, heading * (fract(y / 64.0) - 0.5) * 64.0), vec2(1.5, 3.8)));
		}
		// Paint rubs off where wheels roll, breaks along cracks and gets grey.
		float used = 0.25 + 0.75 * fract(block * 53.0);
		float left_over = smoothstep(used * 0.62 - 0.10, used * 0.62 + 0.10, 0.62 * close.b + 0.38 * middle.g + 0.10 - 0.16 * tracks - 0.5 * crack);
		left_over = mix(1.0 - 0.45 * used, left_over, near);
		// Nobody drives on the lines at the edge, but dirt and leaves lie on them.
		left_over *= 1.0 - max(red, yellow) * smoothstep(1.2, 0.4, side - abs(x)) * (0.25 + 0.55 * smoothstep(0.35, 0.75, noise(world.xz / 1.9)));
		vec3 dull = vec3(0.92, 0.90, 0.85) * (0.82 + 0.25 * close.g);
		colour = mix(colour, vec3(0.56) * dull, white * left_over);
		colour = mix(colour, vec3(0.50, 0.29, 0.035) * dull, yellow * left_over);
		colour = mix(colour, vec3(0.27, 0.050, 0.037) * dull, red * left_over);
		float painted = max(max(white, yellow), red) * left_over;
		rough = mix(rough, 0.55, painted);

		// ---- iron and concrete in the road
		float iron = 0.0;
		vec2 shaft = vec2(x, y / 21.0), cell = vec2(0.0, floor(shaft.y));
		float chance = hash(cell + floor(width * 17.0) + 3.0);
		vec2 lid = vec2(x - (fract(chance * 47.0) - 0.5) * (width - 1.6), (fract(shaft.y) - 0.2 - 0.6 * fract(chance * 19.0)) * 21.0);
		if (chance < 0.55 && width > 4.0) {
			bool round_lid = chance < 0.36;
			float reach = round_lid ? length(lid) : max(abs(lid.x) * 0.62, abs(lid.y));
			colour = mix(colour, colour * 0.6, smoothstep(0.58 + grain.y, 0.58 - grain.y, reach) * 0.7);
			colour = mix(colour, vec3(0.16, 0.155, 0.14) * (0.7 + 0.6 * close.b), smoothstep(0.42 + grain.y, 0.42 - grain.y, reach));
			iron = smoothstep(0.33 + grain.y, 0.33 - grain.y, reach);
			vec2 studs = abs(fract(lid / 0.06) - 0.5);
			float pattern = smoothstep(0.18, 0.28, max(studs.x, studs.y)) * smoothstep(0.03, 0.01, grain.y);
			colour = mix(colour, vec3(0.105, 0.085, 0.070) * (0.6 + 0.5 * close.b) * (1.0 - 0.45 * pattern), iron);
			colour *= 1.0 - 0.7 * band(reach, 0.335, 0.012, grain.y);
			rough = mix(rough, 0.45, iron);
		}
		if (ditched) {
			// The ditch beside the road lies under slabs of concrete with slots for the water.
			float ditch = smoothstep(side - 0.42 - grain.x, side - 0.42 + grain.x, abs(x));
			vec2 slab = vec2(abs(x) - side + 0.21, fract(y / 0.9) - 0.5);
			vec3 stone = vec3(0.235, 0.225, 0.20) * (0.55 + 0.55 * close.g + 0.25 * close.b) * (0.85 + 0.3 * hash(vec2(floor(y / 0.9), 3.0)));
			stone *= 1.0 - 0.75 * smoothstep(0.485 - grain.y, 0.495, abs(slab.y)) * smoothstep(0.08, 0.02, grain.y);
			float grate = step(0.92, hash(vec2(floor(y / 0.9), 8.0)));
			stone = mix(stone, vec3(0.05, 0.045, 0.04) * (0.4 + step(0.5, fract(slab.y * 0.9 / 0.045))), grate * step(abs(slab.x), 0.17) * step(abs(slab.y), 0.40));
			stone *= 1.0 - 0.6 * smoothstep(0.03, 0.0, abs(abs(x) - side + 0.42));
			colour = mix(colour, stone, ditch);
			rough = mix(rough, 0.85, ditch);
		}
		ALBEDO = colour;
		ROUGHNESS = rough;
		METALLIC = iron * 0.5;
		SPECULAR = 0.4;
	}
	vec3 up = normalize(vec3(tilt.x * 0.5, 1.0, tilt.z * 0.5));
	NORMAL = normalize((VIEW_MATRIX * vec4(up, 0.0)).xyz);
	if (style == 7) {  // the only thing in the road with walls
		vec3 face = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
		NORMAL = normalize(face * -sign(dot(face, VERTEX)) + NORMAL * 0.3);
	}
	float sky_seen = sky_share((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, vec3(0.0));
	AO = sky_seen;
	SPECULAR *= sky_seen;
	polish = SPECULAR;
}
