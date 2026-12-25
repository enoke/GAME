"""lake3.py IN OUT: ponds in the shade of trees and houses are dark, as the light that comes out of murky water once went in"""
import sys
s=open(sys.argv[1],encoding="utf-8",newline="").read()
for a,b in [('render_mode blend_mix, cull_disabled, shadows_disabled;','render_mode blend_mix, cull_disabled;'),
('#include "water.gdshaderinc"\n','#include "water.gdshaderinc"\n#include "shade.gdshaderinc"\n'),
('	ALBEDO = body;','	ALBEDO = body * sky_share(world, vec3(0.0));  // under trees less light gets into it')]:
    assert s.count(a)==1,a; s=s.replace(a,b)
open(sys.argv[2],"w",encoding="utf-8",newline="").write(s); print("ok")
