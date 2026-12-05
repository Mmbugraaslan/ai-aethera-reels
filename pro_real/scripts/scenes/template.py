"""
PRO_REAL scene TEMPLATE — copy this file to scenes/<your_scene>.py and edit.

A minimal but complete layered scene: wet little plaza, brick wall with a
door and a lit window, a lamp post, a bench, a crate and a garbage bag.
Run:  python run_pipeline.py --scene template --out renders_template --preview

Contract every scene module must follow:
    build(stage: int, cfg: dict | None) -> dict(camera=..., exposure=float)
  - rebuild EVERYTHING for the given stage (run_pipeline resets the file first)
  - identical geometry for every stage (fixed seeds)
  - materials only through specs + make_material(spec, stage)
  - lights: day for stages 1-4, night for 5-7, flat world for 0
  - fog at stage >= 6, rain at stage 7 (and toy rain at 0 if you like)
"""
import random

from mathutils import Vector

import pro_real_lib as L
from pro_real_lib import hex_lin, kelvin_rgb

CAMERA = dict(location=(0.0, -6.5, 1.25), rotation_deg=(88.0, 0.0, 0.0), lens=26.0)
DEFAULTS = dict(lamp_power=1800.0, fog_density=0.035, rain_count=2200)


def specs(cfg):
    return {
        "ground": dict(name="t_ground", kind="ground", color=hex_lin("#45464a"),
                       toy=hex_lin("#9aa3ad"), wet=0.75, puddles=True,
                       puddle_amount=0.47, puddle_scale=0.5, edge_from=9, edge_to=10),
        "brick": dict(name="t_brick", kind="brick", color=hex_lin("#7a3e2c"),
                      toy=hex_lin("#e2573a"), axes="XZ", wet=0.5, bump=0.6),
        "metal": dict(name="t_metal", kind="metal", color=hex_lin("#1e2022"),
                      toy=hex_lin("#333a44"), metal=0.85, rough=0.45, rust=0.4, wet=0.4),
        "wood": dict(name="t_wood", kind="wood", color=hex_lin("#7a5a3a"),
                     toy=hex_lin("#d08c3c"), rough=0.8, wet=0.4),
        "door": dict(name="t_door", kind="paint", color=hex_lin("#2c3e50"),
                     toy=hex_lin("#3c6f9a"), rough=0.45, wet=0.3),
        "glass": dict(name="t_glass", kind="glass", color=hex_lin("#222a33"),
                      toy=hex_lin("#5aa2ea"), emission=((*kelvin_rgb(3000), 1), 3.5),
                      day_curtain=hex_lin("#b88b4a")),
        "bulb": dict(name="t_bulb", kind="bulb", color=(0.9, 0.9, 0.85, 1),
                     toy=hex_lin("#fff3c4"),
                     emission=((*kelvin_rgb(2700), 1), 60.0)),
        "bag": dict(name="t_bag", kind="plastic_bag", color=hex_lin("#060607"),
                    toy=hex_lin("#2a2a2c"), rough=0.25),
        "concrete": dict(name="t_concrete", kind="concrete", color=hex_lin("#7c766c"),
                         toy=hex_lin("#d8d2c4"), rough=0.85, wet=0.4),
    }


