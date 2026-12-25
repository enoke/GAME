// Leaves of a glass door: what of a pane is frame, handle, paper, and what is stuck to its glass. For gate.gdshader and surface.gdshader.

float under_bar(float away, float half_width, float pixel) {  // share of a pixel under a bar
	return clamp((min(away + pixel * 0.5, half_width) - max(away - pixel * 0.5, -half_width)) / pixel, 0.0, 1.0);
}

struct Leaf {
	float frame;  // aluminium
	float steel;  // the handle
	vec4 stuck;  // colour of what is on the glass, and how much of it that covers
};

// at: metres from the middle of the foot of one leaf, size: its width and height, pixel: metres in one pixel, number: 0 to 1, side: 1 where the next leaf to the right opens the other way, -1 to the left, 0 for a leaf without a handle
Leaf glass_leaf(vec2 at, vec2 size, vec2 pixel, float number, float side) {
	Leaf leaf;
	float half_width = size.x * 0.5, bar = size.y > 2.5 ? 2.2 : 9.0;  // tall doors have a fixed light above
	leaf.frame = max(under_bar(half_width - abs(at.x), 0.045, pixel.x), max(under_bar(at.y, 0.11, pixel.y), under_bar(size.y - at.y, 0.07, pixel.y)));
	leaf.frame = max(leaf.frame, under_bar(at.y - bar, 0.035, pixel.y));
	float low = step(at.y, min(bar, size.y) - 0.04);
	leaf.steel = abs(side) * under_bar(at.x - side * (half_width - 0.12), 0.014, pixel.x) * under_bar(at.y - 1.15, 0.35, pixel.y) * step(0.7, size.x);
	// Rows of white dots keep people from running into the glass, and there is always a notice on some leaf.
	float dots = under_bar(abs(at.y - 1.2) - 0.10, 0.02, pixel.y) * mix(under_bar((fract(at.x / 0.09) - 0.5) * 0.09, 0.02, min(pixel.x, 0.045)), 0.44, smoothstep(0.02, 0.045, pixel.x));
	vec2 sheet = at - vec2((fract(number * 17.0) - 0.5) * (size.x - 0.5), 1.50 + 0.12 * fract(number * 5.0));
	float paper = under_bar(sheet.x, 0.105, pixel.x) * under_bar(sheet.y, 0.1485, pixel.y) * step(number, 0.38);
	float lines = step(0.45, fract(sheet.y / 0.022)) * step(abs(sheet.x), 0.08) * step(abs(sheet.y + 0.02), 0.10) * smoothstep(0.02, 0.006, pixel.y);
	vec3 ink = mix(vec3(0.62, 0.61, 0.57), fract(number * 71.0) < 0.3 ? vec3(0.36, 0.05, 0.04) : vec3(0.10), max(lines * 0.7, 0.8 * under_bar(sheet.y - 0.115, 0.016, pixel.y) * step(abs(sheet.x), 0.07)));
	leaf.stuck = vec4(mix(vec3(0.55), ink, paper), max(paper, dots * 0.7)) * vec4(1.0, 1.0, 1.0, low * (1.0 - leaf.frame));
	return leaf;
}
