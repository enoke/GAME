// The haze between the eye and a point: air scatters blue, dust and moisture lie lower and scatter all colours.
// Whatever is far enough away ends in the colour of the sky at the horizon behind it.
// Everything solid gets it from air.gdshader. What is drawn after that pass (water, spray) takes FOG = air_fog(point) in fragment().

#include "sky_light.gdshaderinc"

global uniform vec4 air_mist;  // the same for mist that lies on low land: strength, its top above the sea, how softly it ends there
global uniform vec3 open_light;  // what a white sheet on open ground gives back

const vec3 AIR = vec3(5.8e-6, 13.6e-6, 33.1e-6);  // share of the light that a metre of clean air at the sea scatters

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

// Light of thick mist, and in w the share of what is behind that still comes through. Drops throw most of the light on in the same direction.
vec4 air_misted(vec3 eye, vec3 point) {
	vec3 way = point - eye;
	float away = length(way);
	float ahead = max(dot(way / max(away, 1e-3), sunward), 0.0) * (1.0 - sky_state.z);
	// Land that lies much lower has a mist of its own or none.
	float mist = air_mist.x > 0.0 ? air_mist.x * away * (_air_below(eye.y, point.y, air_mist.y, air_mist.z) - _air_below(eye.y, point.y, air_mist.y - 90.0, 20.0)) : 0.0;
	return vec4(open_light * (0.7 + 1.3 * pow(ahead, 6.0)), exp(-max(mist, 0.0)));
}

// Light that the air adds, and in w the share of the light behind that it takes away.
vec4 air_between(vec3 eye, vec3 point) {
	vec3 way = point - eye;
	float away = length(way);
	// The first metres stand in the shade of trees and houses as often as not, and nobody sees haze there but in a fog.
	away -= 250.0 * (1.0 - exp(-away / 250.0)) * (1.0 - air_state.z);
	vec3 smoke = mix(vec3(0.8, 1.0, 1.3), vec3(1.0), air_state.z) * air_state.x;  // finer than fog
	vec3 lost = AIR * _air_path(eye.y, point.y, away, 8000.0) + smoke * _air_path(eye.y, point.y, away, air_state.y);
	vec4 mist = air_misted(eye, point);
	vec3 through = exp(-lost);
	vec3 level = vec3(way.x, 0.0, way.z) + 1e-5;
	vec3 glow = sky_light(normalize(level));
	// Once the sun has set, the red along the horizon is light far out in high air. The air before the hills is in the shade of the earth, blue and
	// half as bright as the sky, and only far away it melts into the colour of the horizon.
	float set = smoothstep(-0.02, -0.09, sky_sun.y) * exp(-away / 12000.0);
	if (set > 0.0) {
		glow = mix(glow, 0.55 * sky_light(normalize(level + vec3(0.0, 0.8 * length(level), 0.0))), set);
	}
	// The horizon is the light of some 280 km of air. Over high mountains that is too little for red, so the air itself is less blue than it.
	vec3 whole = AIR * 283000.0 * exp(-max(eye.y, 0.0) / 8000.0) + smoke * sqrt(1.0e7 * air_state.y) * exp(-max(eye.y, 0.0) / air_state.y);
	glow *= min((1.0 - through) / (1.0 - exp(-whole)), vec3(1.0));
	return vec4(mix(mist.rgb, glow, mist.w), 1.0 - dot(through, vec3(0.3, 0.45, 0.25)) * mist.w);
}

vec4 air_fog(vec3 eye, vec3 point) {
	vec4 air = air_between(eye, point);
	return vec4(air.rgb / max(air.w, 1e-4), air.w);
}
