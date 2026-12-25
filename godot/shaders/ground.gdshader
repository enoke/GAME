shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx, skip_vertex_transform;
// The ground of Terrain3D. vertex() and the uniforms that begin with _ are those of the plugin, which fills them in.
// fragment() finds the two strongest materials of a place and lets them meet by height: stones stick out of the soil, soil fills the gaps.

#include "ground_look.gdshaderinc"
#include "shade.gdshaderinc"
#include "fallen.gdshaderinc"
#include "sunlight.gdshaderinc"

global uniform vec3 sunward;
uniform vec3 _target_pos = vec3(0.0);
uniform float _mesh_size = 48.0;
uniform float _subdiv = 1.0;
uniform uint _background_mode = 0u;
uniform uint _mouse_layer = 0x80000000u;
uniform float _vertex_spacing = 1.0;
uniform float _vertex_density = 1.0;
uniform float _region_size = 1024.0;
uniform float _region_texel_size = 0.0009765625;
uniform int _region_map_size = 32;
uniform int _region_map[1024];
uniform vec2 _region_locations[1024];
uniform highp sampler2DArray _height_maps : repeat_disable;
uniform highp sampler2DArray _control_maps : repeat_disable;
uniform highp sampler2DArray _color_maps : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform highp sampler2DArray _texture_array_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform highp sampler2DArray _texture_array_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;

// Per material, filled in by world.gd. The picture between the materials (its mate) has an entry of its own after them.
uniform vec4 paint[32];  // colour, how much of it is plants
uniform vec4 skin[32];  // number of the picture, repeats per metre, metres between gaps and tops, how dark the gaps are
uniform vec4 habit[32];  // entry of the mate, share of its patches, share of damp places, 1 for slabs and 2 for poured concrete
uniform int aerial[3];  // pictures from the air: slope, meadow, cliff
const float AIR_SIZE[3] = {1.0 / 80.0, 1.0 / 90.0, 1.0 / 50.0};
uniform int rock = 0;
uniform int moss = 2;
uniform int soil = 7;
uniform int litter = 9;
uniform int lawn = 13;
uniform float bamboo_from = 1e9;  // metres above the sea, see ground_cover.gd
uniform float cushions = 0.0;  // how willingly plants grow on the ledges of rock
uniform int closely = 6;  // steps to find what hides behind the stones near the feet

varying vec3 v_vertex;
varying float v_vertex_xz_dist;

ivec3 get_index_coord(vec2 uv) {
	vec2 r_uv = round(uv);
	ivec2 pos = ivec2(floor(r_uv * _region_texel_size)) + (_region_map_size / 2);
	int bounds = int(uint(pos.x | pos.y) < uint(_region_map_size));
	int layer = bounds * _region_map[bounds * (pos.y * _region_map_size + pos.x)] - 1;
	return ivec3(ivec2(mod(r_uv, _region_size)), layer);
}

