"""day3.py IN OUT: round three of daylight.gd: fewer threads of ice in a clear sky, rooms exposed like photographs of rooms"""
import sys
s=open(sys.argv[1],encoding='utf8').read()
def put(old,new):
    global s
    assert s.count(old)==1,(s.count(old),old); s=s.replace(old,new)
put('const ICE := [0.28, 0.4, 0.2, 0.0, 0.0]','const ICE := [0.15, 0.2, 0.1, 0.0, 0.0]')
line=next(l for l in s.split('\n') if l.startswith('const SHADE :='))
put(line,line+'\nconst ROOM_SHADE := 120.0  ## and the middle of photographs of halls, libraries and classrooms: white walls come out light grey, not white')
put('most * lerpf(_blinded(delta) * _open(delta), 1.75, _inside)  # white walls shall come out white','most * lerpf(_blinded(delta), 1.75, _inside) * _open(delta)')
put('''		var share := smoothstep(-2.0, 8.0, altitude) * (1.0 - _inside)
		var wrong := log(SHADE / _meter.middle) if _meter.middle > 0.0 else 0.0
		_open_goal = clampf(log(_opened) + wrong, 0.0, log(4.0)) * share if absf(wrong) > 0.04 else log(_opened)
''','''		var share := lerpf(smoothstep(-2.0, 8.0, altitude), 0.8, _inside)
		var wanted := lerpf(SHADE, ROOM_SHADE, _inside)
		var wrong := log(wanted / (_meter.middle if _meter.middle > 0.0 else lerpf(wanted, Meter.WHITE, _inside)))
		_open_goal = clampf(log(_opened) + wrong, -log(3.5) * _inside, log(lerpf(4.0, 1.3, _inside))) * share if absf(wrong) > 0.04 else log(_opened)
''')
open(sys.argv[2],'w',encoding='utf8',newline='\n').write(s)
