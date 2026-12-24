shader_type spatial;
render_mode cull_disabled;
// Copies of street furniture and vehicles. COLOR: reflectance, and in alpha what the surface is (see street.py).
// INSTANCE_CUSTOM: the paint of this copy.

uniform float night = 0.0;
uniform float shine = 0.0;  // strength of what is a lamp, after dark

varying flat vec3 paint;
varying flat float how;

void vertex() {
	paint = INSTANCE_CUSTOM.rgb;
	how = COLOR.a;
}

void fragment() {
	bool painted = abs(how - 0.25) < 0.1, glass = abs(how - 0.5) < 0.1, lamp = how > 0.65;
	ALBEDO = painted ? paint : COLOR.rgb;
	ROUGHNESS = painted ? 0.28 : glass ? 0.05 : 0.6;
	SPECULAR = painted || glass ? 0.6 : 0.35;
	METALLIC = 0.0;
	EMISSION = lamp ? COLOR.rgb * mix(0.05, 1.0, night) * shine : vec3(0.0);
}
