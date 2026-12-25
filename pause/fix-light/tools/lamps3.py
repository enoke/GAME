"""lamps3.py IN OUT: third round, polished floors: softer lamps, broken by the grain, hidden by what stands before them"""
import sys
s=open(sys.argv[1],encoding="utf-8",newline="").read()
for a,b in [('''	for (int k = 0; k < 6; k++) {
		float t = (float(k) + grain) / 3.0 - 1.0;
''','''	// What stands on such a floor hides the lamps behind it and shows as a dim long shape.
	float hidden = 0.0;
	if (level && polished > 0.0) {
		float flat_way = max(length(r.xz), 0.05);
		for (int k = 0; k < 12; k++) {
			float away = 0.05 + 5.4 * pow((float(k) + grain) / 12.0, 1.6);
			float stands = light_at(p.xz + r.xz / flat_way * away, 1.0).a * 3.0 - p.y - r.y / flat_way * away;
			hidden = max(hidden, smoothstep(-0.1, 0.4, stands));
		}
		hidden *= polished;
	}
	for (int k = 0; k < 6; k++) {
		float t = (float(k) + grain) / 3.0 - 1.0;
'''),('''mix(lamp, smoothstep(0.35, 0.75, lamp), polished)''','''mix(lamp, smoothstep(0.55, 0.82, lamp), polished)'''),
('''	around += LAMP_COLOUR * lamplight * mix(6.5, 32.0, polished) * sharp * lamps * 0.25;
''','''	around = (around + LAMP_COLOUR * lamplight * mix(6.5, 22.0, polished) * sharp * lamps * 0.25) * (1.0 - 0.7 * hidden);
'''),('''	return around + skylight * smoothstep(0.35, 1.0, window) * aim * (level ? 1.1 : 0.55) * sharp;''','''	return around + skylight * smoothstep(0.35, 1.0, window) * aim * (level ? 1.1 : 0.55) * sharp * (1.0 - hidden);'''),
('''			shine = 0.48;
''','''			shine = 0.48 * mix(1.0, 0.45 + 1.1 * mica, near);  // not every grain takes the same polish
'''),('mix(1.0, 0.3, polished), lamps','mix(1.0, 0.15, polished), lamps'),
('''	EMISSION += glow * colour * lamplight * 14.0''','''	EMISSION += glow * colour * lamplight * mix(14.0, 28.0, smoothstep(2.0, 2.3, colour.r + colour.g + colour.b))''')]:
    assert s.count(a)==1,a; s=s.replace(a,b)
open(sys.argv[2],"w",encoding="utf-8",newline="").write(s); print("ok")
