"""flicker.py FOLDER: what jumps to and fro between pictures of a walk. A point flickers when it goes up and at once down again by more than smooth motion explains."""
import sys, glob, os
import numpy as np
from PIL import Image
for f in sorted(glob.glob(sys.argv[1] + '/*.grey')):
    a = np.fromfile(f, np.uint8).reshape(-1, 540, 960).astype(np.float32)
    d = np.diff(a, axis=0)                      # change from picture to picture
    zig = np.minimum(np.abs(d[:-1]), np.abs(d[1:])) * (d[:-1] * d[1:] < 0)   # up and down again
    share = (zig > 16).mean(axis=(1, 2))        # of the picture that jumps by more than 6 %
    step = np.abs(d).mean(axis=(1, 2)); usual = np.median(step)
    worst = int(step.argmax())
    whole = a.mean(axis=(1, 2)); 
    name = os.path.basename(f)[:-5]
    print('%-16s flicker mean %.2f %% worst %.2f %%   change per picture %.2f, largest %.2f at %d   brightness %.0f..%.0f, largest jump %.2f' % (name, share.mean() * 100, share.max() * 100, usual, step[worst], worst, whole.min(), whole.max(), np.abs(np.diff(whole)).max()))
    m = zig.mean(axis=0)
    Image.fromarray(np.clip(m * 12, 0, 255).astype(np.uint8)).save(f[:-5] + '_zig.jpg')
    if step[worst] > 2.5 * usual + 0.3:
        Image.fromarray(np.clip(np.abs(d[worst]) * 4, 0, 255).astype(np.uint8)).save(f[:-5] + '_pop.jpg')
