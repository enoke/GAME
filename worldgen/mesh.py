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

# Surfaces that the game knows. It adds the detailed texture, the model gives the colour.
SURFACES = ("stone", "stone_blocks", "marble", "brick", "plaster", "concrete", "painted_metal", "gold", "glass", "roof_tiles", "roof_metal", "wood", "facade", "office", "asphalt", "cobble", "lamp", "floodlit", "grass", "rock", "bark", "doorway")


class Mesh:
    """Triangles grouped by surface. Colours are stored per vertex, so any number of them is free."""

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
        """Project along the main direction of each triangle: walls by length and height, floors from above."""
        n = normals.mean(1)
        flat = np.abs(n[:, 2]) > 0.75
        side = np.stack([-n[:, 1], n[:, 0]], 1)
        side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
        u = np.where(flat[:, None], corner[..., 0], corner[..., 0] * side[:, None, 0] + corner[..., 1] * side[:, None, 1])
        return np.stack([u, np.where(flat[:, None], corner[..., 1], corner[..., 2])], 2)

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

    def write(self, path: Path, cell: float = 256.0) -> None:
        """Save as GLB, cut into square cells so that the game can skip what is out of view.

        A node is named 'surface@column_row', or 'surface-pass@...' where the player may walk through.
        """
        binary, views, accessors, meshes, nodes = bytearray(), [], [], [], []
        surfaces = sorted({key[0] for key in self.groups})

        def store(data: np.ndarray, kind: str, target: int, component: int, **extra) -> int:
            raw = data.tobytes()
            views.append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(raw), "target": target})
            binary.extend(raw + b"\0" * (-len(raw) % 4))
            accessors.append({"bufferView": len(views) - 1, "componentType": component, "count": len(data), "type": kind, **extra})
            return len(accessors) - 1

        joined: dict[tuple, list] = {}
        for (surface, colour, solid), parts in self.groups.items():
            for v, n, uv in parts:
                joined.setdefault((surface, solid), []).append(np.concatenate([v, n, uv, np.broadcast_to(np.array(colour), v.shape)], 1))
        for (surface, solid), parts in joined.items():
            data = np.concatenate(parts).reshape(-1, 3, 11)
            place = np.floor(data[:, :, :2].mean(1) / cell).astype(int)
            cells, which = np.unique(place, axis=0, return_inverse=True)
            for i, (column, row) in enumerate(cells):
                block = data[which.ravel() == i].reshape(-1, 11)
                turned = np.concatenate([block[:, [0, 2]], -block[:, 1:2], block[:, [3, 5]], -block[:, 4:5], block[:, 6:]], 1)
                unique, index = np.unique(np.round(turned, 4), axis=0, return_inverse=True)
                unique = unique.astype("<f4")
                colour = np.concatenate([np.clip(unique[:, 8:11], 0, 1), np.ones((len(unique), 1))], 1)
                name = f"{surface}{'' if solid else '-pass'}@{column}_{row}"
                limits = {"min": unique[:, :3].min(0).tolist(), "max": unique[:, :3].max(0).tolist()}
                meshes.append({"name": name, "primitives": [{"material": surfaces.index(surface), "indices": store(index.reshape(-1, 1).astype("<u4"), "SCALAR", 34963, 5125), "attributes": {
                    "POSITION": store(unique[:, :3], "VEC3", 34962, 5126, **limits), "NORMAL": store(unique[:, 3:6], "VEC3", 34962, 5126),
                    "TEXCOORD_0": store(unique[:, 6:8], "VEC2", 34962, 5126), "COLOR_0": store(np.round(colour * 65535).astype("<u2"), "VEC4", 34962, 5123, normalized=True)}}]})
                nodes.append({"name": name, "mesh": len(meshes) - 1})
        materials = [{"name": surface, "pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 0.8}} for surface in surfaces]
        document = {"asset": {"version": "2.0", "generator": "worldgen"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes,
                    "materials": materials, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(binary)}]}
        text = json.dumps(document, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        with open(path, "wb") as handle:
            handle.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(text) + 8 + len(binary)))
            handle.write(struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(binary), b"BIN\0") + bytes(binary))
