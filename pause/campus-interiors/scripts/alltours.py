"""alltours.py OUT.json: the stored walk of every house, begun at the nearest road and over the foot of the outside stairs."""
import sys, json, struct; sys.argv = ['x', 'dev10', sys.argv[1]]
exec(open('allrooms.py', encoding='utf8').read().split("if __name__ == '__main__'")[0])
rows = {}
for c in ('nthu', 'nycu'):
    for e in json.loads((SCENE / f'indoors/{c}/index.json').read_text('utf8')):
        b = (SCENE / f'indoors/{c}/{e["key"]}.land').read_bytes(); t = json.loads(b[4:4 + struct.unpack_from('<I', b)[0]])['tour']
        if len(t) > 1: rows[e['key']] = dict(tour=t, rooms=[], jumps=[], there=0, name=e['name'], door=[0, 0])
feet(rows)
for k, r in rows.items():
    if r['foot'] is None: print('no foot', r['name'], k[:4])
approach(rows)
none = [r['name'] + ' ' + k[:4] for k, r in rows.items() if r.get('from') is None]; print(len(rows), 'houses; no free line to a road:', len(none), none)
far = [r['far'] for r in rows.values() if r.get('far')]; print('road at', np.percentile(far, [0, 50, 90, 100]))
for r in rows.values():
    if r.get('from') is None: r['from'] = r['door'] if r['foot'] is not None else None
json.dump(rows, open(out, 'w', encoding='utf8'), ensure_ascii=False)
