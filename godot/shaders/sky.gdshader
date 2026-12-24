shader_type sky;
// The sky behind everything. Clouds are drawn over it by clouds.gdshader; here they only count for the light on the land and for mirrors.

#include "sky_light.gdshaderinc"
#include "clouds.gdshaderinc"

uniform sampler2D stars : source_color, filter_linear, repeat_enable;
uniform float star_light = 0.0;
uniform vec3 disc = vec3(0.0);  // brightness of the sun or the moon
uniform vec3 ground = vec3(0.1);  // light from the ground, for whatever looks down

void sky() {
	vec3 light = sky_light(EYEDIR);
	if (AT_CUBEMAP_PASS) {
		vec4 cloud = clouds_towards(newer > 0.5 ? eye_b : eye_a, EYEDIR) * (1.0 - kind.a);
		light = light * (1.0 - cloud.a) + cloud.rgb;
		light = mix(light, ground, smoothstep(0.0, -0.06, EYEDIR.y));
	} else {
		if (star_light > 0.0) {
			vec2 at = vec2(atan(EYEDIR.x, -EYEDIR.z) / TAU, acos(clamp(EYEDIR.y, -1.0, 1.0)) / PI);
			light += textureLod(stars, at, 0.0).rgb * star_light * smoothstep(0.0, 0.25, EYEDIR.y);
		}
		// Half a degree wide, darker towards its rim.
		float off = length(EYEDIR - sunward) / 0.00465;
		light += disc * smoothstep(1.04, 0.96, off) * (0.4 + 0.6 * sqrt(max(1.0 - off * off, 0.0)));
	}
	COLOR = light;
}
