from pathlib import Path
v=Path(__file__).parent
f=v/'cv_front.py'
s=f.read_text('utf8')
s=s.replace("update('worldgen/indoors/places_nthu.py',pairs)", """t=(v/'basecv/worldgen/indoors/places_nthu.py').read_text('utf8')
pairs.append(('else "hall" if room.group == "hall" else room.kind', 'else room.kind if room.kind in ("auditorium", "study", "void") else "hall" if room.group == "hall" else room.kind'))
pairs.append((t[t.index('            if kind == "hall":', t.index('def atrium')):t.index('            elif kind in ("auditorium", "study", "void")')],(v/'cv_frame.txt').read_text('utf8').rstrip()+chr(10)))
update('worldgen/indoors/places_nthu.py',pairs)""")
s=s.replace('update("worldgen/indoors/groups.py",[', """update("worldgen/indoors/groups.py",[
('            taken.append((x - 0.25, y - 0.25, x + 0.25, y + 0.25))','''            if p.room.kind == "corridor" and p.storey.house.spec.get("directory"):
                # The corridor sets heavy pieces down in the storey's frame, without a local rectangle.
                w, d = PIECES[item[0]].size
                axis = np.array([np.cos(item[4]), np.sin(item[4])])
                c, s = abs(axis @ p.u), abs(axis @ p.n)
                a, b = (c * w * item[5] + s * d * item[6]) / 2, (s * w * item[5] + c * d * item[6]) / 2
                taken.append((x - a, y - b, x + a, y + b))
            else:
                taken.append((x - 0.25, y - 0.25, x + 0.25, y + 0.25))'''),""")
assert "The corridor sets" in s
compile(s,'front','exec')
f.write_text(s,'utf8')
