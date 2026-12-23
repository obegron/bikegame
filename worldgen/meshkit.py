"""Tiny mesh builder and GLB writer used by every kit.

Author in Godot space: X right, Y up, fronts face +Z, metres. Materials are only
names; the game maps each name to a painted shader. Vertex colour is a multiplier,
except on `paint`, `cloth` and `glow`, where it is the actual colour.
"""
import json
import math
import struct
from pathlib import Path

import numpy as np

UP = np.array([0.0, 1.0, 0.0])


def hexc(h):
    h = h.lstrip("#")
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def T(x=0, y=0, z=0):
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def R(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    m[i, i] = m[j, j] = c
    m[i, j], m[j, i] = -s, s
    return m


def S(x, y=None, z=None):
    return np.diag([x, x if y is None else y, x if z is None else z, 1.0])


class Mesh:
    def __init__(self):
        self.parts = {}
        self.m = np.eye(4)
        self.stack = []

    def __call__(self, matrix):
        """with mesh(T(..) @ R(..)): — nested transforms."""
        self._next = matrix
        return self

    def __enter__(self):
        self.stack.append(self.m)
        self.m = self.m @ self._next
        return self

    def __exit__(self, *_):
        self.m = self.stack.pop()

    def poly(self, pts, mat, col=(1, 1, 1), uv=None, normals=None, alpha=1.0):
        p = np.asarray(pts, float) @ self.m[:3, :3].T + self.m[:3, 3]
        if np.linalg.det(self.m[:3, :3]) < 0:
            p = p[::-1]
            uv = None if uv is None else uv[::-1]
            normals = None if normals is None else normals[::-1]
        n = np.zeros(3)
        for i in range(len(p)):  # Newell: robust for thin or concave outlines
            a, b = p[i], p[(i + 1) % len(p)]
            n += np.cross(a, b)
        ln = np.linalg.norm(n)
        if ln < 1e-9:
            return
        n /= ln
        if uv is None:
            if abs(n[1]) > 0.95:
                uv = p[:, [0, 2]]
            else:
                t = np.cross(UP, n)
                t /= np.linalg.norm(t)
                b = np.cross(n, t)
                uv = np.stack([p @ t, -(p @ b)], 1)
        if normals is None:
            nn = np.repeat(n[None], len(p), 0)
        else:
            nn = np.asarray(normals, float) @ self.m[:3, :3].T
            nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        col = np.asarray(col, float)
        cc = np.repeat(col[None], len(p), 0) if col.ndim == 1 else col
        if cc.shape[1] == 3:
            cc = np.hstack([cc, np.full((len(p), 1), alpha)])
        d = self.parts.setdefault(mat, {"p": [], "n": [], "u": [], "c": [], "i": [], "k": 0})
        d["p"].append(p); d["n"].append(nn); d["u"].append(np.asarray(uv, float)); d["c"].append(cc)
        k = d["k"]
        d["i"].append(np.array([[k, k + j, k + j + 1] for j in range(1, len(p) - 1)]))
        d["k"] += len(p)

    def box(self, c, s, mat, col=(1, 1, 1), ch=0.0, skip=""):
        """Centre, size. ch chamfers the edges. skip drops faces: any of 'xXyYzZ'."""
        x, y, z = np.asarray(s) / 2.0
        with self(T(*c)):
            if ch <= 0:
                F = {
                    "X": [(x, -y, z), (x, -y, -z), (x, y, -z), (x, y, z)],
                    "x": [(-x, -y, -z), (-x, -y, z), (-x, y, z), (-x, y, -z)],
                    "Y": [(-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z)],
                    "y": [(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z)],
                    "Z": [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)],
                    "z": [(x, -y, -z), (-x, -y, -z), (-x, y, -z), (x, y, -z)],
                }
                for k, f in F.items():
                    if k not in skip:
                        self.poly(f, mat, col)
                return
            h = min(ch, x * 0.9, y * 0.9, z * 0.9)
            a, b, d = x - h, y - h, z - h
            for sx in (-1, 1):
                self._out([(sx * x, -b, -d), (sx * x, b, -d), (sx * x, b, d), (sx * x, -b, d)], (sx, 0, 0), mat, col)
                self._out([(-a, sx * y, -d), (a, sx * y, -d), (a, sx * y, d), (-a, sx * y, d)], (0, sx, 0), mat, col)
                self._out([(-a, -b, sx * z), (a, -b, sx * z), (a, b, sx * z), (-a, b, sx * z)], (0, 0, sx), mat, col)
                for sy in (-1, 1):
                    self._out([(sx * x, sy * b, -d), (sx * x, sy * b, d), (sx * a, sy * y, d), (sx * a, sy * y, -d)], (sx, sy, 0), mat, col)
                    self._out([(sx * x, -b, sy * d), (sx * x, b, sy * d), (sx * a, b, sy * z), (sx * a, -b, sy * z)], (sx, 0, sy), mat, col)
                    self._out([(-a, sx * y, sy * d), (a, sx * y, sy * d), (a, sx * b, sy * z), (-a, sx * b, sy * z)], (0, sx, sy), mat, col)
                    for sz in (-1, 1):
                        self._out([(sx * x, sy * b, sz * d), (sx * a, sy * y, sz * d), (sx * a, sy * b, sz * z)], (sx, sy, sz), mat, col)

    def _out(self, pts, direction, mat, col):
        p = np.asarray(pts, float)
        n = np.cross(p[1] - p[0], p[2] - p[0])
        self.poly(p if n @ np.asarray(direction, float) > 0 else p[::-1], mat, col)

    def prism(self, outline, z0, z1, mat, col=(1, 1, 1), side_mat=None):
        """Extrude a CCW XY outline from z0 (back) to z1 (front)."""
        front = [(x, y, z1) for x, y in outline]
        back = [(x, y, z0) for x, y in outline][::-1]
        self.poly(front, mat, col)
        self.poly(back, mat, col)
        for i in range(len(outline)):
            a, b = outline[i], outline[(i + 1) % len(outline)]
            self.poly([(a[0], a[1], z1), (a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1)], side_mat or mat, col)

    def lathe(self, profile, mat, col=(1, 1, 1), n=12, smooth=True, squash=1.0):
        """Revolve [(radius, y), ...] listed bottom to top."""
        ang = np.linspace(0, 2 * math.pi, n + 1)
        for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
            slope = np.array([y1 - y0, r0 - r1])
            slope = slope / max(np.linalg.norm(slope), 1e-9)
            for a, b in zip(ang, ang[1:]):
                q = [(r0 * math.sin(a), y0, r0 * math.cos(a) * squash), (r0 * math.sin(b), y0, r0 * math.cos(b) * squash),
                     (r1 * math.sin(b), y1, r1 * math.cos(b) * squash), (r1 * math.sin(a), y1, r1 * math.cos(a) * squash)]
                nn = [(math.sin(t) * slope[0], slope[1], math.cos(t) * slope[0]) for t in (a, b, b, a)]
                rm = max(r0, r1)
                uv = [(a * rm, -y0), (b * rm, -y0), (b * rm, -y1), (a * rm, -y1)]
                if r1 < 1e-5:
                    q, nn, uv = q[:3], nn[:3], uv[:3]
                elif r0 < 1e-5:
                    q, nn, uv = [q[0], q[2], q[3]], [nn[0], nn[2], nn[3]], [uv[0], uv[2], uv[3]]
                self.poly(q, mat, col, uv=uv, normals=nn if smooth else None)

    def tube(self, pts, radii, mat, col=(1, 1, 1), n=7):
        """A tapered tube through 3D points."""
        pts = np.asarray(pts, float)
        radii = np.broadcast_to(radii, len(pts))
        rings, normals = [], []
        tang = np.gradient(pts, axis=0)
        u = None
        for p, t, r in zip(pts, tang, radii):
            t = t / max(np.linalg.norm(t), 1e-9)
            if u is None:  # then carry the frame along the curve so it never flips
                u = np.eye(3)[int(np.argmin(np.abs(t)))]
            u = u - t * (u @ t)
            u /= np.linalg.norm(u)
            v = np.cross(t, u)
            a = np.linspace(0, 2 * math.pi, n + 1)[:, None]
            d = np.cos(a) * u + np.sin(a) * v
            rings.append(p + d * r); normals.append(d)
        length = 0.0
        for k in range(len(pts) - 1):
            step = np.linalg.norm(pts[k + 1] - pts[k])
            for j in range(n):
                w = 2 * math.pi * max(radii[k], radii[k + 1]) / n
                self.poly([rings[k][j], rings[k][j + 1], rings[k + 1][j + 1], rings[k + 1][j]], mat, col,
                          uv=[(j * w, -length), ((j + 1) * w, -length), ((j + 1) * w, -length - step), (j * w, -length - step)],
                          normals=[normals[k][j], normals[k][j + 1], normals[k + 1][j + 1], normals[k + 1][j]])
            length += step

    def warp(self, fn):
        """Bend finished vertices, e.g. to make a house pleasantly crooked."""
        for d in self.parts.values():
            d["p"] = [fn(p) for p in d["p"]]

    def merge(self, other):
        for mat, o in other.parts.items():
            d = self.parts.setdefault(mat, {"p": [], "n": [], "u": [], "c": [], "i": [], "k": 0})
            for p in o["p"]:
                d["p"].append(p @ self.m[:3, :3].T + self.m[:3, 3])
            for n in o["n"]:
                d["n"].append(n @ self.m[:3, :3].T)
            d["u"] += o["u"]; d["c"] += o["c"]
            d["i"] += [i + d["k"] for i in o["i"]]
            d["k"] += o["k"]

    def bounds(self):
        p = np.concatenate([np.concatenate(d["p"]) for d in self.parts.values()])
        return p.min(0), p.max(0)

    def triangles(self):
        return sum(sum(len(i) for i in d["i"]) for d in self.parts.values())


