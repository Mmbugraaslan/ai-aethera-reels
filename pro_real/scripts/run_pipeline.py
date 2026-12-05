"""
PRO_REAL pipeline runner — renders a scene layer by layer (stages 0..8).

Inside Blender (recommended on your own PC, uses GPU):
    blender -b -P run_pipeline.py -- --scene alley --out renders --res 1080x1920 --device GPU

With the pip `bpy` module (headless servers / CI):
    python run_pipeline.py --scene alley --out renders --preview

Outputs:  <out>/stage_0_naive.png … stage_7_rain.png, stage_8_post.png,
          <out>/manifest.json   (timings + settings),
          <out>/alley_final.blend  (with --save-blend)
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


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    ap = argparse.ArgumentParser(description="PRO_REAL layered render pipeline")
    ap.add_argument("--scene", default="alley", help="module in scripts/scenes/")
    ap.add_argument("--out", default="pro_real_renders")
    ap.add_argument("--stages", default="0-8",
                    help="e.g. 0-8, 7, 1,4,7  (8 = post, needs stage 7 image)")
    ap.add_argument("--res", default="1080x1920")
    ap.add_argument("--samples", type=int, default=0, help="0 = auto per stage")
    ap.add_argument("--engine", default="cycles", choices=["cycles", "eevee"])
    ap.add_argument("--device", default="CPU", choices=["CPU", "GPU"])
    ap.add_argument("--preview", action="store_true",
                    help="fast settings: 40%% res, low samples (for checking layout)")
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--save-blend", action="store_true")
    ap.add_argument("--post-strength", type=float, default=1.0)
    ap.add_argument("--cfg", default="", help='JSON overrides, e.g. \'{"fog_density":0.06}\'')
    ap.add_argument("--skip-existing", action="store_true")
    return ap.parse_args(argv)


def parse_stages(s):
    out = set()
    for part in s.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out.update(range(int(a), int(b) + 1))
        elif part:
            out.add(int(part))
    return sorted(out)


AUTO_SAMPLES = {0: 8, 1: 64, 2: 64, 3: 96, 4: 128, 5: 192, 6: 256, 7: 256}
PREVIEW_SAMPLES = {0: 4, 1: 16, 2: 16, 3: 24, 4: 32, 5: 48, 6: 64, 7: 64}


def main():
    args = parse_args()
    import bpy  # noqa: F401  (fails clearly if not inside Blender / no bpy)
    import pro_real_lib as L
    from pro_real_lib import STAGE_NAMES

    scene_mod = importlib.import_module(args.scene)
    stages = parse_stages(args.stages)
    os.makedirs(args.out, exist_ok=True)
    rx, ry = (int(v) for v in args.res.lower().split("x"))
    if args.preview:
        rx, ry = int(rx * 0.4) // 2 * 2, int(ry * 0.4) // 2 * 2
    cfg = json.loads(args.cfg) if args.cfg else {}

    manifest_path = os.path.join(args.out, "manifest.json")
    manifest = {}
    if os.path.exists(manifest_path):
        try:
            manifest = json.load(open(manifest_path))
        except ValueError:
            manifest = {}
    manifest.update(scene=args.scene, res=[rx, ry], engine=args.engine,
                    blender=bpy.app.version_string)
    manifest.setdefault("stages", {})

    def path_for(s):
        return os.path.join(args.out, f"stage_{s}_{STAGE_NAMES[s]}.png")

    for s in stages:
        out = path_for(s)
        if args.skip_existing and os.path.exists(out):
            print(f"[PRO_REAL] skip stage {s} (exists)")
            continue
        t0 = time.time()
        if s == 8:
            src = path_for(7)
            if not os.path.exists(src):
                raise SystemExit("stage 8 needs stage 7 — add 7 to --stages")
            import finish
            finish.finish(src, out, strength=args.post_strength)
        else:
            print(f"[PRO_REAL] building stage {s} · {STAGE_NAMES[s]}")
            scene = L.reset_scene()
            info = scene_mod.build(s, cfg) or {}
            samples = args.samples or (PREVIEW_SAMPLES if args.preview else AUTO_SAMPLES)[s]
            L.setup_render(scene, res=(rx, ry), samples=samples, engine=args.engine,
                           device=args.device, denoise=(s != 0),
                           exposure=info.get("exposure", 0.0),
                           look="base", threads=args.threads, preview=args.preview)
            if s == 0:  # flat toy colours must stay exactly as picked
                scene.view_settings.view_transform = "Standard"
                scene.view_settings.look = "None"
            print(f"[PRO_REAL] rendering stage {s} @ {rx}x{ry}, {samples} spp")
            L.render_still(out)
            if args.save_blend and s == max(x for x in stages if x < 8):
                L.save_blend(os.path.join(args.out, f"{args.scene}_final.blend"))
        dt = time.time() - t0
        manifest["stages"][str(s)] = dict(name=STAGE_NAMES[s], file=os.path.basename(out),
                                          seconds=round(dt, 1))
        json.dump(manifest, open(manifest_path, "w"), indent=2)
        print(f"[PRO_REAL] stage {s} done in {dt:.1f}s -> {out}")
    print("[PRO_REAL] all done:", args.out)


if __name__ == "__main__":
    main()
