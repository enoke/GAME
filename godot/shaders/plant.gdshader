shader_type spatial;
render_mode cull_disabled;
// Trees up close. Bark and leaves share one mesh: COLOR holds layer/64, how much sky is seen from there, swing, and 1 for leaves.

#include "shade.gdshaderinc"

global uniform vec3 viewer;
global uniform vec3 sunward;
global uniform vec3 open_light;  // of sun and sky on open ground
global uniform vec3 skylight;
global uniform vec3 wind;  // x and z push, y is the strength of gusts
uniform sampler2DArray leaves : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2DArray forms : filter_linear_mipmap, repeat_disable;  // red, green: where the leaf faces on the picture, blue: light that gets through, alpha: gloss
uniform sampler2DArray bark : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray crust : filter_linear_mipmap, repeat_enable;  // red, green: direction, blue: hollows
uniform vec2 span = vec2(-1.0, 60.0);  // shown from this distance to that distance
uniform float casts = 45.0;  // up to here it throws shadows
uniform vec2 soft = vec2(7.0);  // over this distance one model takes over from the other, at the near and at the far end
uniform bool fine = true;  // false for the simplest model, whose leaves are too small to be told apart

uniform vec3 season = vec3(0.0, 1.0, 0.0);  // how far leaves have turned, how many are left, how many are new
uniform vec4 autumn[64];  // by picture: their colour then against the green, 1 for those that fall
uniform float bare = 43.0;  // picture of a twig in winter, the one of a bough follows
const float IVY = 9.0;  // the picture of leaves that serves for it

varying vec2 gone;  // share that is not there yet, and share that is gone already
varying flat vec3 tint;
varying flat float own;  // a number for each tree
varying flat float crowd;  // 0 for a tree that stands alone, 1 deep in a wood
varying float rise;  // height above the foot
varying float level;  // the same against the height of the tree
varying flat float perch;  // the same for a whole twig: all triangles of a card begin at one corner
varying flat float tall;

float speckle(vec2 p) {
	return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715))));
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p), f = smoothstep(0.0, 1.0, fract(p));
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + 1.0), f.x), f.y);
}

void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	float away = distance(foot, viewer);
	// Both are there for the middle fifth of the way, or the tree would be thin in between.
	gone = vec2(1.0 - smoothstep(span.x - soft.x, span.x - 0.4 * soft.x, away), smoothstep(span.y - 0.6 * soft.y, span.y, away));
	if (IN_SHADOW_PASS) {  // a model of its own throws the shadows of all the others
		gone = vec2(0.0, smoothstep(casts - 5.0, casts, away));
	}
	rise = VERTEX.y * length(MODEL_MATRIX[1].xyz);
	tint = INSTANCE_CUSTOM.rgb;
	own = hash(vec2(tint.r * 91.0, tint.g * 57.0));
	crowd = floor(INSTANCE_CUSTOM.a) / 31.0;
	tall = max(fract(INSTANCE_CUSTOM.a) * 64.0, 0.5);
	level = rise / tall;
	perch = level;
	if (max(gone.x, gone.y) > 0.999) {
		VERTEX = vec3(0.0, -1e4, 0.0);
	} else {
		float sway = COLOR.b;
		vec3 at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		float slow = sin(TIME * 0.9 + foot.x * 0.11 + foot.z * 0.07) + 0.5 * sin(TIME * 1.7 + foot.x * 0.31);
		float limb = sin(TIME * 1.9 + at.x * 0.9 + at.z * 0.7 + at.y * 0.4);
		vec3 push = vec3(wind.x, 0.0, wind.z) * ((0.6 + 0.4 * slow) * 0.010 * max(rise, 0.0) + 0.035 * limb * wind.y) * sway;
		if (COLOR.a > 0.5) {  // twigs tremble, each in its own time
			push += NORMAL * sin(TIME * 5.3 + dot(at, vec3(3.1, 2.3, 4.7))) * sway * 0.012 * wind.y;
		}
		if (IN_SHADOW_PASS) {  // Sunlight reaches a little way into a crown. Moved along its rays, the shadow on the ground stays where it is.
			push -= sunward * min(0.09 * tall, 1.2);
		}
		VERTEX += (transpose(mat3(MODEL_MATRIX)) * push) / max(dot(MODEL_MATRIX[1].xyz, MODEL_MATRIX[1].xyz), 1e-4);
	}
}