def write_glb(path, meshes, compact=False):
    """meshes: {name: Mesh}. One node and mesh per entry, one primitive per material."""
    blob, views, accessors, materials, gmeshes, nodes = bytearray(), [], [], [], [], []
    ids = {}

    def accessor(a, ctype, kind, target, bounds=False):
        while len(blob) % 4:
            blob.append(0)
        raw = a.tobytes()
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(raw), "target": target})
        blob.extend(raw)
        e = {"bufferView": len(views) - 1, "componentType": ctype, "count": len(a) if kind != "SCALAR" else a.size, "type": kind}
        if ctype == 5123:
            e["normalized"] = True
        if bounds:
            e["min"], e["max"] = a.min(0).tolist(), a.max(0).tolist()
        accessors.append(e)
        return len(accessors) - 1

    for name, mesh in meshes.items():
        prims = []
        for mat, d in sorted(mesh.parts.items()):
            if mat not in ids:
                ids[mat] = len(materials)
                materials.append({"name": mat, "doubleSided": mat in ("leaf", "cloth"), "pbrMetallicRoughness": {"metallicFactor": 0}})
            n = np.concatenate(d["n"])
            n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            prims.append({"attributes": {
                "POSITION": accessor(np.concatenate(d["p"]).astype("<f4"), 5126, "VEC3", 34962, True),
                "NORMAL": accessor(n.astype("<f4"), 5126, "VEC3", 34962),
                "TEXCOORD_0": accessor(np.concatenate(d["u"]).astype("<f4"), 5126, "VEC2", 34962),
                "COLOR_0": accessor((np.clip(np.concatenate(d["c"]), 0, 1) * 65535).round().astype("<u2"), 5123, "VEC4", 34962) if compact
                else accessor(np.clip(np.concatenate(d["c"]), 0, 1).astype("<f4"), 5126, "VEC4", 34962),
            }, "indices": accessor(np.concatenate(d["i"]).astype("<u4").reshape(-1), 5125, "SCALAR", 34963), "material": ids[mat]})
        gmeshes.append({"name": name, "primitives": prims})
        nodes.append({"name": name, "mesh": len(gmeshes) - 1})
    while len(blob) % 4:
        blob.append(0)
    doc = {"asset": {"version": "2.0", "generator": "bikegame worldgen"}, "scene": 0,
           "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": gmeshes, "materials": materials,
           "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(blob), 0x004E4942) + bytes(blob))