float interpolated_height(vec2 pos) {
	vec2 cell = floor(pos), f = pos - cell;
	float a = texelFetch(_height_maps, get_index_coord(cell), 0).r, b = texelFetch(_height_maps, get_index_coord(cell + vec2(1, 0)), 0).r;
	float c = texelFetch(_height_maps, get_index_coord(cell + vec2(0, 1)), 0).r, d = texelFetch(_height_maps, get_index_coord(cell + vec2(1, 1)), 0).r;
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

bool is_none_bg(vec2 uv) {
	return get_index_coord(uv - vec2(0.5, 0.0)).z < 0 || get_index_coord(uv - vec2(0.0, 0.5)).z < 0 || get_index_coord(uv + vec2(1.0, 0.0)).z < 0 || get_index_coord(uv + vec2(0.0, 1.0)).z < 0;
}

void vertex() {
	v_vertex = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_vertex_xz_dist = length(v_vertex.xz - _target_pos.xz);
	// Vertices glide into the coarser grid before the next ring begins.
	float scale = MODEL_MATRIX[0][0];
	float inv_scale = 1.0 / scale;
	float max_xz = max(abs(v_vertex.x - _target_pos.x), abs(v_vertex.z - _target_pos.z));
	float vertex_lerp = smoothstep(0.0, 1.0, (max_xz * inv_scale - _mesh_size - 4.0) / (_mesh_size - 4.0));
	vec2 vertex_fract = fract(VERTEX.xz * 0.5) * 2.0;
	vec2 shift = (scale < _vertex_spacing / _subdiv + 1e-6) ?
		mix(vertex_fract, vec2(vertex_fract.x, -vertex_fract.y), round(fract(round(mod(v_vertex.z * inv_scale, 4.0)) * round(mod(v_vertex.x * inv_scale, 4.0)) * 0.25))) :
		vertex_fract * round((fract(v_vertex.xz * 0.25 * inv_scale) - 0.5) * 4.0);
	vec2 start_pos = v_vertex.xz * _vertex_density;
	vec2 end_pos = (v_vertex.xz - shift * scale) * _vertex_density;
	v_vertex.xz -= shift * scale * vertex_lerp;
	UV = v_vertex.xz * _vertex_density;
	UV2 = (UV + 0.5) * _region_texel_size;
	if (CAMERA_VISIBLE_LAYERS != _mouse_layer && _background_mode == 0u && is_none_bg(UV)) {
		v_vertex.x = 0.0 / 0.0;
	} else if (scale < _vertex_spacing) {
		v_vertex.y = interpolated_height(UV);
	} else {
		v_vertex.y = mix(texelFetch(_height_maps, get_index_coord(start_pos), 0).r, texelFetch(_height_maps, get_index_coord(end_pos), 0).r, vertex_lerp);
	}
	VERTEX = (VIEW_MATRIX * vec4(v_vertex, 1.0)).xyz;
	NORMAL = mat3(VIEW_MATRIX) * vec3(0.0, 1.0, 0.0);
	TANGENT = mat3(VIEW_MATRIX) * vec3(1.0, 0.0, 0.0);
	BINORMAL = mat3(VIEW_MATRIX) * vec3(0.0, 0.0, -1.0);
}

struct Layer {
	vec4 colour;  // and height in alpha
	vec3 lean;  // which way the small faces look, as an offset of the normal in the world
	float open;  // 0 in a gap, 1 in the open
	float rough;
};

// One picture at one place. Two shifted copies share the ground in patches, so that no repeat shows. Where they meet, the higher parts win.
void copies(int number, vec2 uv, vec2 dx, vec2 dy, float field, out vec4 look, out vec4 bump) {
	float at = field * 9.0, first = floor(at), part = at - first;
	vec2 one = fract(vec2(0.754877, 0.569840) * first), two = fract(vec2(0.754877, 0.569840) * (first + 1.0));
	vec3 a = vec3(uv + one, float(number)), b = vec3(uv + two, float(number));
	if (part < 0.25 || part > 0.75) {
		vec3 c = part < 0.5 ? a : b;
		look = textureGrad(_texture_array_albedo, c, dx, dy);
		bump = textureGrad(_texture_array_normal, c, dx, dy);
		return;
	}
	vec4 look_a = textureGrad(_texture_array_albedo, a, dx, dy), look_b = textureGrad(_texture_array_albedo, b, dx, dy);
	float share = smoothstep(0.42, 0.58, part + (look_b.a - look_a.a) * 0.2);
	look = mix(look_a, look_b, share);
	bump = mix(textureGrad(_texture_array_normal, a, dx, dy), textureGrad(_texture_array_normal, b, dx, dy), share);
}

// One picture on a plane that leans against the slope. down: how far it goes down for one step, and out from the slope.
void lean_on(int number, float size, vec3 spot, vec3 grad_x, vec3 grad_y, vec3 face, vec2 down, float field, out vec4 look, out vec4 bump, out vec3 lean) {
	bool east = abs(face.x) > abs(face.z);
	float turned = (east ? face.x : face.z) < 0.0 ? -1.0 : 1.0;
	vec3 along = east ? vec3(0.0, 0.0, -turned) : vec3(turned, 0.0, 0.0), out_ = east ? vec3(turned, 0.0, 0.0) : vec3(0.0, 0.0, turned);
	vec3 way = out_ * down.y - vec3(0.0, down.x, 0.0);
	copies(number, vec2(dot(spot, along), dot(spot, way)) * size, vec2(dot(grad_x, along), dot(grad_x, way)) * size, vec2(dot(grad_y, along), dot(grad_y, way)) * size, field, look, bump);
	vec2 t = bump.xy * 2.0 - 1.0;
	lean = along * t.x - way * t.y;
}

// One picture on the land: from above, at 45 degrees where it slopes, from the side on walls. So nothing is stretched by more than a fifth.
// face: which way the triangle of the ground looks there; the smoothed direction would smear the picture over the steps of a wall.
void lay(int number, float size, vec3 spot, vec3 grad_x, vec3 grad_y, vec3 face, float field, out vec4 look, out vec4 bump, out vec3 lean) {
	float slope = smoothstep(0.86, 0.80, face.y), wall = smoothstep(0.50, 0.42, face.y);
	if (slope < 1.0) {
		copies(number, spot.xz * size, grad_x.xz * size, grad_y.xz * size, field, look, bump);
		vec2 t = bump.xy * 2.0 - 1.0;
		lean = vec3(t.x, 0.0, -t.y);
	} else {
		lean_on(number, size, spot, grad_x, grad_y, face, wall < 1.0 ? vec2(0.7071) : vec2(1.0, 0.0), field, look, bump, lean);
	}
	float more = slope < 1.0 ? slope : wall;
	if (more > 0.0 && more < 1.0) {
		vec4 look_next, bump_next;
		vec3 lean_next;
		lean_on(number, size, spot, grad_x, grad_y, face, slope < 1.0 ? vec2(0.7071) : vec2(1.0, 0.0), field, look_next, bump_next, lean_next);
		float share = smoothstep(0.35, 0.65, more + (look_next.a - look.a) * 0.3);
		look = mix(look, look_next, share);
		bump = mix(bump, bump_next, share);
		lean = mix(lean, lean_next, share);
	}
}

Layer flat_layer(int entry, vec3 spot, vec3 grad_x, vec3 grad_y, vec3 face, float field) {
	Layer result;
	vec4 look, bump;
	lay(int(skin[entry].x), skin[entry].y, spot, grad_x, grad_y, face, field, look, bump, result.lean);
	result.colour = vec4(paint[entry].rgb * look.rgb / 0.30, look.a);
	result.open = mix(1.0, bump.b * smoothstep(0.0, 0.55, look.a), skin[entry].w);
	result.rough = bump.a;
	return result;
}

Layer over(Layer a, Layer b, float share) {
	a.colour = mix(a.colour, b.colour, share);
	a.lean = mix(a.lean, b.lean, share);
	a.open = mix(a.open, b.open, share);
	a.rough = mix(a.rough, b.rough, share);
	return a;
}

const mat3 TURN = mat3(vec3(0.8, 0.0, -0.6), vec3(0.0, 1.0, 0.0), vec3(0.6, 0.0, 0.8));

// A material together with the patches of its mate.
Layer material(int entry, vec3 spot, vec3 grad_x, vec3 grad_y, vec3 face, float field, vec4 patches, float foot) {
	Layer base = flat_layer(entry, spot, grad_x, grad_y, face, habit[entry].w > 0.5 ? 0.0 : field);
	if (habit[entry].w > 1.5) {
		// Concrete is poured in fields, each a little lighter or darker than the next, with a joint between them.
		vec2 at = vec2(spot.x * 0.94 + spot.z * 0.34, spot.z * 0.94 - spot.x * 0.34) / vec2(5.2, 4.1), way = abs(fract(at) - 0.5);
		float joint = smoothstep(0.012 + foot * 0.5, 0.004, (0.5 - max(way.x, way.y)) * 4.1) * smoothstep(0.12, 0.03, foot);
		base.colour.rgb *= (0.88 + 0.24 * fract(sin(dot(floor(at), vec2(12.99, 78.23))) * 437.6)) * mix(1.0, 0.38, joint);
		base.colour.rgb *= mix(1.06, 0.78, smoothstep(0.30, 0.95, patches.g * 0.6 + patches.a * 0.4));  // rain, algae and dust
	}
	int mate = int(habit[entry].x);
	if (mate >= 0) {
		float want = habit[entry].y, soft = 0.10 + foot;
		float share = smoothstep(want + soft, want - soft, mix(patches.g, patches.a, 0.25));
		if (share > 0.01) {
			Layer other = flat_layer(mate, TURN * spot, TURN * grad_x, TURN * grad_y, TURN * face, 1.0 - field);
			other.lean = other.lean * TURN;
			float sharp = 0.08 + foot * 2.0;
			base = over(base, other, smoothstep(-sharp, sharp, share * 2.0 - 1.0 + (other.colour.a - base.colour.a) * 0.6));
		}
	}
	return base;
}

void fragment() {
	vec3 spot = v_vertex;
	vec3 grad_x = dFdxCoarse(v_vertex), grad_y = dFdyCoarse(v_vertex);
	float foot = max(length(grad_x), length(grad_y));  // metres that one pixel covers
	vec3 face = cross(grad_y, grad_x);
	face = normalize(face * (face.y < 0.0 ? -1.0 : 1.0) + vec3(0.0, 1e-12, 0.0));

	// The shape of the land, smoothed over the corners of its grid.
	vec2 cell = floor(UV), part = UV - cell;
	float h[12];
	ivec3 corner = get_index_coord(cell);
	bool inside = corner.z >= 0 && min(corner.x, corner.y) > 0 && max(corner.x, corner.y) < int(_region_size) - 2;
	const ivec2 AROUND[12] = {ivec2(0, 0), ivec2(1, 0), ivec2(0, 1), ivec2(1, 1), ivec2(-1, 0), ivec2(-1, 1), ivec2(2, 0), ivec2(2, 1), ivec2(0, -1), ivec2(1, -1), ivec2(0, 2), ivec2(1, 2)};
	for (int i = 0; i < 12; i++) {
		h[i] = texelFetch(_height_maps, inside ? corner + ivec3(AROUND[i], 0) : get_index_coord(cell + vec2(AROUND[i])), 0).r;
	}
	vec2 slope = mix(mix(vec2(h[1] - h[4], h[2] - h[8]), vec2(h[6] - h[0], h[3] - h[9]), part.x), mix(vec2(h[3] - h[5], h[10] - h[0]), vec2(h[7] - h[2], h[11] - h[1]), part.x), part.y);
	vec3 up = normalize(vec3(-slope.x, 2.0 * _vertex_spacing, -slope.y));
	// Below zero in hollows, above on ridges: metres over what is around.
	float ridge = (h[0] + h[1] + h[2] + h[3]) * 0.25 - (h[4] + h[5] + h[6] + h[7] + h[8] + h[9] + h[10] + h[11]) * 0.125;

	// How things are spread, from clumps to fields.
	vec4 patches = texture(land_fields, spot.xz / 41.0);
	vec4 wide = texture(land_fields, vec2(spot.x * 0.8 - spot.z * 0.6, spot.z * 0.8 + spot.x * 0.6) / 530.0);
	vec4 fine = texture(land_fields, spot.xz / 9.0);

	// Shares of the materials between the four corners. The borders are bent, which hides the grid.
	vec2 bent = UV + (vec2(patches.r, fine.r) + vec2(fine.g, patches.g) - 1.0) * 0.55;
	cell = floor(bent);
	part = bent - cell;
	float share[16];
	for (int i = 0; i < 16; i++) {
		share[i] = 0.0;
	}
	for (int i = 0; i < 4; i++) {
		ivec2 step_ = ivec2(i & 1, i >> 1);
		ivec3 at = get_index_coord(cell + vec2(step_));
		if (at.z < 0) {
			continue;
		}
		uint code = floatBitsToUint(texelFetch(_control_maps, at, 0).r);
		float weight = (step_.x == 1 ? part.x : 1.0 - part.x) * (step_.y == 1 ? part.y : 1.0 - part.y), blend = float(code >> 14u & 0xFFu) / 255.0;
		share[int(code >> 27u) & 15] += weight * (1.0 - blend);
		share[int(code >> 22u) & 15] += weight * blend;
	}

	// What a slope looks like from the air: outcrops, tufts and worn places that belong to no material.
	float alive = 0.0;
	for (int i = 0; i < 16; i++) {
		alive += share[i] * paint[i].a;
	}
	vec4 air = vec4(0.30, 0.30, 0.30, 0.0), air_bump = vec4(0.5, 0.5, 0.5, 0.8);
	vec3 air_lean = vec3(0.0);
	float steep = smoothstep(0.955, 0.80, up.y);
	bool wall = share[rock] > 0.5;
	float bed = up.y < 0.92 ? land_beds(spot) * smoothstep(9.0, 3.0, foot) : 0.0;
	if (alive + share[rock] > 0.02) {
		int which = wall ? 2 : steep + (patches.r - 0.5) * 0.4 > 0.45 ? 0 : 1;
		float blur = max(1.0, 0.16 / foot);  // near the feet only its large patches are left
		vec3 facing = normalize(up + vec3(patches.r - 0.5, 0.0, patches.g - 0.5) * 0.35);  // its patches are as large as the triangles of the land, which would show; and no straight seams
		lay(aerial[which], AIR_SIZE[which], spot, grad_x * blur, grad_y * blur, facing, wide.b, air, air_bump, air_lean);
		share[rock] += smoothstep(0.25, 0.75, air.a) * steep * smoothstep(0.30, 0.60, wide.g + ridge * 0.5) * alive * 2.5;
		// Hard beds come out of a slope one above the other.
		share[rock] += smoothstep(0.35, 0.90, bed + (air.a - 0.5) * 0.9) * smoothstep(0.90, 0.76, up.y) * smoothstep(0.36, 0.56, wide.g * 0.6 + wide.r * 0.4) * alive * 2.0;
	}

	// Beside paths and along walls people tread the grass down, rain washes it out, and leaves stay lying.
	vec2 border = land_border(spot.xz);
	float trodden = max(smoothstep(-0.55, -0.02, border.x + (fine.r - 0.5) * 0.9) * step(border.x, 0.5), smoothstep(-0.80, -0.10, border.y + (fine.g - 0.5) * 0.9)) * alive;
	share[soil] += trodden * (0.9 - patches.b * 0.5);
	share[litter] += trodden * patches.b * 0.9;

	float sky_seen = sky_share(v_vertex, vec3(0.0));
	vec4 close = vec4(0.5);
	float straw = 0.0;
	if (share[lawn] > 0.0) {
		close = textureGrad(land_fields, land_close(spot.xz), land_close(grad_x.xz), land_close(grad_y.xz));
		float bare = land_bare(patches, fine, sky_seen);
		straw = land_straw(bare, close);
		bare *= straw * share[lawn];
		share[lawn] -= bare * 0.62;
		share[soil] += bare * 0.42;
		share[litter] += bare * 0.20 * smoothstep(0.75, 0.40, sky_seen);
	}

	int first = 0, second = 0;
	float most = -1.0, next = -1.0, total = 0.0;
	for (int i = 0; i < 16; i++) {
		total += share[i];
		if (share[i] > most) {
			second = first;
			next = most;
			first = i;
			most = share[i];
		} else if (share[i] > next) {
			second = i;
			next = share[i];
		}
	}
	next = max(next, 0.0);
	float mown = share[lawn] / max(total, 1e-4);  // at the edge of the map there is nothing, and one point without a value upsets the exposure of the whole picture

	// Look past the stones near the feet.
	vec3 view = (INV_VIEW_MATRIX * vec4(-VIEW, 0.0)).xyz;  // from the eye to the ground
	float away = -VERTEX.z;
	vec3 seen = spot;
	if (closely > 0 && away < 9.0 && up.y > 0.72) {
		vec4 kind = skin[first];
		float at = habit[first].w > 0.5 ? 0.0 : patches.b * 9.0;
		vec3 copy = vec3(fract(vec2(0.754877, 0.569840) * floor(at + 0.5)), kind.x);
		vec2 slide = view.xz / max(-view.y, 0.25) * kind.z * smoothstep(9.0, 5.0, away);
		float level = 1.0, before = 1.0, height = 1.0, last = 1.0;
		int count = length(slide) > 0.07 ? closely * 2 : closely;  // a stone must not slip through between two steps
		for (int i = 0; i < count; i++) {
			before = level;
			last = height;
			level -= 1.0 / float(count);
			height = textureGrad(_texture_array_albedo, vec3((spot.xz + slide * (1.0 - level)) * kind.y + copy.xy, copy.z), grad_x.xz * kind.y, grad_y.xz * kind.y).a;
			if (height >= level) {
				break;
			}
		}
		float t = clamp((before - last) / min((before - last) - (level - height), -1e-3), 0.0, 1.0);
		seen.xz += slide * (1.0 - mix(before, level, t));
	}

	Layer land = material(first, seen, grad_x, grad_y, face, patches.b, patches, foot);
	float earth = float(first == soil);
	if (next > 0.03 * total) {
		Layer other = material(second, seen, grad_x, grad_y, face, patches.b, patches, foot);
		float sharp = 0.06 + foot * 1.5;
		float edge = (next - most) / (next + most) + (other.colour.a - land.colour.a) * 0.45 + (fine.a - 0.5) * 0.35 + (fine.r - 0.5) * 0.35;
		float cover = smoothstep(-sharp, sharp, edge);
		land = over(land, other, cover);
		alive = mix(paint[first].a, paint[second].a, cover);
		earth = mix(earth, float(second == soil), cover);
	} else {
		alive = paint[first].a;
	}

	// Colour of the place: the map of the satellite, what is seen from the air, dry and lush patches.
	vec4 local = textureLod(_color_maps, vec3(fract(UV2), float(max(get_index_coord(UV).z, 0))), log2(max(foot * _vertex_density, 1.0)));
	vec3 colour = land.colour.rgb * local.rgb;
	// Under trees hardly any sun arrives. Near the eye their shadows show that, further away none are drawn.
	colour *= 1.0 - 0.6 * smoothstep(150.0, 500.0, away) * share[litter] / max(total, 1e-4);
	// Stones in the picture are those of the rock above; where none lies there, plants grow like anywhere else.
	vec3 mood = land_mood(patches, wide, up, ridge), tuft = mix(min(air.rgb / 0.30, vec3(1.7)), vec3(0.85), air.a) * mood;
	float swath = mown > 0.0 ? land_swath(spot.xz, patches) * mown * smoothstep(0.6, 0.2, foot) : 0.0;
	if (mown > 0.0) {
		tuft = mix(tuft, land_even(mood, patches, fine, close) * (1.0 + 0.06 * swath), mown);
	}
	tuft *= 1.0 + 0.5 * pow(max(dot(view, sunward), 0.0), 3.0);  // against the sun light comes through the leaves
	float cane = smoothstep(bamboo_from - 120.0, bamboo_from + 120.0, spot.y) * smoothstep(bamboo_from + 1300.0, bamboo_from + 1100.0, spot.y) * alive;
	tuft = mix(tuft, vec3(dot(tuft, vec3(0.3333))), 0.7 * cane);  // a slope of bamboo is all of one plant
	vec3 dead = STRAW * dot(land.colour.rgb, vec3(0.3333)) / max(dot(paint[first].rgb, vec3(0.3333)), 1e-3) * (0.75 + 0.5 * close.g);
	colour *= mix(vec3(1.0), tuft * land_alpine(spot.y, bamboo_from), alive);
	colour = mix(colour, dead, straw * smoothstep(0.0, 0.3, alive) * step(0.01, mown));
	if (habit[first].w > 1.5) {  // algae on concrete where the sun hardly comes, at walls and under trees
		colour *= mix(vec3(1.0), vec3(0.58, 0.64, 0.40), (1.0 - alive) * smoothstep(0.62, 0.30, sky_seen) * smoothstep(0.38, 0.62, patches.g * 0.5 + fine.r * 0.5));
	}
	colour = mix(colour, land_cane_colour(colour, paint[1].rgb), cane);
	colour *= mix(vec3(1.0), mix(CANE_LEAF * mix(0.68, 0.38, smoothstep(40.0, 200.0, away)), vec3(0.4), smoothstep(100.0, 15.0, away)), cane);  // near the feet one sees the deep shade between the canes, and far slopes are less than half as bright on photographs
	vec3 split = vec3(0.0);
	if (wall && alive < 0.5) {
		colour *= land_split(spot, up, foot, land.colour.a, fine, split);
		alive = land_wall(colour, air, paint[moss].rgb * local.rgb * land_alpine(spot.y, bamboo_from), land.colour.a, fine, patches, smoothstep(0.35, 0.80, up.y), bed, cushions * land_sheltered(spot.y, bamboo_from));
	}

	// Water darkens what it wets and fills the gaps until they shine.
	float damp = habit[first].z;
	float wet = clamp(1.0 - local.a * 1.992, 0.0, 1.0);  // see dampness() in ground.py
	wet = max(wet, damp * smoothstep(0.52, 0.80, wide.r * 0.45 + (1.0 - mix(patches.r, wide.b, smoothstep(0.06, 0.25, foot))) * 0.55 - ridge * 0.4) * smoothstep(0.80, 0.97, up.y));
	float soaked = smoothstep(0.0, 0.35, wet * 1.35 - land.colour.a * 0.5);
	float pool = smoothstep(0.55, 0.70, wet - land.colour.a * 0.6 + (fine.r - 0.5) * 0.3) * smoothstep(0.985, 0.997, up.y) * (1.0 - smoothstep(0.02, 0.03, skin[first].z) * (1.0 - alive));  // between loose stones the water runs off
	colour *= mix(1.0, 0.50, soaked * (1.0 - 0.5 * alive));

	float relief = mix(1.0, 0.25, pool);
	vec3 lean = land.lean * mix(1.0, 0.55, alive) * relief + split * (1.0 - alive);
	lean += air_lean * (wall ? 0.9 : alive * mix(0.5, 1.1, steep) * (1.0 - mown));
	lean += vec3(0.56, 0.0, -0.83) * 0.08 * swath;  // the blades lie the way the mower went
	lean += land_steps(spot, up, patches, foot) * alive;
	fallen_leaves(colour, lean, spot.xz, grad_x.xz, grad_y.xz, foot, smoothstep(0.15, 0.70, 1.0 - sky_seen) * max(alive, earth * 0.6) * (0.10 + 0.55 * smoothstep(0.25, 0.75, patches.a * 0.5 + fine.r * 0.5)) * smoothstep(0.85, 0.95, up.y));
	vec3 facing = normalize(up + lean * 0.95);

	ALBEDO = colour;
	NORMAL = normalize(mat3(VIEW_MATRIX) * facing);
	float gloss = mix(clamp(land.rough, 0.45, 1.0), 0.50, soaked * (1.0 - 0.6 * alive));
	gloss = mix(gloss, max(gloss, 0.90), smoothstep(0.01, 0.12, foot));  // from far away the picture forgets how the stones lean, and would shine like a floor
	ROUGHNESS = mix(gloss, 0.04, pool);
	SPECULAR = mix(mix(0.28, 0.12 * land_shine(view, sunward), alive), 0.42, soaked);
	SPECULAR *= mix(mix(0.35, 1.0, smoothstep(0.05, 0.45, dot(facing, -view))), 1.0, pool);  // seen along the ground the stones hide the wet sides of each other
	float hollow = mix(1.0, smoothstep(0.05, 0.55, air_bump.b), (wall ? 0.7 : alive * 0.55 * (1.0 - mown)));
	AO = mix(land.open * hollow, 1.0, pool);
	AO_LIGHT_AFFECT = 0.55 + 0.35 * smoothstep(0.03, 0.045, skin[first].z) * (1.0 - alive);  // between coarse stones the sun does not reach the bottom either
	AO_LIGHT_AFFECT *= (1.0 - AO) / max(1.0 - AO * sky_seen, 0.01);  // the map counts for the light of the sky only
	AO *= sky_seen;
	SPECULAR *= sky_seen;
	polish = SPECULAR;
}