void fragment() {
	float layer = round(COLOR.r * 64.0);
	bool leafy = COLOR.a > 0.5;
	// Twigs come and go as a whole, each at its own time. Single dots of leaves would look like dust in the air.
	float grain = leafy ? hash(vec2(floor(COLOR.b * 255.0 + 0.5), layer)) : speckle(FRAGCOORD.xy);
	if (grain < gone.y || grain > 1.0 - gone.x) {
		discard;
	}
	// The normals describe the crown and not the single card, so they must not flip with the side one sees.
	vec3 crown = normalize(FRONT_FACING ? NORMAL : -NORMAL);
	// Directions of the picture on this face
	vec3 px = dFdx(VERTEX), py = dFdy(VERTEX);
	vec2 ux = dFdx(UV), uy = dFdy(UV);
	float turn = ux.x * uy.y - uy.x * ux.y;
	vec3 across = (px * uy.y - py * ux.y) * sign(turn), down = (py * ux.x - px * uy.x) * sign(turn);
	across = normalize(across + 1e-9);
	down = normalize(down + 1e-9);
	float seen = COLOR.g;
	// Neighbours take the light from the lower part of a crown. The map from above knows them too, but does not reach far, and it knows this
	// tree itself, so the darkest of the three counts.
	seen = min(seen, mix(1.0, 0.22 + 0.78 * smoothstep(0.3, 0.95, level), crowd));
	seen = min(seen, sky_share((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, 2.0 * (INV_VIEW_MATRIX * vec4(crown, 0.0)).xyz));  // in front of the crown
	if (leafy) {
		vec4 turned = autumn[int(layer)];
		bool wood = false;
		if (turned.a > 0.5) {  // not every tree of a kind on the same day, and twig by twig
			turned.a = clamp(season.x * 1.5 - 0.25 + 0.8 * (own - 0.5), 0.0, 1.0) * min(season.x * 9.0, 1.0);
			wood = hash(vec2(COLOR.b * 3.1, layer + 5.0)) > season.y + 1.4 * (own - 0.5) * season.y * (1.0 - season.y) * 2.0;
			layer = wood ? bare + float(layer > 22.5) : layer;
		}
		// Where leaves are smaller than pixels, the picture only knows what share of a spot they cover. Each spot then decides by a dice
		// whether it is leaf or gap, so that a twig stays a loose thing and does not turn into a plate.
		// How small follows from the room a pixel takes on the picture and not from its longer side, or slanting twigs would be smeared to strokes.
		vec2 size = vec2(textureSize(leaves, 0).xy);
		float small = max(0.0, 0.5 * log2(abs(turn) * size.x * size.y + 1e-6));
		vec4 leaf = textureLod(leaves, vec3(UV, layer), small - 0.6);
		float dice = hash(floor(UV * size / exp2(floor(small))) + layer * 7.0);
		if (IN_SHADOW_PASS) {
			if (noise(UV * 13.0 + COLOR.gb * 200.0) < 0.3) {  // small spots of light between the leaves
				discard;
			}
		} else if (abs(dot(normalize(cross(across, down)), VIEW)) < 0.20 + 0.34 * (small > 0.5 ? noise(UV * 7.0 + COLOR.b * 200.0) : hash(vec2(COLOR.b, layer)))) {
			discard;  // a picture seen from its edge would be a blade and not a twig. It goes in handfuls of leaves and close up as a whole: single dots would hang in the air like dust
		}
		// In a wood the lower branches die for want of light, so one looks far between the trunks. Twigs die as a whole: thinned leaf by leaf
		// they would hang in the air like dust.
		if (perch + 0.22 * hash(vec2(COLOR.b, layer)) < 0.62 * crowd && tall > 7.0) {
			discard;
		}
		float need = mix(0.45, 0.12 + 0.76 * dice, smoothstep(0.6, 2.4, small));
		ALPHA = clamp((leaf.a - need) / max(fwidth(leaf.a), 0.08) + 0.5, 0.0, 1.0);
		ALPHA_SCISSOR_THRESHOLD = 0.5;
		vec4 form = vec4(0.5, 0.5, 0.75, 0.4);
		vec3 face = crown;
		if (fine) {
			form = textureLod(forms, vec3(UV, layer), small);
			vec3 front = normalize(cross(across, down));
			front *= sign(dot(front, VIEW) + 1e-6);
			vec2 lean = form.xy * 2.0 - 1.0;
			face = across * lean.x - down * lean.y + front * sqrt(max(1.0 - dot(lean, lean), 0.05));
			// Every leaf catches the light in its own way, the further off the less it can be told.
			face = normalize(mix(crown, normalize(face), 0.68 * smoothstep(7.0, 2.5, small)));
		}
		// A crown is round, but nobody sees a leaf from behind its own edge: glancing leaves would shine like water.
		NORMAL = normalize(face + VIEW * max(0.0, 0.45 - dot(face, VIEW)));
		ALBEDO = leaf.rgb * (wood ? vec3(0.8) : tint * mix(mix(vec3(1.0), turned.rgb, turned.a), vec3(1.35, 1.2, 0.8), season.z * float(turned.r > 1.01)));
		ALBEDO *= mix(0.92, 1.32, smoothstep(0.55, 1.0, COLOR.g));
		if (!fine) {  // no shadows of single twigs any more: the gaps between the boughs are dark by themselves, as in plant_far.gdshader
			ALBEDO *= mix(0.6, 1.25, smoothstep(0.2, 0.9, COLOR.g));
		}
		// Here and there a bough has put out young leaves, pale and a little yellow.
		float young = hash(vec2(floor(COLOR.b * 255.0 + 0.5), tint.r * 91.0));
		ALBEDO *= mix(vec3(1.0), vec3(1.55, 1.40, 1.15), smoothstep(0.90, 0.97, young) * smoothstep(0.4, 0.9, COLOR.g) * (fine ? 1.0 : 0.5));
		// Light that passes through a leaf is as strong as what it throws back, and yellower. The engine multiplies it with ALBEDO.
		BACKLIGHT = wood ? vec3(0.0) : vec3(0.85, 1.0, 0.42) * form.b;
		ROUGHNESS = mix(0.76, 0.42, form.a) + 0.045 * min(small, 4.0);
		SPECULAR = (fine ? 0.36 : 0.2) * seen * seen;  // leaves shine one by one, a whole bough does not
	} else {
		vec3 relief = texture(crust, vec3(UV, layer)).rgb;
		vec2 lean = relief.xy * 2.0 - 1.0;
		NORMAL = normalize(crown * 0.9 + across * lean.x - down * lean.y);
		vec3 wood = texture(bark, vec3(UV, layer)).rgb;
		// Moss on the damp foot, lichen in patches higher up. Trunks in a wood have more of both.
		float patches = noise(UV * vec2(3.0, 2.0) + layer) * 0.65 + noise(UV * 11.0) * 0.35;
		float moss = smoothstep(0.50, 0.72, patches + 0.35 * exp(-max(rise, 0.0) / 0.9) - 0.28 + 0.22 * crowd) * (1.0 - relief.b * 0.35);
		wood = mix(wood, vec3(0.040, 0.058, 0.016) * (0.7 + 0.6 * relief.b), moss * 0.75);
		wood = mix(wood, vec3(0.20, 0.21, 0.17), smoothstep(0.70, 0.86, noise(UV * 4.0 + 31.0)) * 0.16);
		// Ivy climbs one trunk in four of a wood, some metres high and with a ragged edge. Palms, birches and dead firs stay bare.
		float climb = fine && crowd > 0.3 && tall > 7.0 && layer < 8.0 && layer != 2.0 ? (own - 0.75) * 26.0 - rise : -1.0;
		if (climb > 3.0 * noise(UV * vec2(4.0, 1.5) + own * 90.0) - 0.5) {
			for (float i = 0.0; i < 3.0; i++) {  // three layers of leaves, each in the shadow of the next
				vec4 leaf = textureGrad(leaves, vec3(fract(UV * 2.0 + own + vec2(0.37, 0.53) * i), IVY), ux * 2.0, uy * 2.0);
				float there = smoothstep(0.3, 0.6, leaf.a);
				wood = mix(wood * 0.7, leaf.rgb * vec3(0.85, 0.95, 0.80), there);
				relief.b = mix(relief.b, 0.66 + 0.17 * i, there);
			}
		}
		// In the shade of a wood trunks are dark with algae, and at the foot the earth takes half of the light.
		wood *= mix(vec3(1.0), vec3(0.58, 0.64, 0.52), crowd);
		ALBEDO = wood;
		seen *= relief.b * mix(0.5, 1.0, smoothstep(0.0, 0.6, rise));
		ROUGHNESS = 0.92;
		SPECULAR = 0.3 * seen;
		EMISSION = wood * open_light * (vec3(0.02, 0.022, 0.016) + vec3(1.05, 1.0, 0.75) * ground_share((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, (INV_VIEW_MATRIX * vec4(crown, 0.0)).xyz));
	}
	if (leafy) {  // Leaves around throw light into every shadow, and the sky sends some through a leaf from behind. Seen from below, that is most of its light.
		EMISSION = ALBEDO * open_light * vec3(0.028, 0.035, 0.018) * mix(1.0, 0.45, crowd);
		EMISSION += ALBEDO * BACKLIGHT * skylight * seen * (0.3 - 0.3 * (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y);
	}
	AO = seen;
	AO_LIGHT_AFFECT = 0.0;
}
