shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx;
// One patch of grass. Every blade finds its own place, so nothing has to be stored.
// VERTEX: across the blade (-1 to 1), along it (0 to 1), number of the blade in its tuft. UV.x: number of the tuft.

#include "land.gdshaderinc"

uniform float side = 16.0;
uniform float tufts = 8192.0;  // in a whole patch at full density
uniform float reach = 90.0;
uniform float amount = 1.0;

varying vec3 root;
varying float along;

varying vec3 skyward;  // the direction for the light in the world, the same for both sides of a leaf

void vertex() {
	vec2 corner = MODEL_MATRIX[3].xz;
	float number = UV.x, blade = VERTEX.z, edge = VERTEX.x;  // VERTEX is overwritten below
	vec2 spot = land_place(corner, number, side);
	float dice = hash(spot * 97.0), more = hash(spot.yx * 131.0 + blade);
	float away = distance(spot, viewer.xz);
	// Fewer and wider tufts further away. A tuft shrinks before it is left out.
	float share = pow(5.0 / max(away, 5.0), 1.3) * amount;
	float rank = number / tufts;
	float left = smoothstep(share, share * 0.8, rank) * smoothstep(reach, reach * 0.75, away);
	along = VERTEX.y;
	float tall = 0.0;
	int material = left > 0.0 ? land_material(spot, dice) : -1;
	vec3 colour = vec3(0.0);
	if (material >= 0 && material < 16) {
		vec4 kind = grows[material];
		float patchy = noise(spot / 7.0) * 0.6 + noise(spot / 1.7) * 0.4;
		if (kind.y * (0.55 + 0.9 * patchy) > hash(spot.yx * 53.0)) {
			tall = kind.x * (0.45 + 1.1 * patchy) * (0.6 + 0.8 * more) * left;
			colour = land_colour(spot, material);
		}
	}
	vec4 land = tall > 0.0 ? land_surface(spot) : vec4(0.0, 1.0, 0.0, -1e5);
	if (land.w < -9e4 || land.y < 0.62) {
		VERTEX = vec3(0.0, -1e5, 0.0);
	} else {
		float turn = more * TAU + blade * 2.4;
		vec3 across = vec3(cos(turn), 0.0, sin(turn));
		vec3 lean = vec3(-across.z, 0.0, across.x);
		float bend = 0.25 + 0.6 * hash(spot * 31.0 + blade * 7.0);
		float wide = (0.0035 + 0.016 * tall) * (1.0 + away * 0.13);
		float gust = noise(spot / 9.0 - wind.xz * TIME * 1.6) * 0.8 + 0.2 * sin(TIME * 5.0 + dice * 30.0);
		vec3 base = vec3(spot.x, land.w - 0.02, spot.y) + lean * (0.02 + 0.09 * more) * (1.0 + away * 0.04);
		vec3 at = base;
		float t = along;
		at += vec3(0.0, 1.0, 0.0) * tall * (t - 0.25 * bend * t * t);
		at += (lean * bend * 0.75 + vec3(wind.x, 0.0, wind.z) * gust * 0.55 * wind.y) * tall * t * t;
		at += across * edge * wide * (1.0 - t * t);
		VERTEX = at;
		skyward = normalize(land.xyz + lean * 0.35 * (0.3 + t) + across * edge * 0.25);
	}
	root = colour * (0.8 + 0.4 * dice) * mix(vec3(1.0), vec3(1.25, 1.08, 0.75), step(0.86, more) * 0.7);
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	// Dark between the stems, light at the tips. On average it is the colour of the ground, so the edge of the grass does not show.
	ALBEDO = root * mix(0.55, 1.45, along);
	AO = mix(0.55, 1.0, along);
	BACKLIGHT = root * vec3(0.9, 1.0, 0.5) * 0.5 * along;
	ROUGHNESS = 0.75;
	SPECULAR = 0.25;
	NORMAL = normalize((VIEW_MATRIX * vec4(skyward, 0.0)).xyz);
}
