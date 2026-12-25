shader_type spatial;
render_mode cull_disabled, depth_draw_never, shadows_disabled;
// Wire fences and nets: one flat sheet that is drawn as threads. UV holds metres, COLOR the reflectance of the thread.
#include "shade.gdshaderinc"
#include "air.gdshaderinc"

const float MESH = 0.052, THREAD = 0.0042;  // metres between the threads and their thickness

varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 at = vec2(UV.x + UV.y, UV.x - UV.y) / (MESH * sqrt(2.0));
	vec2 width = max(fwidth(at), vec2(1e-4));
	// How much of the pixel the threads cover, exact at any distance, so that nothing flickers.
	const float MANY = MESH / THREAD;
	vec2 a = at + 0.5 * width, b = at - 0.5 * width;
	vec2 share = (floor(a) + min(fract(a) * MANY, vec2(1.0)) - floor(b) - min(fract(b) * MANY, vec2(1.0))) / (MANY * width);
	ALPHA = 1.0 - (1.0 - clamp(share.x, 0.0, 1.0)) * (1.0 - clamp(share.y, 0.0, 1.0));
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.6;
	float sky_seen = sky_share(world, vec3(0.0));
	AO = sky_seen;
	SPECULAR = 0.3 * sky_seen;
	FOG = air_fog(CAMERA_POSITION_WORLD, world);
}
