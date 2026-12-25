from pathlib import Path
v=Path(__file__).parent
p=v/'cv_front.py'
t=p.read_text('utf8')
a="update('worldgen/indoors/furnish.py',["
t=t.replace(a,a+"""
('''        if zones:
            continue''', '''        if zones:
            if storey.house.spec.get("directory") and not getattr(storey, "directory", False) and any(
                    w.style == "entrance" and i in w.rooms for w in storey.level.ways):
                # A counter or an aisle may end at a zone boundary. Only the outer wall can hold a sign.
                from .places_nthu import directory
                hall = Place(storey, i, turn, style)
                hall.items = [item for part, _ in zones for item in part.items]
                directory(hall)
            continue'''),""")
assert 'zone boundary' in t
p.write_text(t,'utf8')

