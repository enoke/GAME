"""Build 3D models from numbers and save them as GLB files that Godot can load.

Positions are local metres: x east, y north, z up. The file is written in glTF
axes (y up, -z north), so a model placed at the origin of the scene fits the terrain.
Texture coordinates are metres along and up a wall, which keeps textures at real size.
"""

from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np

from . import shelter

# Surfaces that the game knows. It adds the detailed texture, the model gives the colour.
SURFACES = ("stone", "stone_blocks", "marble", "brick", "plaster", "concrete", "painted_metal", "gold", "glass", "roof_tiles", "roof_metal", "wood", "facade", "office", "asphalt", "cobble", "lamp", "floodlit", "grass", "rock", "bark", "doorway", "water", "tiles", "mosaic", "wire", "window", "squares", "cladding", "lotus", "lotus_dry", "ramp")
# Things thinner than this, in metres, are drawn only near the player: bars and frames, then railings and air conditioners.
THIN = (0.16, 0.75)
CELLS = (0.25, 0.5, 1.0)  # their cells, as shares of those for walls
WIRE = "wire"  # fences and nets in one flat sheet: the shader draws the threads, and light passes
RAMP = "ramp"  # lies over the edges of steps and carries the feet, the game does not show it
WINDOW = "window"  # one sheet for each window: whole cells of 2.8 x 3.3 m in its texture coordinates, whatever its real size. The colour is that of the frame
PANES = ("office", "window", "glass", "water", "lamp")  # they mirror or shine, so the shade upon them needs no corners of its own