def build(stage, cfg=None):
    cfg = {**DEFAULTS, **(cfg or {})}
    random.seed(42)  # keep any random placement deterministic
    S = specs(cfg)
    cache = {}

    def M(key):
        if key not in cache:
            spec = dict(S[key])
            cache[key] = (L.make_ground_material(spec, stage) if key == "ground"
                          else L.make_material(spec, stage))
        return cache[key]

    geo = L.collection("TPL_geometry")
    fx = L.collection("TPL_fx")
    lights = L.collection("TPL_lights")

    # --- 1 model ---------------------------------------------------------
    L.plane("ground", (20, 20), (0, 0, 0), col=geo, mat=M("ground"))
    L.box("wall", (14, 0.6, 9), (0, 4.3, 4.5), col=geo, mat=M("brick"))
    L.box("door", (1.1, 0.08, 2.2), (-2.0, 3.98, 1.1), col=geo, mat=M("door"), bevel=0.01)
    L.box("step", (1.6, 0.4, 0.15), (-2.0, 3.8, 0.075), col=geo, mat=M("concrete"), bevel=0.01)
    L.plane("window", (1.3, 1.6), (1.6, 3.99, 2.6), rotation_deg=(90, 0, 0), col=geo,
            mat=M("glass"))
    L.box("sill", (1.6, 0.18, 0.08), (1.6, 3.92, 1.75), col=geo, mat=M("concrete"))

    # lamp post (merged mesh) + bulb
    import bmesh
    bm = bmesh.new()
    L.bm_cyl(bm, 0.07, 3.6, (2.6, 1.0, 1.8), segments=16)
    L.bm_cyl(bm, 0.11, 0.4, (2.6, 1.0, 0.2), segments=16)
    L.bm_cyl(bm, 0.035, 0.7, (2.3, 1.0, 3.55), rot_deg=(0, 90, 0), segments=10)
    L.bm_cyl(bm, 0.22, 0.12, (1.95, 1.0, 3.5), segments=24)
    post = L._obj_from_bm(bm, "lamp_post", geo, smooth=True)
    post.data.materials.append(M("metal"))
    bulb = Vector((1.95, 1.0, 3.4))
    L.sphere("bulb", 0.06, bulb, col=geo, mat=M("bulb"))

    # bench
    bm = bmesh.new()
    for k in range(4):
        L.bm_box(bm, (1.8, 0.09, 0.03), (-0.6, 1.6 + k * 0.11, 0.45))
    for k in range(2):
        L.bm_box(bm, (1.8, 0.09, 0.03), (-0.6, 2.0, 0.62 + k * 0.14), (75, 0, 0))
    bench = L._obj_from_bm(bm, "bench_wood", geo)
    bench.data.materials.append(M("wood"))
    bm = bmesh.new()
    for x in (-1.35, 0.15):
        L.bm_box(bm, (0.05, 0.5, 0.45), (x, 1.75, 0.225))
    legs = L._obj_from_bm(bm, "bench_legs", geo)
    legs.data.materials.append(M("metal"))

    L.box("crate", (0.5, 0.5, 0.45), (-3.6, 3.4, 0.225), (0, 0, 12), col=geo,
          mat=M("wood"), bevel=0.01)
    bag = L.sphere("bag", 0.33, (-3.0, 3.3, 0.22), subdiv=4, col=geo, scale=(1, 0.9, 0.75))
    L.displace(bag, strength=0.09, scale=0.14)
    bag.data.materials.append(M("bag"))

    cam = L.add_camera(CAMERA["location"], rotation_deg=CAMERA["rotation_deg"],
                       lens=CAMERA["lens"])

    # --- lighting per stage ---------------------------------------------
    if stage == 0:
        L.world_flat(hex_lin("#9cc9f2"))
    elif stage <= 4:
        L.world_day(1.3)
        L.add_light("SUN", "sun", (0, 0, 10), 2.5, color=kelvin_rgb(5600),
                    rotation_deg=(50, 0, 35), size=3, col=lights)
    else:
        L.world_night(strength=0.5)
        L.add_light("SPOT", "lamp", bulb - Vector((0, 0, 0.03)), cfg["lamp_power"],
                    color=kelvin_rgb(2700), spot_deg=120, blend=0.6, size=0.06, col=lights)
        L.add_light("POINT", "lamp_fill", bulb, 150, color=kelvin_rgb(2700), size=0.08,
                    col=lights)
        # just in front of the glass, facing the camera side (-Y)
        L.add_light("AREA", "window_light", (1.6, 3.9, 2.6), 60, color=kelvin_rgb(3000),
                    rotation_deg=(-90, 0, 0), size=1.3, size_y=1.6, col=lights)
        L.add_light("SUN", "moon", (0, 0, 20), 0.08, color=kelvin_rgb(9000),
                    rotation_deg=(30, 0, -40), size=1.5, col=lights)

    if stage >= 6:
        L.fog_volume("fog", (-7, -5.5, 0), (7, 4.0, 8), density=cfg["fog_density"],
                     col=fx)
    if stage == 7:
        rm = L.rain_material(stage)
        L.rain_streaks("rain", CAMERA["location"], count=cfg["rain_count"],
                       x_range=(-4, 4), y_range=(-4.5, 4.0), z_range=(0, 7), col=fx, mat=rm)
        L.rain_splashes("splash", count=120, x_range=(-4, 4), y_range=(-3.5, 3.5),
                        col=fx, mat=rm)

    exposure = {0: 0, 1: 0.3, 2: 0.7, 3: 0.7, 4: 0.7, 5: 0.6, 6: 0.55, 7: 0.55}[stage]
    return dict(camera=cam, exposure=exposure)
