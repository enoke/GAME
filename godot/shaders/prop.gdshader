shader_type spatial;
render_mode cull_disabled;
// Copies of street furniture and vehicles. COLOR: reflectance, and in alpha what the surface is (see street.py).
// INSTANCE_CUSTOM: the paint of this copy.
#include "res://shaders/wall.gdshaderinc"
#include "shade.gdshaderinc"
#include "sunlight.gdshaderinc"

uniform float night = 0.0;
uniform float shine = 0.0;  // strength of what is a lamp, after dark
uniform float from = -1.0;  // metres to the player between which this model of the thing is shown
uniform float until = 1e9;

varying flat vec3 paint;
varying flat float how;
varying flat float number;
varying vec3 world;
varying vec3 inner;  // place within the thing

void vertex() {
	paint = INSTANCE_CUSTOM.rgb;
	how = COLOR.a;
	vec3 middle = MODEL_MATRIX[3].xyz;
	number = fract(dot(middle.xz, vec2(0.317, 0.731)));
	inner = VERTEX;
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float away = distance(middle, MAIN_CAM_INV_VIEW_MATRIX[3].xyz);
	if (away < from || away >= until) {
		VERTEX = vec3(uintBitsToFloat(0x7FC00000u));
	}
}

void fragment() {
	bool painted = abs(how - 0.25) < 0.1, glass = abs(how - 0.5) < 0.1, lamp = abs(how - 0.75) < 0.1, metal = how > 0.9;
	vec3 colour = painted ? paint : COLOR.rgb;
	float rough = painted ? 0.24 : glass ? 0.04 : metal ? 0.30 : lamp ? 0.15 : 0.62;
	if (painted || lamp || !glass && !metal) {
		// Dust all over, more of it low down where the wheels throw it. Some are washed often and some never.
		float dirt = (0.10 + 0.60 * smoothstep(0.75, 0.15, inner.y)) * number * (0.4 + 0.9 * texture(weather, inner.xy / 2.3 + number).r);
		colour = mix(colour, vec3(0.13, 0.115, 0.095), dirt * 0.8);
		rough = mix(rough, 0.75, dirt);
	}
	float flat_on = max(dot(normalize(NORMAL), normalize(VIEW)), 0.0);
	if (painted || glass || metal) {
		vec3 way = (INV_VIEW_MATRIX * vec4(reflect(-normalize(VIEW), normalize(NORMAL)), 0.0)).xyz;
		RADIANCE = across(world, way, max(inner.y, 0.0), rough);
	}
	ALBEDO = colour;
	ROUGHNESS = rough;
	METALLIC = metal ? 1.0 : 0.0;
	SPECULAR = painted || glass ? 0.6 : 0.35;
	EMISSION = lamp ? COLOR.rgb * mix(0.05, 1.0, night) * shine : vec3(0.0);
	float sky_seen = sky_share((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, vec3(0.0));
	AO = sky_seen;
	SPECULAR *= sky_seen;
	polish = SPECULAR;
}