class Mesh:
    """Triangles grouped by surface. Colours are stored per vertex, so any number of them is free."""

    FINE = 0.4  # metres, see write()
    zones: list = []  # (outline, middle) of houses that change to their simple model one by one

    def __init__(self) -> None:
        self.groups: dict[tuple, list] = {}

    def add(self, vertices, faces, surface: str, colour=(0.5, 0.5, 0.5), uv=None, solid: bool = True, smooth: bool = False) -> None:
        """Faces run counter-clockwise when seen from outside. Colour is linear 0-1 reflectance. solid=False lets the player pass."""
        if surface not in SURFACES:
            raise ValueError(f"unknown surface: {surface}")
        v, f = np.asarray(vertices, np.float64).reshape(-1, 3), np.asarray(faces, np.int64).reshape(-1, 3)
        if not len(f):
            return
        corner = v[f]
        normal = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
        keep = np.linalg.norm(normal, axis=1) > 1e-9
        f, corner, normal = f[keep], corner[keep], normal[keep]
        if smooth:
            total = np.zeros_like(v)
            for i in range(3):
                np.add.at(total, f[:, i], normal)
            normals = (total / np.maximum(np.linalg.norm(total, axis=1, keepdims=True), 1e-12))[f]
        else:
            normals = np.repeat((normal / np.linalg.norm(normal, axis=1, keepdims=True))[:, None], 3, axis=1)
        if uv is None:
            uv = self._metres(corner, normals)
        else:
            uv = np.asarray(uv, np.float64).reshape(-1, 2)[f]
        key = (surface, tuple(round(float(c), 3) for c in colour), solid)
        self.groups.setdefault(key, []).append((corner.reshape(-1, 3), normals.reshape(-1, 3), uv.reshape(-1, 2)))

    @staticmethod
    def _metres(corner, normals):
        """Project along the main direction of each triangle: walls by length and height, floors from above, along their longest edge."""
        n = normals.mean(1)
        flat = np.abs(n[:, 2]) > 0.75
        side = np.stack([-n[:, 1], n[:, 0]], 1)
        side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
        up = corner[..., 2]
        if flat.any():
            edge = (np.roll(corner[flat], -1, 1) - corner[flat])[..., :2].reshape(-1, 2)
            turn = np.arctan2(*edge[np.argmax((edge**2).sum(1))][::-1])
            turn = np.round((turn + np.pi / 4) % (np.pi / 2) - np.pi / 4, 3)  # the same for all floors of a house
            side[flat] = np.cos(turn), np.sin(turn)
            up = np.where(flat[:, None], corner[..., 1] * np.cos(turn) - corner[..., 0] * np.sin(turn), up)
        return np.stack([corner[..., 0] * side[:, None, 0] + corner[..., 1] * side[:, None, 1], up], 2)

    def quad(self, a, b, c, d, surface, colour=(0.5, 0.5, 0.5), **options) -> None:
        self.add([a, b, c, d], [[0, 1, 2], [0, 2, 3]], surface, colour, **options)

    def prism(self, ring, low: float, high: float, surface, colour=(0.5, 0.5, 0.5), top=None, top_colour=None, bottom: bool = False, holes=(), v_range=None, bay: float = 0.0, **options) -> None:
        """Upright walls over a closed outline [(x, y), ...], with a flat top. The outline may be concave.

        v_range gives the texture heights at foot and top; bay stretches every wall to a whole number of bays.
        """
        from shapely import constrained_delaunay_triangles
        from shapely.geometry import Polygon
        from shapely.geometry.polygon import orient

        shape = Polygon(ring, holes)
        if not shape.is_valid:
            shape = shape.buffer(0)
        for part in getattr(shape, "geoms", [shape]):
            if part.is_empty or part.area < 1e-4:
                continue
            part = orient(part)
            for line in (part.exterior, *part.interiors):
                p = np.asarray(line.coords)[:-1, :2]
                q = np.roll(p, -1, axis=0)
                length = np.concatenate([[0], np.cumsum(np.hypot(*(q - p).T))])
                n = len(p)
                left, right = length[:-1], length[1:]
                if bay:
                    left, right = np.zeros(n), np.round((right - left) / bay) * bay
                v0, v1 = v_range or (0.0, high - low)
                v = np.concatenate([np.c_[p, np.full(n, low)], np.c_[q, np.full(n, low)], np.c_[q, np.full(n, high)], np.c_[p, np.full(n, high)]])
                i = np.arange(n)
                uv = np.concatenate([np.c_[left, np.full(n, v0)], np.c_[right, np.full(n, v0)], np.c_[right, np.full(n, v1)], np.c_[left, np.full(n, v1)]])
                self.add(v, np.concatenate([np.c_[i, i + n, i + 2 * n], np.c_[i, i + 2 * n, i + 3 * n]]), surface, colour, uv=uv, **options)
            triangles = [np.asarray(orient(t).exterior.coords)[:3, :2] for t in constrained_delaunay_triangles(part).geoms]
            flat = np.concatenate(triangles)
            order = np.arange(len(flat)).reshape(-1, 3)
            self.add(np.c_[flat, np.full(len(flat), high)], order, top or surface, top_colour or colour, **options)
            if bottom:
                self.add(np.c_[flat, np.full(len(flat), low)], order[:, ::-1], surface, colour, **options)

    def box(self, centre, size, surface, colour=(0.5, 0.5, 0.5), heading: float = 0.0, **options) -> None:
        """A box standing on centre (x, y, z of its foot). heading in degrees turns it clockwise seen from above."""
        w, h = (size[0] / 2, size[1] / 2), size[2]
        a = np.radians(-heading)
        turn = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        ring = np.array([[-w[0], -w[1]], [w[0], -w[1]], [w[0], w[1]], [-w[0], w[1]]]) @ turn.T + np.asarray(centre[:2])
        self.prism(ring, centre[2], centre[2] + h, surface, colour, bottom=True, **options)

    def lathe(self, centre, profile, surface, colour=(0.5, 0.5, 0.5), segments: int = 32, **options) -> None:
        """Turn a profile [(radius, z above the foot), ...], listed from bottom to top, around an upright axis."""
        profile = np.asarray(profile, float)
        angle = np.linspace(0, 2 * np.pi, segments + 1)
        rows, cols = len(profile), segments + 1
        v = np.stack([centre[0] + profile[:, :1] * np.cos(angle), centre[1] + profile[:, :1] * np.sin(angle), np.repeat(centre[2] + profile[:, 1:], cols, 1)], 2)
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(profile, axis=0).T))])
        uv = np.stack([np.tile(angle * max(profile[:, 0].max(), 0.1), (rows, 1)), np.repeat(run[:, None], cols, 1)], 2)
        r, c = np.meshgrid(np.arange(rows - 1), np.arange(segments), indexing="ij")
        i = (r * cols + c).ravel()
        self.add(v, np.concatenate([np.c_[i, i + 1, i + cols + 1], np.c_[i, i + cols + 1, i + cols]]), surface, colour, uv=uv, **{"smooth": True, **options})

    def beam(self, start, end, width: float, depth: float, surface, colour=(0.5, 0.5, 0.5), **options) -> None:
        """A straight bar between two points."""
        a, b = np.asarray(start, float), np.asarray(end, float)
        along = (b - a) / np.linalg.norm(b - a)
        up = np.array([0, 0, 1.0]) if abs(along[2]) < 0.95 else np.array([0, 1.0, 0])
        side = np.cross(up, along)
        side /= np.linalg.norm(side)
        up = np.cross(along, side)
        foot = [a + side * sx * width / 2 + up * sy * depth / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        v = foot + [p + (b - a) for p in foot]
        self.add(v, [[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7], [3, 2, 1], [3, 1, 0], [4, 5, 6], [4, 6, 7]], surface, colour, **options)

    @property
    def triangles(self) -> int:
        return sum(len(p[0]) for parts in self.groups.values() for p in parts) // 3

    def bounds(self):
        points = np.concatenate([p[0] for parts in self.groups.values() for p in parts])
        return points.min(0), points.max(0)

    def write(self, path: Path, cell: float = 256.0, ground=None, fine: float | None = None, coarse: bool = False, middle=None) -> None:
        """Save as GLB, cut into square cells so that the game can skip what is out of view.

        A node is named 'surface@column_row', or 'surface-pass@...' where the player may walk through. Thin things carry
        '-fine' or '-small' as well and lie in smaller cells, because nobody sees them from far away. The alpha of the
        colour says how much of the sky a corner sees. With ground(x, y), the height of the land, the second texture
        coordinates hold the height above it + 64 and the distance below the upper edge of the wall, for the traces of rain.
        fine: size in metres of the smallest thing that keeps light away; larger is faster. coarse: the simple model for
        great distances, without thin things. It takes the place of the other one around the same spot, which is middle,
        or for a mesh with zones (house by house) the middle of each cell.
        """
        binary, views, accessors, meshes, nodes = bytearray(), [], [], [], []
        surfaces = sorted({key[0] for key in self.groups})
        zones = self.zones
        if zones:
            cell = min(cell, 128.0)

        def view(data: np.ndarray, target: int, **extra) -> int:
            raw = data.tobytes()
            views.append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(raw), "target": target, **extra})
            binary.extend(raw + b"\0" * (-len(raw) % 4))
            return len(views) - 1

        def store(data: np.ndarray, kind: str, component: int, **extra) -> int:
            accessors.append({"bufferView": view(data, 34962, byteStride=data.itemsize * data.shape[1]), "componentType": component, "count": len(data), "type": kind, **extra})
            return len(accessors) - 1

        joined: dict[tuple, list] = {}
        for (surface, colour, solid), parts in self.groups.items():
            for v, n, uv in parts:
                joined.setdefault((surface, solid), []).append(np.concatenate([v, n, uv, np.broadcast_to(np.array(colour), v.shape)], 1))
        for i, (key, parts) in enumerate(joined.items()):
            data = np.concatenate(parts).reshape(-1, 3, 11)
            size = np.searchsorted(THIN, shelter.sizes(data[..., :3]), side="right") if key[0] not in (WIRE, RAMP, WINDOW) else np.full(len(data), len(THIN) if key[0] == WINDOW else 1)
            data = np.concatenate([data, np.full((len(data), 3, 1), i), np.repeat(size[:, None, None], 3, 1)], 2)
            joined[key] = data[data[:, 0, 12] == len(THIN)] if coarse else data
        whole = np.concatenate(list(joined.values())) if joined else np.zeros((0, 3, 13))
        panes, wires = (np.isin(whole[:, 0, 11], [i for i, (surface, _) in enumerate(joined) if surface in kinds]) for kinds in (PANES, (WIRE, RAMP)))
        sheets, whole, panes = whole[wires], whole[~wires], panes[~wires]
        lit_corner, lit = shelter.bake(whole[..., :3], whole[..., 3:], fine or self.FINE, calm=panes) if len(whole) else (whole[..., :3], np.zeros((0, 3, 11)))
        lit_corner, lit = np.concatenate([lit_corner, sheets[..., :3]]), np.concatenate([lit, np.insert(sheets[..., 3:], 10, 1.0, 2)])
        for i, (surface, solid) in enumerate(joined):
            mine = np.rint(lit[:, 0, 8]) == i
            if not mine.any():
                continue
            corner, others, thin = lit_corner[mine], lit[mine][..., [0, 1, 2, 3, 4, 5, 6, 7, 10]], np.rint(lit[mine][:, 0, 9]).astype(int)
            drop = shelter.tops(corner, others[..., :3])[:, None] - corner[..., 2]
            high = np.clip(ground(corner[..., 0], corner[..., 1]) if ground else np.full(drop.shape, np.nan), -1e5, 1e5)
            above = np.where(np.isfinite(high), np.clip(corner[..., 2] - high + 64, 0.1, 400), 0)
            for size in np.unique(thin):
                part = thin == size
                wide = cell * CELLS[size]
                spot = corner[part][:, :, :2].mean(1)
                if zones and size == len(THIN):
                    spot = _at_home(spot, zones)
                cells, which = np.unique(np.floor(spot / wide).astype(int), axis=0, return_inverse=True)
                order = np.argsort(which.ravel(), kind="stable")
                for (column, row), block in zip(cells, np.split(order, np.cumsum(np.bincount(which.ravel()))[:-1])):
                    v, o, w = corner[part][block].reshape(-1, 3), others[part][block].reshape(-1, 9), np.stack([above[part][block].ravel(), drop[part][block].ravel()], 1) * (size > 0)  # rain leaves no traces on a thin bar
                    place = np.round(np.c_[v[:, 0], v[:, 2], -v[:, 1]], 3).astype("<f4")
                    normal = np.c_[np.rint(np.c_[o[:, 0], o[:, 2], -o[:, 1]] * 127), np.zeros(len(o))].astype("i1")
                    uv, rain = np.round(o[:, 3:5], 3).astype("<f4"), np.round(w, 2).astype("<f4")
                    colour = np.rint(np.clip(o[:, 5:9], 0, 1) * 255).astype("u1")
                    _, first, index = np.unique(shelter.numbers(np.round(place * 1000), normal, np.round(uv * 1000), np.round(rain * 20), colour), return_index=True, return_inverse=True)
                    rank = np.argsort(np.argsort(first))  # corners in the order in which the triangles need them
                    first, index = np.sort(first), rank[index.ravel()]
                    name = f"{surface}{'' if solid else '-pass'}{('-fine', '-small', '')[size]}@{column}_{row}"
                    limits = {"min": place[first].min(0).tolist(), "max": place[first].max(0).tolist()}
                    accessors.append({"bufferView": view(index.astype("<u2" if len(first) < 65536 else "<u4"), 34963), "componentType": 5123 if len(first) < 65536 else 5125, "count": len(index), "type": "SCALAR"})
                    meshes.append({"name": name, "primitives": [{"material": surfaces.index(surface), "indices": len(accessors) - 1, "attributes": {
                        "POSITION": store(place[first], "VEC3", 5126, **limits), "NORMAL": store(normal[first], "VEC3", 5120, normalized=True),
                        "TEXCOORD_0": store(uv[first], "VEC2", 5126), **({"TEXCOORD_1": store(rain[first], "VEC2", 5126)} if size > 0 else {}), "COLOR_0": store(colour[first], "VEC4", 5121, normalized=True)}}]})
                    nodes.append({"name": name, "mesh": len(meshes) - 1})
                    if size == len(THIN) and (zones or middle is not None):
                        x, y = ((column + 0.5) * wide, (row + 0.5) * wide) if zones else middle[:2]
                        z = float(np.nan_to_num(ground(np.array([x]), np.array([y]))[0])) if ground else 0.0
                        nodes[-1]["extras"] = {"middle": [round(float(x), 1), round(z + 8, 1), round(float(-y), 1)]}
        materials = [{"name": surface, "pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 0.8}} for surface in surfaces]
        document = {"asset": {"version": "2.0", "generator": "worldgen"}, "extensionsUsed": ["KHR_mesh_quantization"], "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes,
                    "materials": materials, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(binary)}]}
        text = json.dumps(document, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        with open(path, "wb") as handle:
            handle.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(text) + 8 + len(binary)))
            handle.write(struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(binary), b"BIN\0") + bytes(binary))


def _at_home(spots: np.ndarray, zones: list) -> np.ndarray:
    """What belongs to a house goes to the middle of the house, so that all of it changes to the simple model at once."""
    import shapely

    shapes = shapely.buffer([shapely.Polygon(outline) for outline, _ in zones], 3.0, quad_segs=1)
    tree = shapely.STRtree(shapes)
    point, zone = tree.query(shapely.points(spots), predicate="intersects")
    first = np.r_[True, point[1:] != point[:-1]] if len(point) else np.zeros(0, bool)
    spots = spots.copy()
    spots[point[first]] = np.array([centre for _, centre in zones])[zone[first]]
    return spots
