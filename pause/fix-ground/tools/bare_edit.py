# bare_edit.py ROOT : third round, lawns under trees are thin: half of what one sees there is thatch, soil and leaves (nc_71, nc_76)
import sys
R = sys.argv[1] + '/godot/shaders/'
def edit(name, pairs):
    t = open(R + name, encoding='utf-8', newline='').read()
    for old, new in pairs:
        if new in t: continue
        assert t.count(old) == 1, (name, t.count(old), old[:80]); t = t.replace(old, new); print(name, 'written')
    open(R + name, 'w', encoding='utf-8', newline='').write(t)
edit('ground_look.gdshaderinc', [
 ("	return max(smoothstep(0.58, 0.16, sky + (fine.r - 0.5) * 0.40) * 0.9, smoothstep(0.60, 0.88, patches.g * 0.5 + fine.a * 0.5) * 0.5);\n}\n",
  "	return max(smoothstep(0.76, 0.20, sky + (fine.r - 0.5) * 0.40) * 0.9, smoothstep(0.60, 0.88, patches.g * 0.5 + fine.a * 0.5) * 0.5);\n}\n\n"
  "const vec3 STRAW = vec3(0.112, 0.092, 0.064);  // dead grass\n\n"
  "// Grass starves clump by clump. Green islands a hand wide are left between the straw. bare: see land_bare(), close: see land_close(). Returns the share of straw.\n"
  "float land_straw(float bare, vec4 close) {\n	return smoothstep(-0.12, 0.12, bare * 1.1 - 0.12 - close.a * 0.7 - close.r * 0.3);\n}\n"),
])
edit('ground.gdshader', [
 ("	float bare = land_bare(patches, fine, sky_seen) * share[lawn];\n	share[lawn] -= bare * 0.95;\n	share[soil] += bare * 0.65;\n	share[litter] += bare * 0.30 * smoothstep(0.75, 0.40, sky_seen);\n",
  "	vec4 close = vec4(0.5);\n	float straw = 0.0;\n	if (share[lawn] > 0.0) {\n		close = textureGrad(land_fields, land_close(spot.xz), land_close(grad_x.xz), land_close(grad_y.xz));\n"
  "		float bare = land_bare(patches, fine, sky_seen);\n		straw = land_straw(bare, close);\n		bare *= straw * share[lawn];\n		share[lawn] -= bare * 0.62;\n		share[soil] += bare * 0.42;\n		share[litter] += bare * 0.20 * smoothstep(0.75, 0.40, sky_seen);\n	}\n"),
 ("	Layer land = material(first, seen, grad_x, grad_y, face, patches.b, patches, foot);\n",
  "	Layer land = material(first, seen, grad_x, grad_y, face, patches.b, patches, foot);\n	float earth = float(first == soil);\n"),
 ("		alive = mix(paint[first].a, paint[second].a, cover);\n",
  "		alive = mix(paint[first].a, paint[second].a, cover);\n		earth = mix(earth, float(second == soil), cover);\n"),
 ("land_even(mood, patches, fine, textureGrad(land_fields, land_close(spot.xz), land_close(grad_x.xz), land_close(grad_y.xz)))", "land_even(mood, patches, fine, close)"),
 ("	colour *= mix(vec3(1.0), tuft * land_alpine(spot.y, bamboo_from), alive);\n",
  "	vec3 dead = STRAW * dot(land.colour.rgb, vec3(0.3333)) / max(dot(paint[first].rgb, vec3(0.3333)), 1e-3) * (0.75 + 0.5 * close.g);\n"
  "	colour *= mix(vec3(1.0), tuft * land_alpine(spot.y, bamboo_from), alive);\n"
  "	colour = mix(colour, dead, straw * smoothstep(0.0, 0.3, alive) * step(0.01, mown));\n"),
 ("smoothstep(0.15, 0.70, 1.0 - sky_seen) * alive * (0.10 + 0.55", "smoothstep(0.15, 0.70, 1.0 - sky_seen) * max(alive, earth * 0.6) * (0.10 + 0.55"),
])
for name in ('grass.gdshader', 'turf.gdshader'):
    edit(name, [
 ("	return 1.0 - land_bare(textureLod(land_fields, spot / 41.0, 0.0), textureLod(land_fields, spot / 9.0, 0.0), sky);",
  "	float bare = land_bare(textureLod(land_fields, spot / 41.0, 0.0), textureLod(land_fields, spot / 9.0, 0.0), sky);\n	return 1.0 - 0.95 * land_straw(bare, textureLod(land_fields, land_close(spot), 0.0));")])
