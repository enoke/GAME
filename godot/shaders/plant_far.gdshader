shader_type spatial;
render_mode cull_disabled;
// Distant trees. One mesh holds many squares; each square finds its tree in the list of the tile
// and shows a picture taken from about the same side.

global uniform vec3 viewer;
global uniform vec3 sunward;
uniform sampler2D trees : filter_nearest, repeat_disable;  // three pixels per tree, see planting.py
uniform sampler2DArray pictures : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2DArray shapes : filter_linear_mipmap, repeat_disable;
uniform vec3 frames[64];  // per look: side of the picture and height of its middle at usual height, usual height
uniform vec3 corner;  // of the tile, y is its lowest tree
uniform float from = 120.0;
uniform float until = 3000.0;
uniform float soft = 7.0;
instance uniform int first = 0;
instance uniform int amount = 0;

const float SIDES = 8.0;
const float RISES = 3.0;

varying flat vec3 tint;
varying flat float look;
varying flat vec2 cell;
varying flat vec2 gone;
varying flat float crown;
varying flat mat3 turned;

float speckle(vec2 p) {
	return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715))));
}

uvec4 texel(int i) {
	int width = textureSize(trees, 0).x;
	return uvec4(texelFetch(trees, ivec2(i % width, i / width), 0) * 255.0 + 0.5);
}

void vertex() {
	int number = VERTEX_ID / 4;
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
		float scale = share * share * 60.0 / frame.z;
		float yaw = float(c.x) / 256.0 * TAU;
		float away = distance(foot, viewer);
		gone = vec2(1.0 - smoothstep(from - soft, from, away), smoothstep(until * 0.85, until, away));
		vec3 middle = foot + vec3(0.0, frame.y * scale, 0.0);
		// In the shadow pass the eye is the sun, which has a direction but no place.
		vec3 back = PROJECTION_MATRIX[3][3] > 0.5 ? INV_VIEW_MATRIX[2].xyz : normalize(CAMERA_POSITION_WORLD - middle);
		float rise = clamp(degrees(asin(clamp(back.y, -1.0, 1.0))), 0.0, 90.0);
		float row = rise < 16.0 ? 0.0 : rise < 46.0 ? 1.0 : 2.0;
		float turn = atan(back.x, back.z) - yaw;
		float column = mod(round(turn / TAU * SIDES), SIDES);
		cell = vec2(column, row);
		crown = frame.x * scale * 0.5;
		vec3 right = normalize(cross(vec3(0.0, 1.0, 0.001), back));
		vec3 up = cross(back, right);
		turned = mat3(right, up, back);
		if (max(gone.x, gone.y) < 0.999) {
			VERTEX = middle + (right * at.x - up * at.y) * frame.x * scale;
		}
		float shift = float(c.y) / 255.0 - 0.5;
		tint = vec3(1.0 + shift * 0.42, 1.0 + shift * 0.2, 1.0 - shift * 0.1) * (0.82 + 0.36 * float(c.z) / 255.0);
	}
	MODELVIEW_MATRIX = VIEW_MATRIX;
	MODELVIEW_NORMAL_MATRIX = mat3(VIEW_MATRIX);
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	float grain = speckle(FRAGCOORD.xy);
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
	ALPHA = clamp((seen.a * (1.0 + level * 0.35) - 0.40) / max(fwidth(seen.a), 0.1) + 0.5, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	float shade = clamp(shape.a / max(seen.a, 0.05), 0.0, 1.0);
	vec3 colour = seen.rgb / max(seen.a, 0.05) * tint;
	ALBEDO = colour * mix(0.45, 1.0, shade);
	AO = shade;
	AO_LIGHT_AFFECT = 0.35;
	BACKLIGHT = colour * vec3(0.85, 1.0, 0.45) * 0.33;
	ROUGHNESS = 0.8;
	SPECULAR = 0.12;
	vec3 n = shape.rgb / max(seen.a, 0.05) * 2.0 - 1.0;
	NORMAL = normalize(mat3(VIEW_MATRIX) * (turned * normalize(n)));
	// A picture has no depth, so its own shadow would cut it in two. What other trees cast still falls on it.
	LIGHT_VERTEX = VERTEX + (VIEW_MATRIX * vec4(sunward, 0.0)).xyz * crown;
}
