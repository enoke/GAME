// The haze between the eye and a point: air scatters blue, dust and moisture lie lower and scatter all colours.
// Whatever is far enough away ends in the colour of the sky at the horizon behind it.
// Everything solid gets it from air.gdshader. What is drawn after that pass (water, spray) takes FOG = air_fog(point) in fragment().

#include "sky_light.gdshaderinc"

global uniform vec4 air_mist;  // the same for mist that lies on low land: strength, its top above the sea, how softly it ends there

// Metres of air as dense as at the sea, on the way between two heights.
float _air_path(float from, float to, float away, float scale) {
	float d = (to - from) / scale;
	return away * exp(-max(from, -200.0) / scale) * (abs(d) < 1e-3 ? 1.0 - 0.5 * d : (1.0 - exp(-clamp(d, -40.0, 40.0))) / d);
}

// Share of the way that runs below a level.
float _air_below(float from, float to, float level, float soft) {
	float a = (level - from) / soft, b = (level - to) / soft;
	// Antiderivative of a smooth step, so banks of mist have no edge.
	float fa = log(1.0 + exp(clamp(a, -30.0, 30.0))), fb = log(1.0 + exp(clamp(b, -30.0, 30.0)));
	return abs(a - b) < 1e-3 ? 1.0 / (1.0 + exp(-clamp(a, -30.0, 30.0))) : (fa - fb) / (a - b);
}

// Light that the air adds, and in w the share of the light behind that it takes away.
vec4 air_between(vec3 eye, vec3 point) {
	vec3 way = point - eye;
	float away = length(way);
	// The first metres stand in the shade of trees and houses as often as not, and nobody sees haze there but in a fog.
	away -= 60.0 * (1.0 - exp(-away / 60.0)) * (1.0 - air_state.w);
	vec3 lost = vec3(5.8e-6, 13.6e-6, 33.1e-6) * _air_path(eye.y, point.y, away, 8000.0) + air_state.x * _air_path(eye.y, point.y, away, air_state.y);
	float mist = air_mist.x > 0.0 ? air_mist.x * away * _air_below(eye.y, point.y, air_mist.y, air_mist.z) : 0.0;
	vec3 through = exp(-lost);
	vec3 glow = sky_light(normalize(vec3(way.x, 0.0, way.z) + 1e-5)) * (1.0 - through);
	float veil = exp(-mist);
	glow = mix(vec3(0.97, 1.0, 1.03) * air_state.z, glow, veil);
	return vec4(glow, 1.0 - dot(through, vec3(0.3, 0.45, 0.25)) * veil);
}

vec4 air_fog(vec3 eye, vec3 point) {
	vec4 air = air_between(eye, point);
	return vec4(air.rgb / max(air.w, 1e-4), air.w);
}
