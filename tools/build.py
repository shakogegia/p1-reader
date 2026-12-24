#!/usr/bin/env python3
"""Rebuild out/ from enclosure.scad: STLs, sliced 3MFs, renders and the viewer.

Needs OpenSCAD with the Manifold backend (the `openscad-nightly` snap works)
and Bambu Studio (the `bambu-studio` snap works). Snap apps cannot read hidden
folders or /tmp, so OpenSCAD reads the model on stdin and writes to stdout,
and Bambu Studio slices in its own snap folder.

Usage: python3 tools/build.py [stl] [3mf] [png] [viewer] [fit]   (default: all but fit)

3mf also writes out/p1-reader.3mf: base and lid together on one plate.

fit builds out/fit-test/usb: the USB end of the base, to check the board and
your USB cable fit before printing the whole box.
"""
import json, os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
PARTS = ["base", "lid"]

# Bambu Studio presets, and the settings changed from them for each part.
PROFILES = pathlib.Path(os.environ.get(
    "BAMBU_PROFILES", "/snap/bambu-studio/current/opt/bambu-studio/resources/profiles/BBL"))
MACHINE = "Bambu Lab A1 0.4 nozzle"
PROCESS = "0.20mm Standard @BBL A1"
FILAMENT = "SUNLU PLA Matte @BBL A1"
SETTINGS = {
    "base": {"wall_loops": "3"},
    "lid": {"wall_loops": "3"},
    "usb": {"wall_loops": "3"},
}

# Renders: (file, part, camera eye x,y,z relative to the model centre)
VIEWS = [
    ("view-assembly.png", "assembly", (-120, -150, 110)),
    ("view-cable-end.png", "assembly", (170, -110, 90)),
    ("view-exploded.png", "exploded", (-130, -170, 120)),
    ("view-cutaway.png", "cutaway", (-40, 200, 60)),
]


def find(*names):
    for n in names:
        if shutil.which(n):
            return shutil.which(n)
    sys.exit(f"none of {names} found")


def scad(fmt, defines=(), extra="", args=()):
    """Run OpenSCAD on enclosure.scad (plus `extra` source) and return the output bytes."""
    src = (ROOT / "enclosure.scad").read_text() + "\n" + extra + "\n"
    cmd = [find("openscad", "openscad-nightly"), "--backend=Manifold", *args]
    for d in defines:
        cmd += ["-D", d]
    cmd += ["--export-format", fmt, "-o", "-", "-"]
    if fmt == "png" and not os.environ.get("DISPLAY"):
        cmd = [find("xvfb-run"), "-a", "-s", "-screen 0 1600x1200x24"] + cmd
    r = subprocess.run(cmd, input=src.encode(), capture_output=True)
    if r.returncode or not r.stdout:
        sys.exit(f"openscad failed ({' '.join(defines)}):\n{r.stderr.decode()[-3000:]}")
    return r.stdout


def stl(part, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(scad("asciistl", [f'part="{part}"']))
    print(f"wrote {path.relative_to(ROOT)}")


def preset(kind, name):
    """A system preset with its `inherits` chain merged in."""
    for f in (PROFILES / kind).rglob("*.json"):
        d = json.loads(f.read_text())
        if d.get("name") == name:
            if d.get("inherits"):
                d = {**preset(kind, d["inherits"]), **d}
            d.pop("inherits", None)
            return d
    sys.exit(f"preset {kind}/{name} not found in {PROFILES}")


def slice3mf(stl_path, part, dest):
    """Slice one STL, or several onto one plate (a list of (stl, name)), to dest."""
    stls = stl_path if isinstance(stl_path, list) else [(stl_path, part)]
    bambu = find("bambu-studio", "BambuStudio")
    snapdir = pathlib.Path.home() / "snap" / "bambu-studio" / "common"
    stage = pathlib.Path(tempfile.mkdtemp(dir=snapdir if "/snap/" in bambu else None))
    try:
        files = {"m.json": preset("machine", MACHINE), "p.json": preset("process", PROCESS),
                 "f.json": preset("filament", FILAMENT)}
        for key, val in SETTINGS.get(part, {}).items():
            d = next((d for d in files.values() if key in d), files["p.json"])
            d[key] = [val] if isinstance(d.get(key), list) else val
        for n, d in files.items():
            d["from"] = "system"
            (stage / n).write_text(json.dumps(d, indent=1))
        for src, name in stls:
            shutil.copy(src, stage / f"{name}.stl")
        r = subprocess.run([bambu, "--arrange", "1", "--orient", "0", "--load-settings", "m.json;p.json",
                            "--load-filaments", "f.json", "--slice", "0", "--export-3mf", "out.3mf", *(f"{n}.stl" for _, n in stls)],
                           cwd=stage, capture_output=True, timeout=1800)
        res = json.loads((stage / "result.json").read_text())
        if res.get("return_code") != 0 or not (stage / "out.3mf").exists():
            sys.exit(f"slicing {part} failed: {res.get('error_string')}\n{r.stdout.decode()[-2000:]}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(stage / "out.3mf", dest)
        plate = res["sliced_plates"][0]
        mins = plate["total_predication"] / 60
        grams = sum(f.get("total_used_g", 0) for f in plate.get("filaments", []))
        print(f"wrote {dest.relative_to(ROOT)} ({mins:.0f} min" + (f", {grams:.0f} g)" if grams else ")"))
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def renders():
    for name, part, eye in VIEWS:
        cam = ",".join(str(v) for v in (*eye, 0, 0, 0))
        png = scad("png", [f'part="{part}"'],
                   args=["--render", "--imgsize=1400,1100", f"--camera={cam}", "--viewall", "--autocenter",
                         "--colorscheme=Tomorrow", "--projection=p"])
        (OUT / name).write_bytes(png)
        print(f"wrote out/{name}")


def main(steps):
    OUT.mkdir(exist_ok=True)
    if "stl" in steps:
        for p in PARTS:
            stl(p, OUT / f"{p}.stl")
    if "3mf" in steps:
        for p in PARTS:
            slice3mf(OUT / f"{p}.stl", p, OUT / f"{p}.3mf")
        slice3mf([(OUT / f"{p}.stl", p) for p in PARTS], "base", OUT / "p1-reader.3mf")
    if "png" in steps:
        renders()
    if "viewer" in steps:
        subprocess.run([sys.executable, str(ROOT / "tools" / "viewer.py")], check=True)
    if "fit" in steps:
        stl("fit", OUT / "fit-test" / "usb.stl")
        slice3mf(OUT / "fit-test" / "usb.stl", "usb", OUT / "fit-test" / "usb.3mf")


if __name__ == "__main__":
    main(sys.argv[1:] or ["stl", "3mf", "png", "viewer"])
