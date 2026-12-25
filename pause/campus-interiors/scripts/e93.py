"""e93.py TARGETDIR (third round): towers of flats beside 交大 are flats, no service stations of nine storeys."""
import sys
from pathlib import Path
p = Path(sys.argv[1]) / 'worldgen/landmarks/nycu/rooms.py'; t = p.read_text('utf-8')
old = '''    if 320 < x < 420 and -110 < y < 0:
'''
assert t.count(old) == 1; t = t.replace(old, '''    if 320 < x < 420 and -110 < y < 0 and storeys > 4:  # towers of flats beside the campus
        return name or "集合住宅", "flats", dict(lift=True)
''' + old)
p.write_text(t, 'utf-8', newline='\n')
