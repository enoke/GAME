shader_type spatial;
// Ledges that stick out of steep walls, where the height map only knows a smooth slope. Most lie in beds, one above the other.
// VERTEX: place on a block of one metre whose z points out of the wall, UV2.x: number of the block.

#include "land.gdshaderinc"
#include "shade.gdshaderinc"
#include "rock_skin.gdshaderinc"
#include "sunlight.gdshaderinc"

uniform float side = 48.0;
uniform float reach = 320.0;
uniform int rock = 0;  // number of the material that such blocks grow from
uniform int moss = 0;

varying flat vec3 tint;
varying flat vec3 plants;
varying flat float wet;
varying vec3 world;
varying vec3 skyward;
varying float depth;  // 0 where the block leaves the wall

void vertex() {
	vec2 corner = MODEL_MATRIX[3].xz;
	vec2 spot = land_place(corner + 5.5, UV2.x, side);
	float dice = hash(spot * 97.0), more = hash(spot.yx * 131.0), third = hash(spot * 61.0);
	float away = distance(spot, viewer.xz);
	float left = smoothstep(reach, reach * 0.8, away);
	vec4 land = vec4(0.0, 1.0, 0.0, -1e5);
	float size = 0.0;
	if (left > 0.0 && land_material(spot, 0.5) == rock) {
		land = land_surface(spot);
		// On a wall more of the surface lies above each place on the map.
		float steep = smoothstep(0.80, 0.62, land.y);
		float crowd = smoothstep(0.25, 0.75, noise(spot / 14.0)) * 0.8 + 0.2;
		crowd *= 0.25 + 0.9 * smoothstep(-0.2, 0.7, land_beds(vec3(spot.x, land.w, spot.y)));  // most on the hard beds
		if (land.w > -9e4 && more < 0.42 * steep * crowd / max(land.y, 0.16)) {
			size = (1.1 + 4.2 * pow(third, 2.4)) * mix(0.45, 1.25, steep) * left;  // on a slope a large one would lie there like a coffin
			size *= smoothstep(0.0025, 0.0045, size / max(away, 1.0));
		}
	}
	if (size <= 0.0) {
		VERTEX = vec3(0.0, -1e5, 0.0);
	} else {
		// Out of a wall they stand like shelves, on a slope they lean back with it.
		vec3 out_of = normalize(vec3(land.x, mix(0.90, 0.30, smoothstep(0.74, 0.42, land.y)) * land.y, land.z) + 1e-4);
		vec3 along = normalize(cross(vec3(0.0, 1.0, 0.0), out_of));
		along = normalize(along + vec3(0.0, dot(along.xz, vec2(-0.20, 0.12)) + (dice - 0.5) * 0.24, 0.0));
		vec3 up = normalize(cross(out_of, along));
		mat3 stand = mat3(along, up, out_of);
		vec3 stretch = vec3(mix(1.1, 2.6, dice) * mix(1.0, 0.6, smoothstep(1.5, 4.0, size)), mix(0.40, 0.95, hash(spot * 29.0)), mix(0.45, 0.80, more / 0.42)) * size;
		float turned = hash(spot * 71.0) < 0.5 ? 1.0 : -1.0;
		vec3 body = VERTEX * vec3(turned, 1.0, 1.0) * stretch;
		depth = body.z / size;
		VERTEX = vec3(spot.x, land.w, spot.y) + stand * body;
		skyward = normalize(stand * (NORMAL * vec3(turned, 1.0, 1.0) / stretch));
		vec4 local = land_tint(spot);
		tint = paint[rock].rgb * local.rgb * mix(0.85, 1.12, third);
		plants = paint[moss].rgb * local.rgb;
		wet = clamp(1.0 - local.a * 1.992, 0.0, 1.0);
	}
	world = VERTEX;
	NORMAL = skyward;
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	vec3 n = normalize(skyward);
	// The same patches as on the wall behind it.
	vec4 patches = texture(land_fields, world.xz / 41.0), fine = texture(land_fields, world.xz / 9.0);
	Skin skin = rock_skin(mix(patches.g, patches.a, 0.25) < 0.42 ? wall.y : wall.x, world / wall.w, n);
	Skin air = rock_skin(wall.z, world / 50.0, n);
	vec3 split = vec3(0.0);
	vec3 colour = tint * skin.colour.rgb / 0.30 * land_split(world, n, length(fwidth(world)), skin.colour.a, fine, split);
	if (leaves_of_rock > 0.0) {  // from above one sees no beds but broken plates with gaps between them
		vec4 broken = texture(land_fields, world.xz / 1.7), small = texture(land_fields, world.zx / 0.6);
		float top = smoothstep(0.62, 0.88, n.y);
		colour *= mix(1.0, 0.28 + 0.40 * smoothstep(0.35, 0.65, broken.r * 0.6 + small.g * 0.4), top);
		split += vec3(broken.g - 0.5, 0.0, small.r - 0.5) * 1.4 * top;
	}
	float grown = land_wall(colour, air.colour, plants, skin.colour.a, fine, patches, smoothstep(0.35, 0.80, n.y) + 0.35 * smoothstep(0.55, 0.9, n.y), land_beds(world), cushions * land_sheltered(world.y, bamboo_from));
	ALBEDO = colour * mix(1.0, 0.50, wet * (1.0 - 0.5 * grown));
	n = normalize(n + skin.lean * mix(0.95, 0.5, grown) + air.lean * 0.5 + split * (1.0 - grown));
	ROUGHNESS = mix(0.90, 0.45, wet * (1.0 - 0.6 * grown));
	SPECULAR = mix(0.28, 0.42, wet);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	AO = mix(1.0, skin.open * smoothstep(0.0, 0.55, skin.colour.a), 0.8) * mix(0.45, 1.0, smoothstep(0.0, 0.28, depth));
	AO_LIGHT_AFFECT = 0.5;
	float sky_seen = sky_share((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, vec3(0.0));
	AO_LIGHT_AFFECT *= (1.0 - AO) / max(1.0 - AO * sky_seen, 0.01);  // the map counts for the light of the sky only
	AO *= sky_seen;
	SPECULAR *= sky_seen;
	polish = SPECULAR;
}
