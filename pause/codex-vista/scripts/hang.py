"""hang.py NAME : where does the water of a river stand above its bank, and why? Reads paper/NAME.npz."""
import sys, pickle
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
for name in sys.argv[1:]:
    d = np.load(HERE / "paper" / f"{name}.npz"); grid, lines = pickle.load(open(HERE / "paper" / f"{name}.pkl", "rb"))
    h, level, wet, skip, land = (d[k] for k in ("h", "level", "wet", "skip", "land"))
    river = wet & ~skip & (level > -1e4); w = river.astype(np.float64); z = np.where(river, level, 0).astype(np.float64); base = z[river].mean(); z = np.where(river, z - base, 0)
    n = h.shape[0]; y, x = np.mgrid[:n, :n].astype(np.float64); G = lambda a: nd.gaussian_filter(a, 1.6, truncate=4)
    m0 = G(w) + 1e-9; mx, my, mz = G(w * x) / m0, G(w * y) / m0, G(w * z) / m0
    # plane through the water around each cell, held back a little where there are few cells
    rim = nd.binary_dilation(river, iterations=2) & ~wet
    r, c = np.nonzero(rim); out = np.zeros(len(r)); K = 5
    zp = np.pad(z, K); wp = np.pad(w, K); yy, xx = np.mgrid[-K:K + 1, -K:K + 1]; g = np.exp(-(yy**2 + xx**2) / (2 * 2.0**2))
    A = np.stack([np.ones_like(g), xx, yy], -1).reshape(-1, 3)
    for k in range(0, len(r), 4000):
        rr, cc = r[k:k + 4000], c[k:k + 4000]
        win = lambda a: np.lib.stride_tricks.sliding_window_view(a, (2 * K + 1, 2 * K + 1))[rr, cc].reshape(len(rr), -1)
        ww = win(wp) * g.ravel(); zz = win(zp)
        M = np.einsum("ni,ij,ik->njk", ww, A, A) + np.diag([1e-6, 0.3, 0.3]); b = np.einsum("ni,ni,ij->nj", ww, zz, A)
        out[k:k + 4000] = np.linalg.solve(M, b[..., None])[:, 0, 0]
    over = np.full(h.shape, -9.0); over[r, c] = out + base - h[r, c]
    v = over[rim]
    print("==", name, f"{rim.sum()} bank cells; water above the bank by more than 0.05/0.15/0.5/1.5 m:", " ".join(f"{(v > a).mean():.2%}" for a in (0.05, 0.15, 0.5, 1.5)))
    still = nd.distance_transform_edt(~(skip & wet)) * grid.spacing if (skip & wet).any() else np.full(h.shape, 9999.0)
    lab, cnt = nd.label(nd.binary_dilation(over > 0.15, iterations=3)); sizes = nd.sum(over > 0.15, lab, np.arange(1, cnt + 1))
    print("  ", cnt, "places")
    for i in np.argsort(-sizes)[:14]:
        m = (lab == i + 1) & (over > 0.15); rr, cc = np.nonzero(m); k = np.argmax(np.where(m, over, -9)[rr, cc]); R, C = rr[k], cc[k]
        near = river & (lab == i + 1); s = level[near] if near.any() else np.zeros(1)
        print(f"   {int(sizes[i]):4d} cells, worst {over[R, C]:.2f} at ({grid.x()[C]:.0f}, {grid.y()[R]:.0f}); lake {still[R, C]:.0f} m; edge {grid.half - max(abs(grid.x()[C]), abs(grid.y()[R])):.0f} m; water {s.min():.1f}..{s.max():.1f}, bank {h[R, C]:.1f}, land before {land[R, C]:.1f}")
