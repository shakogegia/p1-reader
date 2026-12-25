#!/usr/bin/env python3
"""Build out/viewer.html: a self-contained 3D viewer of the assembled enclosure.

Each part is exported from enclosure.scad in assembly coordinates, turned so
that up is +y as three.js expects, packed as base64 vertex and index arrays,
and embedded in one HTML file.
Usage: python3 tools/viewer.py
"""
import base64, json, pathlib
import numpy as np

from build import scad

ROOT = pathlib.Path(__file__).resolve().parent.parent
PARTS = {  # name: (module call, colour, explode factor upward, group)
    "base": ("base();", "#d9d6cf", 0.0, "box"),
    "lid": ("lid();", "#d9d6cf", 1.6, "lid"),
    "pcb": ("pcb_standin();", "#1f4e8c", 0.8, "board"),
    "esp": ("esp_standin();", "#b9bcc0", 0.8, "board"),
    "usb": ("usb_standin();", "#b9bcc0", 0.8, "board"),
    "pads": ("pads_standin();", "#c8a648", 0.8, "board"),
    "joints": ("joints_standin();", "#c4c7ca", 0.8, "board"),
    "wire-5v": ("wire_standin(0);", "#c0392b", 0.8, "board"),
    "wire-g": ("wire_standin(1);", "#2a2a2a", 0.8, "board"),
    "wire-rx": ("wire_standin(2);", "#e0b020", 0.8, "board"),
    "resistor": ("resistor_standin();", "#d8b98a", 0.8, "board"),
    "resistor-legs": ("resistor_legs_standin();", "#e07a20", 0.8, "board"),
    "cable": ("cable_standin();", "#202020", 0.0, "cable"),
}


def export(call):
    data = scad("binstl", ['part="none"'], extra=call)
    n = int.from_bytes(data[80:84], "little")
    tris = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]),
                         count=n, offset=84)["v"].reshape(-1, 3)
    tris = np.stack([tris[:, 0], tris[:, 2], -tris[:, 1]], axis=1)  # OpenSCAD z-up to three.js y-up
    verts, idx = np.unique(np.round(tris, 4), axis=0, return_inverse=True)
    return {"pos": base64.b64encode(verts.astype("<f4").tobytes()).decode(),
            "idx": base64.b64encode(idx.astype("<u4").ravel().tobytes()).decode()}


parts = []
for name, (call, colour, ex, group) in PARTS.items():
    parts.append({"name": name, "colour": colour, "explode": ex, "group": group, **export(call)})
    print(f"exported {name}")

html = (ROOT / "tools" / "viewer.html").read_text().replace("/*PARTS*/[]", json.dumps(parts))
out = ROOT / "out" / "viewer.html"
out.write_text(html)
print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB)")
