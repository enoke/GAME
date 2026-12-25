"""louvre3.py IN OUT: a louvre hides its tubes from whoever looks flat along the ceiling, and from the floor that mirrors it"""
import sys
s=open(sys.argv[1],encoding='utf8').read()
old='wide, deep, over, dark, soft = w * 0.94, d * 0.97, 0.0, 1.0, 0.13 if max(w, d) > 0.2 else 0.08'
assert s.count(old)==1
s=s.replace(old,'''wide, deep, over, dark, soft = w * 0.94, d * 0.97, 0.0, 1.0, 0.13 if max(w, d) > 0.2 else 0.08
        if kind == "panel_lamp":
            dark = 0.6  # its louvre hides the tubes from whoever looks flat along the ceiling, or along a floor that mirrors it''')
open(sys.argv[2],'w',encoding='utf8',newline='\n').write(s)
