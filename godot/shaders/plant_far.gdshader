shader_type spatial;
render_mode cull_disabled;
// Distant trees. One mesh holds many squares; each square finds its tree in the list of the tile
// and shows a picture taken from about the same side.

#include "shade.gdshaderinc"

global uniform vec3 viewer;
global uniform vec3 sunward;
global uniform vec3 open_light;  // of sun and sky on open ground
global uniform vec3 skylight;
uniform sampler2D trees : filter_nearest, repeat_disable;  // three pixels per tree, see planting.py
uniform sampler2DArray pictures : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2DArray shapes : filter_linear_mipmap, repeat_disable;
uniform vec3 frames[96];  // per look: side of the picture and height of its middle at usual height, usual height
uniform vec3 season = vec3(0.0, 1.0, 0.0);  // as in plant.gdshader
uniform vec4 autumn[48];  // by kind
uniform vec3 corner;  // of the tile, y is its lowest tree
uniform float from = 120.0;
uniform float until = 3000.0;
uniform float casts = 45.0;  // from here it throws the shadow, also that of the grown trees up to `from`
uniform float soft = 7.0;

const float SIDES = 8.0;
const float RISES = 3.0;

varying flat vec3 tint;
varying flat float look;
varying flat vec2 cell;
varying flat vec2 gone;
varying flat float crown;
varying flat mat3 turned;
varying flat float crowd;  // 0 for a tree that stands alone, 1 deep in a wood
varying flat float tall;
varying float rise;  // height above the foot
varying flat float off;
varying flat vec4 autumnal;  // colour of autumn, and how much of the crown is bare

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

uvec4 texel(int i) {
	int width = textureSize(trees, 0).x;
	return uvec4(texelFetch(trees, ivec2(i % width, i / width), 0) * 255.0 + 0.5);
}

