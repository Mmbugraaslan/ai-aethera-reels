"""
Locate a usable Blender for PRO_REAL and print the exact command to run.

    python find_blender.py            # prints what it found + ready-to-copy command
    python find_blender.py --json     # machine-readable

Search order: $BLENDER env var → PATH → standard install folders
(Windows / macOS / Linux / Steam) → the `bpy` pip module.
If nothing is found:  pip install bpy   (needs the matching Python, e.g. 3.11 for
bpy 4.x, 3.13 for bpy 5.x)  or install Blender 4.2 LTS+ from blender.org.
"""
import glob
import json
import os
import platform
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def candidates():
    env = os.environ.get("BLENDER")
    if env:
        yield env
    w = shutil.which("blender")
    if w:
        yield w
    sysname = platform.system()
    pats = []
    if sysname == "Windows":
        for root in (os.environ.get("ProgramFiles", r"C:\Program Files"),
                     os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
            pats += [os.path.join(root, "Blender Foundation", "Blender*", "blender.exe"),
                     os.path.join(root, "Steam", "steamapps", "common", "Blender", "blender.exe")]
        pats.append(os.path.expandvars(r"%LOCALAPPDATA%\Programs\Blender Foundation\Blender*\blender.exe"))
    elif sysname == "Darwin":
        pats += ["/Applications/Blender*.app/Contents/MacOS/Blender",
                 os.path.expanduser("~/Applications/Blender*.app/Contents/MacOS/Blender")]
    else:
        pats += ["/usr/bin/blender", "/snap/bin/blender", "/opt/blender*/blender",
                 os.path.expanduser("~/blender*/blender")]
    found = []
    for p in pats:
        found += glob.glob(p)
    for p in sorted(found, reverse=True):  # newest version first
        yield p


def blender_version(exe):
    try:
        out = subprocess.run([exe, "-b", "--version"], capture_output=True, text=True,
                             timeout=60).stdout
        for line in out.splitlines():
            if line.startswith("Blender"):
                return line.strip()
    except Exception:
        return None
    return None


def main():
    result = {"mode": None}
    for exe in candidates():
        if os.path.exists(exe):
            v = blender_version(exe)
            if v:
                result = {"mode": "blender", "exe": exe, "version": v,
                          "command": f'"{exe}" -b -P "{os.path.join(HERE, "run_pipeline.py")}" '
                                     f'-- --scene alley --out pro_real_renders --device GPU'}
                break
    if result["mode"] is None:
        try:
            import bpy  # noqa
            result = {"mode": "bpy", "version": bpy.app.version_string,
                      "command": f'"{sys.executable}" "{os.path.join(HERE, "run_pipeline.py")}" '
                                 f'--scene alley --out pro_real_renders'}
        except ImportError:
            result = {"mode": None,
                      "hint": "Install Blender 4.2 LTS+ (blender.org) or `pip install bpy`."}
    if "--json" in sys.argv:
        print(json.dumps(result))
    else:
        for k, v in result.items():
            print(f"{k:8}: {v}")


if __name__ == "__main__":
    main()
