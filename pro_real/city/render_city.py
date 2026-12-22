"""
Render the shots of a city scene: beauty still + aux pass (depth, class id) + camera JSON.

    python render_city.py --scene mostar --out ../renders/mostar --tag golden \
        --cfg '{"time":"golden"}' --shots wide,terrace --res 720x1280 --samples 72
    add --scale 0.35 --samples 12 --no-aux for a quick framing check
"""
import argparse
import importlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "scenes"))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import citylib as C  # noqa: E402
import pro_real_lib as L  # noqa: E402


def pose(cam, shot, second=False):
    """second=True: the end-of-move viewpoint, shot["b"] = (truck, pedestal, dolly) in metres
    along the camera's own right / up / forward axes (rotation unchanged)."""
    cam.location = shot["loc"]
    d = Vector(shot["look"]) - Vector(shot["loc"])
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if second:
        bpy.context.view_layer.update()
        R = cam.matrix_world.to_3x3()
        tx, ty, dd = shot["b"]
        cam.location = Vector(shot["loc"]) + R @ Vector((tx, ty, -dd))
    cam.data.lens = shot["lens"]
    cam.data.dof.use_dof = False
    bpy.context.view_layer.update()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", default="a")
    ap.add_argument("--cfg", default="{}")
    ap.add_argument("--shots", default="")
    ap.add_argument("--res", default="720x1280")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--samples", type=int, default=72)
    ap.add_argument("--no-aux", action="store_true")
    ap.add_argument("--aux-only", action="store_true")
    ap.add_argument("--sky-only", action="store_true")
    ap.add_argument("--only-b", action="store_true", help="render only the second viewpoints")
    ap.add_argument("--skip-b", action="store_true")
    ap.add_argument("--exposure", type=float, default=None)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    mod = importlib.import_module(a.scene)
    w, h = [int(int(v) * a.scale) for v in a.res.split("x")]
    os.makedirs(a.out, exist_ok=True)
    cfg = json.loads(a.cfg)
    shots = [s for s in a.shots.split(",") if s] or list(mod.SHOTS)
    shots_def = {**mod.SHOTS, **cfg.pop("shots", {})}

    t0 = time.time()
    scene = L.reset_scene()
    info = mod.build(cfg)
    cam = info["camera"]
    print(f"[CITY] built {a.scene} in {time.time() - t0:.1f}s · {info.get('stats')}", flush=True)
    meta_path = os.path.join(a.out, f"{a.tag}.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    meta.update(scene=a.scene, cfg=cfg, sun=list(info.get("sun", (0, 1, 0.3))),
                water_z=info.get("water_z"), stats=info.get("stats"))
    meta.setdefault("shots", {})
    meta["chimneys"] = [list(map(float, c)) for c in getattr(sys.modules.get("real"), "chimneys", [])]

    if a.sky_only:
        # world-only plate (same camera, same view transform): lets the animator move the clouds
        for ob in scene.objects:
            if ob.type in ("MESH", "LIGHT", "CURVE", "FONT"):
                ob.hide_render = True
        L.setup_render(scene, res=(w, h), samples=24, denoise=False,
                       exposure=info.get("exposure", 0.0) if a.exposure is None else a.exposure,
                       look=info.get("look", "base"))
        for s in shots:
            pose(cam, shots_def[s])
            L.render_still(os.path.join(a.out, f"{a.tag}_{s}_sky.png"))
            print(f"[CITY] {s} sky", flush=True)
        return
    if not a.aux_only:
        L.setup_render(scene, res=(w, h), samples=a.samples, denoise=True,
                       exposure=info.get("exposure", 0.0) if a.exposure is None else a.exposure,
                       look=info.get("look", "base"), preview=True)
        for s in shots:
            for second in ((False, True) if shots_def[s].get("b") else (False,)):
                if (second and a.skip_b) or (not second and a.only_b):
                    continue
                pose(cam, shots_def[s], second)
                t1 = time.time()
                out = os.path.join(a.out, f"{a.tag}_{s}{'_b' if second else ''}.png")
                L.render_still(out)
                rec = dict(cam=C.camera_json(cam, (w, h)), file=os.path.basename(out),
                           seconds=round(time.time() - t1, 1))
                if second:
                    rec["off"] = list(shots_def[s]["b"])
                    meta["shots"].setdefault(s, {})["b"] = {**meta["shots"].get(s, {}).get("b", {}), **rec}
                else:
                    meta["shots"][s] = {**meta["shots"].get(s, {}), **rec}
                json.dump(meta, open(meta_path, "w"), indent=1)
                print(f"[CITY] {s}{' b' if second else ''} beauty {time.time() - t1:.1f}s -> {out}", flush=True)

    if not a.no_aux:
        import gc; gc.collect()
        C.aux_materials(info["M"])
        L.setup_render(scene, res=(w, h), samples=1, denoise=False, exposure=0.0, look="none")
        scene.view_settings.view_transform = "Raw"
        scene.cycles.use_adaptive_sampling = False
        scene.cycles.pixel_filter_type = "BOX"
        scene.cycles.filter_width = 0.01
        scene.cycles.max_bounces = 0
        for s in shots:
            for second in ((False, True) if shots_def[s].get("b") else (False,)):
                if (second and a.skip_b) or (not second and a.only_b):
                    continue
                pose(cam, shots_def[s], second)
                out = os.path.join(a.out, f"{a.tag}_{s}{'_b' if second else ''}_aux.png")
                L.render_still(out)
                tgt = meta["shots"].setdefault(s, {})
                if second:
                    tgt = tgt.setdefault("b", {})
                    tgt["off"] = list(shots_def[s]["b"])
                tgt["cam"] = C.camera_json(cam, (w, h))
                tgt["aux"] = os.path.basename(out)
                print(f"[CITY] {s}{' b' if second else ''} aux -> {out}", flush=True)
        json.dump(meta, open(meta_path, "w"), indent=1)
    print(f"[CITY] done in {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
