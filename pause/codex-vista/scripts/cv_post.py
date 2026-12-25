from pathlib import Path
v=Path(__file__).parent
p=v/'next/worldgen/indoors/places_library.py'
s=p.read_text('utf8')
for a,b in [('@piece(0.74, 0.74, 2.0)','@piece(0.74, 0.74, 1.0)'),
('    p.items[-1] = (p.items[-1][0], ring, PIECES[kind].tall)','    item = p.items[-1][0]\n    p.items[-1] = (item, ring, PIECES[kind].tall * item[7])')]:
    assert s.count(a)==1
    s=s.replace(a,b)
compile(s,'post','exec')
p.write_text(s,'utf8',newline=chr(10))

