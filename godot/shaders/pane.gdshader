shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, fog_disabled;
// The pane of a window, seen from the room: what it throws back of the room lies over what one sees outside. By day one
// notices it only before something dark, at night it is a mirror with all the lamps in it. The numbers are those of
// indoors.gdshader; how bright the room is stands in the same picture of the plan, see worldgen/indoors/light.py.

uniform sampler2D chart : filter_linear, repeat_disable, hint_default_black;
uniform vec4 chart_place = vec4(0.0, 0.0, 1.0, 1.0);
uniform vec4 home = vec4(0.0, 0.0, 1.0, 0.0);
uniform float base = 0.0;
uniform float ceiling = 3.0;

global uniform float lamplight;
global uniform vec3 skylight;

const vec3 LAMP_COLOUR = vec3(1.0, 0.965, 0.905);

varying vec3 world;
varying vec3 out_;

vec2 to_house(vec2 p) {
	return vec2(home.z * p.x - home.w * p.y, home.w * p.x + home.z * p.y);
}

vec4 light_at(vec2 p) {
	vec2 at = clamp((p - chart_place.xy) * chart_place.zw, vec2(0.0), vec2(1.0));
	float rows = float(textureSize(chart, 0).y), parts = max(floor(rows * 0.2 * chart_place.w + 0.5), 1.0);  // see chart_parts() in indoors.gdshader
	return textureLod(chart, vec2(at.x, min(at.y, 1.0 - 0.5 * parts / rows) / parts), 0.0);
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	out_ = mat3(MODEL_MATRIX) * NORMAL;
}

void fragment() {
	vec3 eye = normalize(world - CAMERA_POSITION_WORLD), n = normalize(out_), back = reflect(eye, n);
	vec3 p = vec3(to_house(world.xz - home.xy), world.y - base).xzy, r = vec3(to_house(back.xz), back.y).xzy;
	float share = min(2.0 * (0.04 + 0.96 * pow(1.0 - clamp(-dot(eye, n), 0.0, 1.0), 5.0)), 0.9);  // off both of its faces
	vec3 room = vec3(0.0);
	for (int k = 0; k < 3; k++) {  // furniture and walls at some distance behind you
		vec4 here = light_at(p.xz + r.xz * (1.0 + 2.2 * float(k)));
		float day = here.r * here.r * 0.6;
		room += (skylight * day / (1.0 + 1.5 * day) * 0.6 + LAMP_COLOUR * lamplight * here.g * 1.5) * 0.45 / 3.0;
	}
	float up = max(ceiling - p.y, 0.3) / max(r.y, 0.02);
	room += LAMP_COLOUR * lamplight * 9.0 * light_at(p.xz + r.xz * up).a * step(up, 30.0) * step(0.02, r.y);
	ALBEDO = room * share;
}
