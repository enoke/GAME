"""soft.py DIR HOUSE-NUMBER OUT.jpg [VIEW...]: flat pictures of a trial house without the game, to check shapes. Extra views: x,z,height,bearing,rise,fov"""
import sys, json, struct; import numpy as np
from pathlib import Path
from PIL import Image
d = Path(sys.argv[1]); jobs = json.loads((d/"jobs.json").read_text("utf-8")); W, H = 960, 640
def load(p):
    b = p.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20+n]); bin_ = b[20+n+8:]; V, C = [], []
    T = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4", 5120: "i1", 5122: "<i2"}; K = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; k = K[a["type"]]; t = np.dtype(T[a["componentType"]]); s = v.get("byteStride", 0) or k*t.itemsize; o = v.get("byteOffset", 0)+a.get("byteOffset", 0)
        raw = np.frombuffer(bin_, "u1", count=(a["count"]-1)*s+k*t.itemsize, offset=o); raw = np.lib.stride_tricks.as_strided(raw, (a["count"], k*t.itemsize), (s, 1)).copy(); r = np.frombuffer(raw.tobytes(), t).reshape(-1, k).astype(float)
        return r/{"u1": 255., "<u2": 65535.}.get(t.str.replace("|", ""), 1.) if a.get("normalized") else r
    for node in j["nodes"]:
        if "mesh" not in node: continue
        off = np.array(node.get("translation", [0, 0, 0])); sc = np.array(node.get("scale", [1, 1, 1]))
        if "far" in node.get("name", "").lower() or node.get("name", "").startswith("ramp"): continue
        for q in j["meshes"][node["mesh"]]["primitives"]:
            v = acc(q["attributes"]["POSITION"])*sc+off; i = acc(q["indices"]).astype(int).ravel() if "indices" in q else np.arange(len(v)); c = acc(q["attributes"]["COLOR_0"])[:, :3] if "COLOR_0" in q["attributes"] else np.full((len(v), 3), .5)
            V.append(v[i].reshape(-1, 3, 3)); C.append(c[i].reshape(-1, 3, 3).mean(1))
    return np.concatenate(V), np.concatenate(C)
def draw(V, C, eye, aim, fov):
    f = aim-eye; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f); k = W/2/np.tan(np.radians(fov)/2)
    n = np.cross(V[:, 1]-V[:, 0], V[:, 2]-V[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); sun = np.array([-.55, .6, .45]); sun /= np.linalg.norm(sun)
    L = .35+.25*n[:, 1:2]+.75*np.maximum(n@sun, 0)[:, None]; P = V-eye; X, Y, Z = P@r, P@u, P@f; img = np.zeros((H, W, 3))+[.6, .72, .85]; zb = np.zeros((H, W)); near = .3
    front = np.einsum("ij,ij->i", n, V[:, 0]-eye) < 0; keep = front & (Z.max(1) > near); 
    for x, y, z, c in zip(X[keep], Y[keep], Z[keep], (C*L)[keep]):
        if z.min() < near:
            p = np.c_[x, y, z]; q = []
            for a, b in zip(p, np.roll(p, -1, 0)):
                if a[2] >= near: q.append(a)
                if (a[2] >= near) != (b[2] >= near): t = (near-a[2])/(b[2]-a[2]); q.append(a+(b-a)*t)
            q = np.array(q); tris = [q[[0, i, i+1]] for i in range(1, len(q)-1)]
        else: tris = [np.c_[x, y, z]]
        for t in tris:
            sx, sy = W/2+t[:, 0]/t[:, 2]*k, H/2-t[:, 1]/t[:, 2]*k; x0, x1, y0, y1 = max(int(sx.min()), 0), min(int(sx.max())+2, W), max(int(sy.min()), 0), min(int(sy.max())+2, H)
            if x0 >= x1 or y0 >= y1: continue
            D = (sx[1]-sx[0])*(sy[2]-sy[0])-(sx[2]-sx[0])*(sy[1]-sy[0])
            if abs(D) < 1e-6: continue
            gx, gy = np.meshgrid(np.arange(x0, x1)+.5, np.arange(y0, y1)+.5); b1 = ((gx-sx[0])*(sy[2]-sy[0])-(sx[2]-sx[0])*(gy-sy[0]))/D; b2 = ((sx[1]-sx[0])*(gy-sy[0])-(gx-sx[0])*(sy[1]-sy[0]))/D; b0 = 1-b1-b2
            iz = b0/t[0, 2]+b1/t[1, 2]+b2/t[2, 2]; ok = (b0 >= 0)&(b1 >= 0)&(b2 >= 0)&(iz > zb[y0:y1, x0:x1]); zb[y0:y1, x0:x1][ok] = iz[ok]; img[y0:y1, x0:x1][ok] = c
    return Image.fromarray((np.clip(img, 0, 1)**(1/2.2)*255).astype("u1"))
j = jobs[int(sys.argv[2])]; V, C = load(d/j["file"]); g = np.fromfile(d/j["ground"], "<f4"); n = int(len(g)**.5); g = g.reshape(n, n)
at = lambda x, z: g[int(np.clip(round((-z-j["y"])/2), 0, n-1)), int(np.clip(round((x-j["x"])/2), 0, n-1))]
xs, ys = j["x"]+np.arange(n)*2., j["y"]+np.arange(n)*2.; p = np.stack([np.broadcast_to(xs, (n, n)), g, np.broadcast_to(-ys[:, None], (n, n))], -1); a, b, c, e = p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]
G = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, e], 2).reshape(-1, 3, 3)]); V, C = np.concatenate([V, G]), np.concatenate([C, np.tile([.09, .13, .05], (len(G), 1))])
out = []
for v in sys.argv[4:]:
    if "," in v: x, z, h, b, rise, fov = map(float, v.split(",")); y = at(x, z)+h; r = np.radians(b); eye = np.array([x, y, z]); aim = eye+np.array([np.sin(r), np.tan(np.radians(rise)), -np.cos(r)])
    else: q = next(q for q in j["views"] if q[0] == v); eye, aim, fov = np.array(q[1:4]), np.array(q[4:7]), q[7]
    out.append(draw(V, C, eye, aim, fov))
S = Image.new("RGB", (W*min(2, len(out)), H*((len(out)+1)//2)))
for i, o in enumerate(out): S.paste(o, (i%2*W, i//2*H))
S.save(sys.argv[3], quality=88)
