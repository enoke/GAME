"""turf_edit.py [write]: tufts that fan out and whose foot is no straight line, for cards seen from above (skogafoss looked like rows of combs)."""
from pathlib import Path; import sys
P = Path('C:/Users/enoke/Desktop/Program/GAME/godot/shaders/turf.gdshader'); s = P.read_text('utf-8')
def rep(a, b):
    global s; assert s.count(a) == 1, a; s = s.replace(a, b)
rep("varying flat vec2 extent;  // of the card in metres\n", "varying flat vec2 extent;  // of the card in metres\nvarying flat float tuft;  // 1 for wild tufts that one looks down on: their feet stand in no line\n")
rep("\t\tat += across * VERTEX.x * wide;\n\t\tat.y -= dot(land.xz, across.xz) / max(land.y, 0.5) * VERTEX.x * wide;",
    "\t\ttuft = whole && layer != RICE ? (1.0 - mown) * smoothstep(0.10, 0.45, above) : 0.0;\n\t\tfloat fan = VERTEX.x * wide * mix(1.0, 0.62 + 0.76 * t, tuft);  // narrow at the foot, as a tuft is\n\t\tat += across * fan;\n\t\tat.y -= dot(land.xz, across.xz) / max(land.y, 0.5) * fan;")
rep("leaf.a *= smoothstep(0.0, 0.06, 1.0 - UV.y - 0.16 * noise(vec2(UV.x * 60.0, layer * 7.0)));",
    "leaf.a *= smoothstep(0.0, 0.06, 1.0 - UV.y - mix(0.16, 0.05, tuft) * noise(vec2(UV.x * 60.0, layer * 7.0)) - tuft * (0.42 * noise(vec2(beside * 2.5 + 9.0, streak)) + 0.22 * beside * beside));")
if sys.argv[1:] == ['write']: P.write_text(s, encoding='utf-8', newline='\n')
print('fits')
