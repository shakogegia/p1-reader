#!/usr/bin/env python3
"""Render the studio images of the box: out/studio-closed.jpg, with the lid on,
out/studio-open.jpg, with the lid lying upside down beside it,
out/studio-exploded.jpg, with the board and lid lifted out of the base, and
out/studio-cutaway.jpg, with the front of the box and lid cut away.

The shapes come from out/viewer.html, so run `tools/build.py viewer` first if
the model changed. Rendering uses Blender's Cycles, as a Python module:

    pip install bpy        # its version has to match your Python version

Usage: python3 tools/studio.py [closed] [open] [exploded] [cutaway] [--draft]   (default: all)
"""
import base64, json, math, pathlib, re, sys

import bpy
import numpy as np
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
FLOOR = -1.6  # underside of the box; the model has z = 0 inside the box

# Per image: camera position, the point it looks at, and the lens in mm
SHOTS = {
    "closed": ((-118, -138, 92), (31, 17, 8), 64),
    "open": ((-92, -165, 150), (30, -4, 5), 62),
    "exploded": ((-122, -160, 140), (25, 14, 29), 58),
    "cutaway": ((-52, -190, 72), (31, 10, 8), 92),
}
LIFT = {"board": 25, "lid": 48}  # how far the parts rise in the exploded image, in mm
CUT = 9  # the cutaway image drops the box and lid in front of this y


def load_parts():
    html = (OUT / "viewer.html").read_text()
    parts = json.loads(re.search(r"const PARTS = (\[.*\]);", html).group(1))
    meshes = {}
    for p in parts:
        v = np.frombuffer(base64.b64decode(p["pos"]), "<f4").reshape(-1, 3)
        v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], axis=1)  # three.js y-up back to z-up
        f = np.frombuffer(base64.b64decode(p["idx"]), "<u4").reshape(-1, 3)
        meshes[p["name"]] = (v, f, p["colour"])
    return meshes


def linear(hex_colour):
    c = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*[x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c], 1)


def material(name, colour, rough=0.5, metal=0.0, bevel=0.15, layers=False):
    """A plain material with softened edges and, for prints, faint layer lines."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = linear(colour)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    edge = n.new("ShaderNodeBevel")
    edge.inputs["Radius"].default_value = bevel
    normal = edge.outputs["Normal"]
    if layers:
        coord = n.new("ShaderNodeTexCoord")
        wave = n.new("ShaderNodeTexWave")
        wave.bands_direction = "Z"
        wave.inputs["Scale"].default_value = math.pi / 10 / 0.2  # one band per 0.2 mm layer
        link(coord.outputs["Object"], wave.inputs["Vector"])
        bump = n.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.25
        bump.inputs["Distance"].default_value = 0.03
        link(wave.outputs["Fac"], bump.inputs["Height"])
        link(normal, bump.inputs["Normal"])
        normal = bump.outputs["Normal"]
    link(normal, b.inputs["Normal"])
    return m


def add_mesh(name, verts, faces, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def add_box(name, lo, hi, mat):
    v = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return add_mesh(name, v, f, mat)


def cut_front(ob, y, mat):
    """Cut away everything in front of y, and give the cut faces their own material."""
    cutter = add_box("cutter", (-100, -100, -100), (200, y, 200), mat)
    cutter.hide_render = True
    mod = ob.modifiers.new("cut", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cutter
    mod.material_mode = "TRANSFER"


def add_cable(verts, mat):
    """The flat cable, carried on past the model's stub, down onto the table."""
    lo, hi = verts.min(0), verts.max(0)
    w, t = hi[1] - lo[1], hi[2] - lo[2]
    y, z = (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2
    rest = FLOOR + t / 2
    path = [(lo[0], y, z), (46, y, z), (54, y, z - 0.4), (68, y + 0.5, rest + 1), (82, y + 3, rest),
            (104, y + 11, rest), (130, y + 27, rest), (160, y + 52, rest), (200, y + 92, rest), (280, y + 180, rest),
            (420, y + 340, rest), (700, y + 660, rest)]
    r = t / 2 - 0.01
    ring = [(sx * (w / 2 - r) + r * math.cos(a), r * math.sin(a))
            for sx, start in ((1, -90), (-1, 90)) for a in (math.radians(start + i * 15) for i in range(13))]
    pts = [Vector(p) for p in path]
    line = []
    for i in range(len(pts) - 1):  # Catmull-Rom through the points
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for k in range(24):
            s = k / 24
            line.append(0.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s * s
                               + (3 * b - a - 3 * c + d) * s ** 3))
    v, f, n = [], [], len(ring)
    for i, p in enumerate(line):
        along = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
        side = Vector((-along.y, along.x, 0)).normalized()
        up = along.cross(side)
        v += [tuple(p + side * a + up * b) for a, b in ring]
        if i:
            f += [((i - 1) * n + j, (i - 1) * n + (j + 1) % n, i * n + (j + 1) % n, i * n + j) for j in range(n)]
    f += [tuple(range(n))]
    ob = add_mesh("cable", v, f, mat)
    ob.data.shade_smooth()


