shader_type spatial;
// Loose stones, half sunk in the soil. VERTEX: place on a stone of one metre, UV2.x: number of the stone, UV2.y: its shape, from 6 on slabs with sharp edges.

#include "land.gdshaderinc"
#include "shade.gdshaderinc"
#include "rock_skin.gdshaderinc"
#include "sunlight.gdshaderinc"

uniform float side = 16.0;
uniform float first = 200.0;  // the other ones end where the mesh for far away begins
uniform float reach = 70.0;
uniform float plates = 0.0;  // how many lie in a patch when these are the flat pieces that cover a scree and the bank of a river, else 0
uniform int rock = 0;
uniform int moss = 0;

varying flat float kept;  // how much grows on it
varying flat vec3 tint;
varying flat vec3 plants;
varying flat float wet;
varying flat float worn;  // 1 for pieces that water has rolled
varying vec3 local;  // metres on the stone, elsewhere in the picture for every stone
varying float above;  // how far out of the soil, 1 for the height of the stone
varying vec3 skyward;  // the direction for the light in the world

void vertex() {
	vec2 corner = MODEL_MATRIX[3].xz;
	float number = UV2.x;
	vec2 spot = land_place(corner + 1.5, number, side);
	float dice = hash(spot * 97.0), more = hash(spot.yx * 131.0), third = hash(spot * 61.0);
	float away = distance(spot, viewer.xz);
	float left = smoothstep(reach, reach * 0.8, away) * (number < first ? 1.0 : smoothstep(30.0, 18.0, away));
	bool slab = UV2.y > 5.5;
	int material = left > 0.0 ? land_material(spot, dice) : -1;
	float size = 0.0;
	bool bank = false;
	if (plates > 0.5) {
		// Hand-sized pieces and smaller ones, a few as wide as a tray, so many that they lie over each other. The wide ones are seen from further away.
		bank = material >= 0 && grows[material].w > 0.2 && grows[material].w < 0.5;
		float crowd = material < 0 ? 0.0 : bank ? mix(0.45, 1.0, smoothstep(0.45, 0.25, land_tint(spot).a)) : step(0.5, grows[material].w);
		size = crowd * 1.1 > more + 0.45 * noise(spot / 2.3) ? 0.05 + 0.46 * (1.0 - pow(number / plates, 0.35)) * (0.7 + 0.6 * third) * (bank ? 0.7 : 1.0) : 0.0;
		size *= smoothstep(1.0, 0.75, away / (reach * clamp(size * 4.0, 0.3, 1.0)));
	} else if (material >= 0 && material < 16 && grows[material].w * (slab ? 1.0 : 2.2) > more * (0.4 + 1.2 * noise(spot / 5.0))) {
		// Many small ones and a few large ones.
		size = 0.06 + 0.60 * pow(hash(spot * 13.0), 6.0) + 0.12 * hash(spot * 17.0);
		size *= slab ? 1.25 : 1.0;
		size *= mix(1.0, smoothstep(0.0, 0.1, size * 30.0 / max(away, 1.0) - 0.05), step(15.0, away)) * left;
	}
	vec4 land = size > 0.0 ? land_surface(spot) : vec4(0.0, 1.0, 0.0, -1e5);
	// Frost breaks rock into slabs. Water, and soil in the lowlands, have worn the others round.
	if (land.w < -9e4 || plates < 0.5 && slab != (material == rock || grows[max(material, 0)].w > 0.5 || land.w > bamboo_from)) {
		VERTEX = vec3(0.0, -1e5, 0.0);
	} else {
		vec4 local_tint = land_tint(spot);
		// Among plants lie pieces of the rock below them.
		tint = paint[grows[material].y > 0.12 ? rock : material].rgb * local_tint.rgb * (0.70 + 0.65 * hash(spot * 19.0)) * mix(vec3(1.06, 0.99, 0.90), vec3(0.95, 1.0, 1.07), hash(spot * 43.0));
		tint *= slab && !bank && hash(spot * 71.0) > 0.88 ? vec3(1.22, 0.96, 0.70) : vec3(1.0);  // some are rusty
		plants = paint[moss].rgb * local_tint.rgb;
		kept = cushions * 0.8 * land_sheltered(land.w, bamboo_from);
		wet = clamp(1.0 - local_tint.a * 1.992, 0.0, 1.0);
		float c = cos(dice * TAU), s = sin(dice * TAU);
		// It lies on its flat side along the slope.
		vec3 up = normalize(land.xyz + vec3(third - 0.5, 0.0, more - 0.5) * (bank ? 0.25 : 0.5)), along = normalize(cross(up, vec3(-s, 0.0, c)));
		mat3 spin = mat3(along, up, cross(along, up));
		vec3 squash = vec3(1.0, mix(0.35, 0.85, third) * (slab ? 0.6 : 1.0), mix(0.6, 1.0, more));
		worn = 0.0;
		if (plates > 0.5) {
			worn = bank ? 0.5 : 0.0;
			squash.y = mix(0.10, bank ? 0.22 : 0.30, hash(spot * 29.0));
			kept *= bank ? 0.0 : 1.0;  // the next flood turns them over
			tint *= bank ? 0.85 : 1.0;
		}
		vec3 body = spin * (VERTEX * squash) * size + vec3(0.0, size * squash.y * mix(-0.06, 0.24, more) + (plates > 0.5 ? 0.04 * third : 0.0), 0.0);
		above = dot(body, land.xyz) / size;
		local = VERTEX * size + spot.xyx * vec3(0.37, 0.71, 0.13);
		VERTEX = vec3(spot.x, land.w, spot.y) + body;
		skyward = normalize(spin * (mix(NORMAL, normalize(VERTEX), worn) / squash));
		NORMAL = skyward;
	}
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	vec3 n = normalize(skyward);
	Skin skin = rock_skin(wall.x, local / 1.3, n);
	float grown = smoothstep(0.55, 0.80, n.y * 0.55 + noise(local.xz * 9.0) * 0.45 + (skin.colour.a - 0.5) * 0.3) * kept;
	ALBEDO = tint * skin.colour.rgb / 0.30;
	ALBEDO = mix(ALBEDO, plants * (0.5 + skin.colour.a), grown) * mix(1.0, 0.5, wet * (1.0 - 0.5 * grown));
	float foot = smoothstep(-0.02, 0.13, above + (skin.colour.a - 0.5) * 0.06);
	ALBEDO *= mix(0.55, 1.0, foot);  // soil sticks to it
	n = normalize(n + skin.lean * 0.8);
	ROUGHNESS = mix(0.88, 0.45, wet);
	SPECULAR = mix(0.25, 0.42, wet);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	AO = mix(0.35, 1.0, foot) * mix(1.0, skin.open, 0.6);
	AO_LIGHT_AFFECT = 0.5;
	float sky_seen = sky_share((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, vec3(0.0));
	AO_LIGHT_AFFECT *= (1.0 - AO) / max(1.0 - AO * sky_seen, 0.01);  // the map counts for the light of the sky only
	AO *= sky_seen;
	SPECULAR *= sky_seen;
	polish = SPECULAR;
}
