// Light of the clear sky from any direction, out of the table that worldgen/sky.py computes. Set by daylight.gd.

global uniform sampler3D sky_table : filter_linear, repeat_disable;
global uniform vec4 sky_state;  // depth in the table, strength, share of the sky under one grey layer, light of that layer
global uniform vec4 sky_night;  // the same two for the moon, light over towns, what is left without any lamp
global uniform vec3 sky_sun;  // towards the sun, also when it is below the horizon
global uniform vec2 sky_high;  // share of the dustier third of the table, light of the zenith at this height above the sea
global uniform vec4 air_state;  // what dust takes from light per metre at the sea, height in which it gets a third, light of thick fog, share of it
global uniform vec3 sunward;  // towards whatever lights the ground, sun or moon

vec3 _sky_from(vec3 way, vec3 lamp, float depth) {
	vec2 size = vec2(textureSize(sky_table, 0).xy);
	float rise = asin(clamp(way.y, 0.0, 1.0)) / (0.5 * PI);
	float turn = acos(clamp(dot(normalize(way.xz + 1e-5), normalize(lamp.xz + 1e-5)), -1.0, 1.0)) / PI;
	vec3 at = vec3((sqrt(vec2(turn, rise)) * (size - 1.0) + 0.5) / size, depth);
	vec3 light = textureLod(sky_table, at, 0.0).rgb;
	if (sky_high.x > 0.0) {
		light = mix(light, textureLod(sky_table, at + vec3(0.0, 0.0, 1.0 / 3.0), 0.0).rgb, sky_high.x);
	}
	return light * mix(1.0, sky_high.y, sqrt(rise));
}

// Before exposure, without the disc of the sun and without clouds. Below the horizon it is the colour at the horizon.
vec3 sky_light(vec3 way) {
	vec3 light = sky_state.y > 0.0 ? _sky_from(way, sky_sun, sky_state.x) * sky_state.y : vec3(0.0);
	if (sky_night.y > 0.0) {
		light += _sky_from(way, sunward, sky_night.x) * sky_night.y;
	}
	float up = max(way.y, 0.0);
	light += vec3(1.0, 0.72, 0.46) * sky_night.z * exp(-up * 5.0) + vec3(0.55, 0.72, 1.0) * sky_night.w;
	// A closed layer of cloud is brightest overhead, inside a fog all directions are nearly the same.
	float more = mix(2.0, 0.5, air_state.w);
	return mix(light, vec3(0.96, 1.0, 1.05) * sky_state.w * (1.0 + more * up) / (1.0 + more * 0.667), sky_state.z);
}
