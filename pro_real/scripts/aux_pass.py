"""
Auxiliary pass for the 2.5D animator: one 16-bit PNG with
    R = camera view-Z depth / 60 m   (0 = sky)
    G = world height Z / 12 m
    B = practical mask (1.0 neon/sign/LED/cross/pole, 0.6 lantern glass/bulbs,
        0.3 lit windows, 0 everything else)
Same camera and geometry as the stage renders, so it lines up pixel-perfect.

    python aux_pass.py --variant kafic --out ../renders/r11_kafic_3d/aux.png --res 720x1280
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "scenes"))

import bpy  # noqa: E402

import pro_real_lib as L  # noqa: E402
import sarajevo_shop as S  # noqa: E402

CLASS = {"neon": 1.0, "neon_sub": 1.0, "led": 1.0, "cross": 1.0, "pole": 1.0,
         "lamp_glass": 0.6, "bulb": 0.6, "shop_glass": 0.3, "glass_warm": 0.3}


def aux_material(cls):
    name = f"AUX_{cls:.2f}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat, nb = L.new_material(name)
    cam = nb.new("ShaderNodeCameraData")
    sep = nb.new("ShaderNodeSeparateXYZ")
    nb.l.new(nb.position(), sep.inputs[0])
    comb = nb.new("ShaderNodeCombineColor")
    nb.l.new(nb.math("DIVIDE", cam.outputs["View Z Depth"], 60.0), comb.inputs[0])
    nb.l.new(nb.math("DIVIDE", sep.outputs["Z"], 12.0), comb.inputs[1])
    comb.inputs[2].default_value = cls
    nb.output(surface=nb.emission(comb.outputs[0], 1.0))
    return mat


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--res", default="720x1280")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    rx, ry = (int(v) for v in a.res.split("x"))
    scene = L.reset_scene()
    S.build(5, {"variant": a.variant})
    for ob in list(scene.objects):
        if ob.type not in ("MESH", "CURVE", "FONT"):
            continue
        mats = [m for m in getattr(ob.data, "materials", []) if m]
        key = mats[0].name.split("__s")[0] if mats else ""
        cls = CLASS.get(key, 0.0)
        ob.data.materials.clear()
        ob.data.materials.append(aux_material(cls))
    L.world_flat((0, 0, 0, 1), 0.0)
    L.setup_render(scene, res=(rx, ry), samples=4, denoise=False, exposure=0.0)
    scene.cycles.use_adaptive_sampling = False
    scene.render.filter_size = 0.01
    try:
        scene.view_settings.view_transform = "Raw"
    except TypeError:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    L.render_still(a.out)
    print("aux ->", a.out, scene.view_settings.view_transform)


if __name__ == "__main__":
    main()
