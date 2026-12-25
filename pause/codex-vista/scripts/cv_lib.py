from pathlib import Path
root=Path(__file__).parent
def edit(f,*pairs):
    old=t=(root/'basecv'/f).read_text("utf8")
    path=root/'next'/f
    for a,b in pairs:
        assert t.count(a)==1, a[:60]
        t=t.replace(a,b)
    assert path.read_text('utf8') in (old,t)
    if f.endswith('.py'): compile(t,f,'exec')
    path.write_text(t,'utf8',newline="\n")

edit('worldgen/indoors/places_library.py',
('import numpy as np','import numpy as np\nfrom shapely.geometry import Point, box'),
('''@piece(0.17, 0.17)
def downlight(p):
    p.round(0, 0, -0.012, 0, 0.085, WHITE, sides=10, top=False)
    p.round(0, 0, -0.008, 0, 0.066, (1.0, 0.86, 0.66), "lamp", sides=10, top=False, bottom=True)''','''@piece(0.25, 0.25)
def recessed_lamp(p):
    p.round(0, 0, -0.018, 0, 0.125, CREAM, "metal", sides=12, top=False, bottom=True)
    p.round(0, 0, -0.020, -0.018, 0.101, DARK, sides=12, top=False, bottom=True)
    p.round(0, 0, -0.022, -0.020, 0.086, (1.0, 0.83, 0.60), "lamp", sides=12, top=False, bottom=True)'''),
('"downlight"', '"recessed_lamp"'),
('    for a in (-16, -5.3, 5.3):','''    for a in (-15.8, 15.0):
        _arc(p, 1.56, 2.20, a, a + 0.8, 0.10, 0.70, HONEY, "timber", 1, sides="i")
    for a in (-16, -5.3, 5.3):'''),
('0.02, 0.05, DARK, "metal", sides="xXyYZ")','0, 0.05, DARK, "metal", sides="xXyYZ")'),
('    a = np.radians(turned)','''    # The curved sections touch one another. Reserve the whole circle before fitting any of them.
    footprint = Point(middle).buffer(RING + 0.16)
    if not p.shape.covers(footprint) or any(footprint.intersects(box(*bounds)) for _, bounds in p.doors):
        return F.library_desk(p)
    a = np.radians(turned)'''),
('    for k in [k for k, (item, *_) in enumerate(p.items) if item and item[0] == p.storey.house.spec.get("pillar", "column") and np.hypot(*(np.array(item[1:3]) - world(middle))) < RING + 0.5][::-1]:\n        del p.items[k]  # here the four posts carry the ceiling','''    column = p.storey.house.spec.get("pillar", "column")
    for k in reversed(range(len(p.items))):
        item, rect, _ = p.items[k]
        if item and item[0] == column and np.linalg.norm(np.array(item[1:3]) - world(middle)) < RING + 0.5:
            del p.items[k]  # here the four posts carry the ceiling
            for nearby in p.near.values():
                if rect in nearby:
                    nearby.remove(rect)'''),
('        put(words, sign * 3.0, -2.55 - 0.41, 180, z=0.72, loose=True)','''        height = min(1.92, low - 0.96)
        put(words, sign * 3.0, -2.55 - 0.40, 180, z=0.54, scale=(1, 1, height / 1.92), loose=True)'''),
('    s = np.linspace(0, 2 * np.pi, 49)','    s = np.linspace(0, 2 * np.pi, 81)'),
('''        for r0, r1, colour in ((0.0, 3.95, (0.27, 0.115, 0.075)), (3.95, 4.62, (0.20, 0.195, 0.185))):
            p.storey.marks.append(([world(at(r * np.sin(v), r * np.cos(v))) for v, r in ((b, r1), (c, r1), (c, r0), (b, r0))], colour))''','''        for r0, r1, colour in ((0.0, 3.95, (0.31, 0.168, 0.123)), (3.95, 4.62, (0.20, 0.195, 0.185))):
            points = [(*world(at(r * np.sin(v), r * np.cos(v))), 0.003) for v, r in ((c, r1), (b, r1), (b, r0), (c, r0))]
            p.storey.sheet.quad(*points, colour, "terrazzo")'''),
('    if p.wide > 2 * RING + 5.6:', '''    for sign in (-1, 1):
        put("poster_stand", sign * 2.31, -3.47, 180 + sign * 8, gap=0.14)
    if p.wide > 2 * RING + 5.6:'''))
edit('godot/shaders/indoors.gdshader',
('''\t\tif (!furniture) {
\t\t\tcolour = mix(colour, vec3(0.30, 0.24, 0.12), joints(along, vec2(1.2), 0.006) * 0.55);
\t\t}
\t\trough = 0.24;''','''\t\trough = 0.24;
\t\tif (!furniture) {
\t\t\t// Dark mica and pale quartz in the polished aggregate. Fade the finer grains first.
\t\t\tfloat mica = hash(bent * 220.0 + 7.0);
\t\t\tcolour *= mix(1.0, 0.48 + 1.04 * mica, near * near);
\t\t\tcolour *= mix(1.0, 0.75 + 0.5 * chip, near);
\t\t\tfloat seam = joints(along, vec2(1.2), 0.004);
\t\t\tcolour *= 1.0 - 0.38 * seam;
\t\t\trough = 0.105 + 0.05 * noise(along * 0.63) + 0.12 * seam;
\t\t\tshine = 0.48;
\t\t}'''))
src=(root/'lib.py').read_text('utf8').replace('if __name__ ==', 'h.spec["looks"] = {**h.spec["looks"], 1: dict(floor="terrazzo", ceiling="paint")}\nif __name__ ==')
(root/'cv_hall.py').write_text(src, 'utf8')