void vertex() {
	int number = VERTEX_ID / 4;
	// Which trees this mesh shows stands in its place, see trees.gd.
	int first = int(MODEL_MATRIX[3].x), amount = int(MODEL_MATRIX[3].z);
	vec2 at = UV - 0.5;
	gone = vec2(1.0);
	VERTEX = vec3(0.0, -1e5, 0.0);
	if (number < amount) {
		int i = (first + number) * 3;
		uvec4 a = texel(i), b = texel(i + 1), c = texel(i + 2);
		vec3 foot = corner + vec3(float(a.x + a.y * 256u) / 64.0, float(b.x + b.y * 256u) / 16.0, float(a.z + a.w * 256u) / 64.0);
		look = float(b.z);
		float share = float(b.w) / 255.0;
		vec3 frame = frames[int(b.z)];
		tall = share * share * 60.0;
		crowd = float(c.w) / 255.0;
		float scale = tall / frame.z;
		float yaw = float(c.x) / 256.0 * TAU;
		float away = distance(foot, viewer);
		off = away;
		gone = vec2(1.0 - smoothstep(from - soft, from - 0.4 * soft, away), smoothstep(until * 0.85, until, away));
		if (IN_SHADOW_PASS) {
			gone.x = 1.0 - smoothstep(casts - 5.0, casts, away);
		}
		vec3 middle = foot + vec3(0.0, frame.y * scale, 0.0);
		// In the shadow pass the eye is the sun, which has a direction but no place.
		vec3 back = PROJECTION_MATRIX[3][3] > 0.5 ? INV_VIEW_MATRIX[2].xyz : normalize(CAMERA_POSITION_WORLD - middle);
		float tip = clamp(degrees(asin(clamp(back.y, -1.0, 1.0))), 0.0, 90.0);
		float row = tip < 16.0 ? 0.0 : tip < 46.0 ? 1.0 : 2.0;
		float turn = atan(back.x, back.z) - yaw;
		float column = mod(round(turn / TAU * SIDES), SIDES);
		cell = vec2(column, row);
		crown = frame.x * scale * 0.5;
		vec3 right = normalize(cross(vec3(0.0, 1.0, 0.001), back));
		vec3 up = cross(back, right);
		turned = mat3(right, up, back);
		// Trees within a wood are shaded by their neighbours anyway, so far off only its edge and single trees throw shadows.
		bool idle = IN_SHADOW_PASS && away > 260.0 && crowd > 0.75;
		if (max(gone.x, gone.y) < 0.999 && !idle) {
			float wide = (0.86 + 0.28 * float((c.x * 37u) % 256u) / 255.0) * (1.0 + 0.14 * crowd);
			VERTEX = middle + (right * at.x * wide - up * at.y) * frame.x * scale;
			rise = VERTEX.y - foot.y;
			if (IN_SHADOW_PASS) {  // Behind a grown tree and not through its middle. Moved along the rays, the shadow on the ground stays where it is.
				VERTEX -= sunward * min(crown * 0.7, 3.0);
			}
		}
		autumnal = vec4(1.0, 1.0, 1.0, 0.0);
		if (autumn[int(b.z) / 2].a > 0.5) {
			float own = hash(vec2(float(c.x), float(c.y))) - 0.5;
			autumnal.rgb = mix(vec3(1.0), autumn[int(b.z) / 2].rgb, clamp(season.x * 1.5 - 0.25 + 0.8 * own, 0.0, 1.0) * min(season.x * 9.0, 1.0));
			autumnal.rgb = mix(autumnal.rgb, vec3(1.35, 1.2, 0.8), season.z);
			autumnal.a = 1.0 - clamp(season.y + 2.8 * own * season.y * (1.0 - season.y), 0.0, 1.0);
		}
		float hue = float(c.y) / 255.0 - 0.5;
		tint = vec3(0.61 + hue * 0.46, 0.68 + hue * 0.10, 0.92 - hue * 0.28) * exp2((float(c.z) / 255.0 - 0.5) * 1.3) * 0.7;
	}
	MODELVIEW_MATRIX = VIEW_MATRIX;
	MODELVIEW_NORMAL_MATRIX = mat3(VIEW_MATRIX);
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	float grain = hash(floor(UV * 40.0) + look + turned[2].xz);
	if (grain < gone.y || grain > 1.0 - gone.x) {
		discard;
	}
	// Stay off the border of the frame, where the neighbour would shine in.
	vec2 uv = (cell + clamp(UV, 0.02, 0.98)) / vec2(SIDES, RISES);
	vec4 seen = texture(pictures, vec3(uv, look));
	vec4 shape = texture(shapes, vec3(uv, look));
	vec2 size = vec2(textureSize(pictures, 0).xy);
	vec2 dx = dFdx(uv * size), dy = dFdy(uv * size);
	float level = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
	// Leaves at the rim are smaller than a pixel. A dice for each spot decides whether one is there, as in plant.gdshader.
	vec2 spot = floor(uv * size / exp2(floor(level))) + look;
	float dice = hash(spot);
	float height = rise / max(tall, 0.5);
	ALPHA = height + 0.22 * dice < 0.62 * crowd && tall > 7.0 ? 0.0 : clamp((seen.a * (1.0 + level * 0.18) * (1.0 - 0.45 * autumnal.a) - mix(0.42, 0.18 + 0.60 * dice, smoothstep(-1.0, 1.0, level))) / max(fwidth(seen.a), 0.1) + 0.5, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	float shade = clamp(shape.a / max(seen.a, 0.05), 0.0, 1.0);
	// Between the crowns of a wood it is dark. Where no shadows reach any more, neighbours stand in the way of a low sun as well.
	shade = min(shade, mix(1.0, 0.1 + 0.9 * smoothstep(0.3, 0.95, height), crowd));
	float lit = 0.92 - 0.42 * sunward.y / max(length(sunward.xz), 0.1);
	lit = mix(1.0, 0.15 + 0.85 * smoothstep(lit - 0.15, lit + 0.2, height), crowd * smoothstep(400.0, 650.0, off));
	vec3 colour = mix(seen.rgb / max(seen.a, 0.05) * tint * autumnal.rgb, vec3(0.082, 0.070, 0.060), autumnal.a);
	// The picture only knows the mean of leaves in the light and in the shade, from afar the mean of whole twigs.
	colour *= mix(0.62 + 0.76 * dice, 0.75 + 0.5 * dice, smoothstep(0.5, 3.0, level));
	// Seen from afar a crown is a heap of bright boughs with dark gaps between them, and the sun does not reach into those either.
	colour *= mix(0.25, 1.85, smoothstep(0.25, 0.95, shade));
	ALBEDO = colour * lit;
	vec3 n = turned * normalize(shape.rgb / max(seen.a, 0.05) * 2.0 - 1.0);
	n = normalize(n + vec3(dice, hash(spot + 3.7), hash(spot + 9.1)) - 0.5);  // twigs point every way
	AO = min(shade, sky_share((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, 2.0 * n));
	AO_LIGHT_AFFECT = 0.85;
	BACKLIGHT = vec3(0.85, 1.0, 0.42) * 0.55 * (1.0 - autumnal.a);
	EMISSION = colour * (open_light * vec3(0.028, 0.035, 0.018) * mix(1.0, 0.45, crowd) + BACKLIGHT * skylight * AO * (0.3 - 0.3 * n.y));
	ROUGHNESS = 0.75;
	SPECULAR = 0.25 * AO;
	n = mat3(VIEW_MATRIX) * n;
	NORMAL = normalize(n + VIEW * max(0.0, 0.45 - dot(n, VIEW)));
	// A picture has no depth, so its own shadow would cut it in two. What other trees cast still falls on it.
	LIGHT_VERTEX = VERTEX + (VIEW_MATRIX * vec4(sunward, 0.0)).xyz * crown;
}