def add_board(parts, lift=0):
    look = {"pcb": (0.35, 0), "usb": (0.3, 1), "pads": (0.3, 1), "joints": (0.25, 1),
            "resistor": (0.5, 0), "resistor-legs": (0.45, 0)}
    for name, (v, f, colour) in parts.items():
        if name in look or name.startswith("wire"):
            rough, metal = look.get(name, (0.45, 0))
            add_mesh(name, v + (0, 0, lift), f, material(name, colour, rough, metal, bevel=0.08))
    # The radio module: its own small board, the metal can and the antenna trace
    v = parts["esp"][0] + (0, 0, lift)
    lo, hi = v.min(0), v.max(0)
    cy, top = (lo[1] + hi[1]) / 2, lo[2] + 0.8
    add_box("module", lo, (hi[0], hi[1], top), material("module", "#15202b", 0.4))
    add_box("can", (lo[0] + 1, cy - 6, top), (lo[0] + 16, cy + 6, hi[2]), material("can", "#c4c7ca", 0.32, 1, 0.3))
    gold = material("trace", "#c8a648", 0.3, 1, 0.02)
    x0, x1, y0 = lo[0] + 17.5, hi[0] - 0.8, cy - 6.5
    for i in range(7):
        y = y0 + i * 2.1
        add_box("trace", (x0, y, top), (x1, y + 0.5, top + 0.04), gold)
        if i < 6:
            x = x1 - 0.5 if i % 2 == 0 else x0
            add_box("trace", (x, y + 0.5, top), (x + 0.5, y + 2.1, top + 0.04), gold)


def light(name, pos, target, size, watts):
    d = bpy.data.lights.new(name, "AREA")
    d.size, d.energy = size, watts
    ob = bpy.data.objects.new(name, d)
    ob.location = pos
    ob.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(ob)


def render(shot, draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    parts = load_parts()
    pla = material("pla", "#d9d6cf", 0.62, layers=True)

    base = add_mesh("base", *parts["base"][:2], pla)
    v, f, _ = parts["lid"]
    if shot == "open":  # turned over, top face on the table, in front of the box
        v = v * (1, -1, -1)
        v = v + (6, -12 - v[:, 1].max(), FLOOR - v[:, 2].min())
    if shot == "exploded":
        v = v + (0, 0, LIFT["lid"])
    lid = add_mesh("lid", v, f, pla)
    if shot == "open":
        a, c = math.radians(-9), Vector(((v.min(0) + v.max(0)) / 2).tolist())
        lid.rotation_euler.z = a
        lid.location = c - lid.rotation_euler.to_matrix() @ c
    if shot == "cutaway":
        section = material("section", "#e39a66", 0.6)
        cut_front(base, CUT, section)
        cut_front(lid, CUT, section)
    add_board(parts, LIFT["board"] if shot == "exploded" else 0)
    add_cable(parts["cable"][0], material("cable", "#202020", 0.45))

    s = 3000
    add_mesh("table", [(-s, -s, FLOOR), (s, -s, FLOOR), (s, s, FLOOR), (-s, s, FLOOR)], [(0, 1, 2, 3)],
             material("table", "#7f9296", 0.95))

    pos, target, lens = SHOTS[shot]
    light("key", (-170, 60, 230), (22, 10, 10), 90, 1000000)
    light("fill", (-60, -300, 130), (22, 10, 10), 220, 110000)
    light("rim", (240, 160, 160), (22, 10, 10), 120, 300000)
    if shot == "cutaway":  # a low light from the front, to see into the box
        light("inside", (0, -170, 30), (22, 14, 8), 60, 60000)
    scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 0.98, 0.95, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.3

    cam = bpy.data.cameras.new("camera")
    cam.lens, cam.clip_end = lens, 10000
    ob = bpy.data.objects.new("camera", cam)
    ob.location = pos
    ob.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(ob)
    scene.camera = ob

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12 if draft else 64
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 2100, 1400
    scene.render.resolution_percentage = 30 if draft else 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    scene.render.filepath = str(OUT / f"studio-{shot}.jpg")
    bpy.ops.render.render(write_still=True)
    print(f"wrote out/studio-{shot}.jpg")


if __name__ == "__main__":
    args = sys.argv[1:]
    for shot in [a for a in args if a in SHOTS] or list(SHOTS):
        render(shot, "--draft" in args)
