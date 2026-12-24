"""Builds the whole cast: people, animals and vehicles.

    uv run --with numpy worldgen/cast.py            everything
    uv run --with numpy worldgen/cast.py beasts     one group: customers, town, vendors, beasts or motors
    PORTRAIT_DIR=/tmp uv run --with numpy worldgen/cast.py portraits   fine models for the portrait studio

Writes game/assets/cast/*.glb and cast.json (scales, joints and sizes for the game).
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import beasts
import motors
import people
from meshkit import write_glb

OUT = Path(__file__).resolve().parents[1] / "game/assets/cast"


def build(job):
    group, file, name, spec, q = job
    if group in ("customers", "town", "vendors", "portraits"):
        return job[:3], people.person(spec, q).mesh(), dict(scale=spec.get("scale", 1.0), umbrella=bool(spec.get("umbrella")))
    if group == "beasts":
        fn, kw = beasts.BEASTS[name]
        c, rig = fn(**kw)
    else:
        c, rig = motors.MOTORS[name]()
        c.still = (0, 2, 3, 4, 5, 6)
    c.q = q
    c.pieces = [(s, h / q, *rest) for s, h, *rest in c.pieces]
    return job[:3], c.mesh(), rig


def jobs(groups):
    out = []
    if "customers" in groups:
        out += [("customers", "customers", k, s, 1.0) for k, s in people.CUSTOMERS.items()]
    if "portraits" in groups:  # fine enough for close-ups; not shipped
        out += [("portraits", "portraits", k, s, 1.9) for k, s in people.CUSTOMERS.items()]
    if "town" in groups:
        out += [("town", "town_" + t, f"{t}_{i}", s, .60) for t, l in people.TOWN.items() for i, s in enumerate(l)]
    if "vendors" in groups:
        out += [("vendors", "vendors", k, s, .75) for k, s in people.VENDORS.items()]
    if "beasts" in groups:
        out += [("beasts", "beasts", k, None, .85) for k in beasts.BEASTS]
    if "motors" in groups:
        out += [("motors", "motors", k, None, .72) for k in motors.MOTORS]
    return out


if __name__ == "__main__":
    groups = sys.argv[1:] or ["motors", "beasts", "customers", "town", "vendors"]
    table = OUT / "cast.json"
    data = json.loads(table.read_text()) if table.exists() else {}
    files = {}
    with ProcessPoolExecutor(12) as pool:
        for (group, file, name), mesh, info in pool.map(build, jobs(groups)):
            files.setdefault(file, {})[name] = mesh
            data.setdefault(group, {})[name] = info
            print(f"{name:14} {mesh.triangles():7d}")
    for file, meshes in files.items():
        path = Path(os.environ.get("PORTRAIT_DIR", "/tmp")) / "portraits.glb" if file == "portraits" else OUT / f"{file}.glb"
        write_glb(path, meshes, compact=True)
        print(file, round(path.stat().st_size / 1e6, 1), "MB")
    data.pop("portraits", None)
    table.write_text(json.dumps(data, indent=1))
