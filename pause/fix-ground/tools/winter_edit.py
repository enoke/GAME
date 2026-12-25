"""winter_edit.py ROOT: lawns turn olive and wear straw in patches in the cold months. Comes after bare_edit.py; needs the global shader parameter "winter" (0 in summer, 1 in January), which fix-plants brings."""
import sys
from pathlib import Path
R = Path(sys.argv[1]) / 'godot'; p = R / 'shaders/ground_look.gdshaderinc'; s = p.read_bytes().decode()
assert 'winter={' in (R / 'project.godot').read_text('utf-8'), 'the parameter is not there yet'
pairs = (('	return grown * mix(vec3(1.0), mood, 0.5) * kind', '	return grown * mix(vec3(1.0), mood, 0.5) * mix(vec3(1.0), vec3(1.14, 0.97, 0.90), smoothstep(0.6, 1.0, winter)) * kind'),
         ('float land_bare(vec4 patches, vec4 fine, float sky) {\n', 'float land_bare(vec4 patches, vec4 fine, float sky) {\n	float cold = smoothstep(0.6, 1.0, winter) * smoothstep(0.25, 0.80, patches.g * 0.4 + patches.a * 0.3 + fine.b * 0.3);  // in winter it turns in patches\n'),
         ('smoothstep(0.60, 0.88, patches.g * 0.5 + fine.a * 0.5) * 0.5);\n', 'max(smoothstep(0.60, 0.88, patches.g * 0.5 + fine.a * 0.5) * 0.5, cold * 0.6));\n'))
if 'uniform float winter' in s: sys.exit('done before')
for a, b in pairs: assert s.count(a) == 1, a; s = s.replace(a, b)
i = s.index('// A lawn is cut everywhere alike'); s = s[:i] + 'global uniform float winter;  // 1 in January, 0 in July\n\n' + s[i:]
p.write_bytes(s.encode()); print('written')
