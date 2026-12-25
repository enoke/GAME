"""edges.py C,R|C,R ...: the ground of two neighbours at their border, with the rules of the copy; no files of squares are written."""
import sys, time
sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/onemap/root")
import numpy as np
from concurrent.futures import ProcessPoolExecutor
def ground(square):
    from worldgen.region import Region, square as S
    global builder
    try: builder
    except NameError: builder = S.Builder(Region.load("新竹"))
    return square, builder.shape(*square, log=lambda t: None)["near"].astype(np.float32)
if __name__ == "__main__":
    from worldgen.region import CELLS, MARGIN, SIDE
    pairs = [tuple(tuple(map(int, s.split(","))) for s in p.split("|")) for p in sys.argv[1:]]
    t = time.time()
    with ProcessPoolExecutor(2) as pool: made = dict(pool.map(ground, sorted({s for p in pairs for s in p})))
    a, b = MARGIN, MARGIN + CELLS
    for one, two in pairs:
        p, q = made[one], made[two]
        if two[0] == one[0] + 1: left, right, back, places = p[a:b, b - 8:b + 8], q[a:b, a - 8:a + 8], None, [(two[0] * SIDE, -(one[1] * SIDE + 2 * i)) for i in range(CELLS)]
        else: left, right, places = p[b - 8:b + 8, a:b].T, q[a - 8:a + 8, a:b].T, [(one[0] * SIDE + 2 * i, -two[1] * SIDE) for i in range(CELLS)]
        off = np.abs(left - right).max(1); worst = int(off.argmax())
        print(f"{one}|{two}: same ground seen by both within {np.median(off):.4f} (half), {np.percentile(off, 99):.3f} (99 %), {off.max():.3f} m at {places[worst]}; above 5 cm on {(off > .05).sum() * 2} m", flush=True)
    print(f"{time.time() - t:.0f} s")
