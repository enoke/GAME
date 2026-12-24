// The skin of stones and of blocks of rock: the pictures that lie on the walls of the terrain, put on from three sides.

uniform highp sampler2DArray skins : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform highp sampler2DArray reliefs : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 wall;  // numbers of the pictures of rock, of its mate and of a cliff from the air; metres that a picture of rock covers
uniform float cushions = 0.0;  // how willingly plants grow on rock

struct Skin {
	vec4 colour;  // 0.30 on average, and height in alpha
	vec3 lean;  // which way the small faces look, as an offset of the normal in the world
	float open;  // 0 in a gap, 1 in the open
};

Skin rock_skin(float number, vec3 p, vec3 up) {
	vec3 w = pow(abs(up), vec3(6.0)), dx = dFdx(p), dy = dFdy(p);
	w /= w.x + w.y + w.z;
	Skin skin;
	skin.colour = vec4(0.0);
	skin.lean = vec3(0.0);
	skin.open = 0.0;
	for (int i = 0; i < 3; i++) {
		if (w[i] < 0.06) {
			continue;
		}
		vec3 uv = vec3(i == 0 ? p.z : p.x, i == 1 ? p.z : -p.y, number);
		vec2 du = vec2(i == 0 ? dx.z : dx.x, i == 1 ? dx.z : -dx.y), dv = vec2(i == 0 ? dy.z : dy.x, i == 1 ? dy.z : -dy.y);
		vec4 bump = textureGrad(reliefs, uv, du, dv);
		vec2 t = bump.xy * 2.0 - 1.0;
		skin.colour += textureGrad(skins, uv, du, dv) * w[i];
		skin.lean += (i == 0 ? vec3(0.0, t.y, t.x) : i == 1 ? vec3(t.x, 0.0, -t.y) : vec3(t.x, t.y, 0.0)) * w[i];
		skin.open += bump.b * w[i];
	}
	return skin;
}
