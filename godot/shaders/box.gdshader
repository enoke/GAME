shader_type spatial;
// Buildings of a city in the distance: one box each, with storeys and windows that melt into the average.

uniform float night = 0.0;

varying flat vec3 wall;
varying flat vec3 roof;
varying flat float seed;
varying vec2 place;  // metres along the wall and up
varying float top;

float hash(vec2 p) {
	uvec2 q = uvec2(ivec2(floor(p))) * uvec2(1597334673u, 3812015801u);
	uint h = (q.x ^ q.y) * 1597334673u;
	return float(h ^ (h >> 16u)) / 4294967295.0;
}

void vertex() {
	wall = INSTANCE_CUSTOM.rgb;
	int code = int(INSTANCE_CUSTOM.a * 4095.0 + 0.5);
	vec3 steps = vec3(float(code >> 8), float(code >> 4 & 15), float(code & 15)) / 15.0;
	roof = steps * steps;
	seed = hash(MODEL_MATRIX[3].xz * 8.0);
	vec3 sides = vec3(length(MODEL_MATRIX[0]), length(MODEL_MATRIX[1]), length(MODEL_MATRIX[2]));
	place = vec2(abs(NORMAL.x) > 0.5 ? VERTEX.z * sides.z : VERTEX.x * sides.x, VERTEX.y * sides.y);
	top = NORMAL.y;
}

void fragment() {
	vec3 colour = wall;
	float glow = 0.0;
	if (top > 0.5) {
		colour = roof;
	} else {
		vec2 at = place / vec2(3.3, 3.3);
		vec2 width = fwidth(at);
		float blur = clamp(max(width.x, width.y), 0.02, 1.0);
		float share = 0.24 + 0.2 * seed;
		vec2 off = abs(fract(at) - 0.5) - vec2(0.36, 0.25);
		float pane = mix(smoothstep(blur, -blur, max(off.x, off.y)), share, smoothstep(0.35, 0.9, blur));
		colour = mix(colour, vec3(0.045, 0.05, 0.055), pane * 0.85);
		glow = pane * step(0.62, hash(floor(at) + floor(seed * 900.0))) * smoothstep(1.0, 0.5, blur) + share * 0.3 * smoothstep(0.5, 1.0, blur);
	}
	ALBEDO = colour;
	ROUGHNESS = 0.8;
	SPECULAR = 0.3;
	EMISSION = glow * night * vec3(1.0, 0.70, 0.40) * 0.16;
}
