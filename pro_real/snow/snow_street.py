"""
PRO_REAL scene: SNOW STREET — the `street` backstreet at dusk, but the last
step is snow instead of rain.

Geometry, camera, sky and lights come straight from `street.py` (same seeds),
so the breakdown reads as the same set. Step 8 ("Snow"):
  * every surface that faces up gets a snow layer (geometry normal Z), broken
    up by world-space noise; the road keeps two darker tyre tracks
  * nothing is wet: no puddles, no ripples
  * falling flakes: short, wide, camera-facing quads in one mesh
  * a little more haze (snow air) and a cloudier sky
"""
import copy

import bpy

import pro_real_lib as L
import pro_real_ext as X
import street as S

STEPS = copy.deepcopy(S.STEPS)
STEPS[-1].update(key="snow", label="Snow", rain=False, snow=True)
for _s in STEPS:
    _s.setdefault("snow", False)

SHOTS = copy.deepcopy(S.SHOTS)
POST = dict(strength=0.9, glow=0.28)

DEFAULTS = dict(S.DEFAULTS)
DEFAULTS.update(
    cloud_coverage=0.68, fog_density=0.0105, ray_power=3200000.0,
    sign_main="うどん",
    snow_cover=0.46,          # ground noise threshold: lower = more snow
    snow_cover_up=0.40,       # roofs, ledges, car tops, awnings
    snow_scale=0.55,          # size of snow drifts (1/m)
    flake_count=5200, flake_opacity=0.85,
)

SNOW = (0.80, 0.82, 0.86, 1.0)
GROUND = ("road", "roadpaint", "sidewalk", "kerb")
SKIP = ("glass", "glow", "emit", "lamp", "bulb", "rain", "far_", "shoji", "fluo", "head",
        "lantern", "vend", "ink", "neon", "shelf", "window", "sign_", "flake", "noren")


def _src(nt, sock):
    """Socket feeding `sock`, or a constant node holding its value."""
    if sock.is_linked:
        return sock.links[0].from_socket
    if sock.type == "RGBA":
        n = nt.nodes.new("ShaderNodeRGB")
        n.outputs[0].default_value = tuple(sock.default_value)
    else:
        n = nt.nodes.new("ShaderNodeValue")
        n.outputs[0].default_value = float(sock.default_value)
    return n.outputs[0]


def _map(nt, val, a, b):
    m = nt.nodes.new("ShaderNodeMapRange")
    m.interpolation_type = "SMOOTHSTEP"
    m.inputs["From Min"].default_value = a
    m.inputs["From Max"].default_value = b
    nt.links.new(val, m.inputs["Value"])
    return m.outputs["Result"]


def _mul(nt, a, b):
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = "MULTIPLY"
    m.use_clamp = True
    nt.links.new(a, m.inputs[0])
    if isinstance(b, float):
        m.inputs[1].default_value = b
    else:
        nt.links.new(b, m.inputs[1])
    return m.outputs[0]


def snowify(mat, cfg, ground=False, road=False):
    nt = mat.node_tree
    bsdfs = [n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"]
    if not bsdfs:
        return False
    for b in bsdfs:
        es = b.inputs.get("Emission Strength")
        if es is not None and (es.is_linked or es.default_value > 0.05):
            return False
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    up = _map(nt, sep.outputs["Z"], 0.55, 0.88)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = cfg["snow_scale"] * (1.0 if ground else 2.2)
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(geo.outputs["Position"], noise.inputs["Vector"])
    thr = cfg["snow_cover"] if ground else cfg["snow_cover_up"]
    cover = _map(nt, noise.outputs["Fac"], thr - 0.07, thr + 0.05)
    fac = _mul(nt, up, cover)
    if road:
        # two tyre tracks along the street: less snow, a little slush
        px = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Position"], px.inputs[0])
        tracks = None
        for cx in (-0.95, 0.55):
            d = nt.nodes.new("ShaderNodeMath")
            d.operation = "SUBTRACT"
            nt.links.new(px.outputs["X"], d.inputs[0])
            d.inputs[1].default_value = cx
            a = nt.nodes.new("ShaderNodeMath")
            a.operation = "ABSOLUTE"
            nt.links.new(d.outputs[0], a.inputs[0])
            t = _map(nt, a.outputs[0], 0.08, 0.24)       # 0 in the track, 1 outside
            tracks = t if tracks is None else _mul(nt, tracks, t)
        keep = nt.nodes.new("ShaderNodeMath")
        keep.operation = "MULTIPLY_ADD"                    # tracks*0.75 + 0.25
        nt.links.new(tracks, keep.inputs[0])
        keep.inputs[1].default_value = 0.75
        keep.inputs[2].default_value = 0.25
        fac = _mul(nt, fac, keep.outputs[0])
    for b in bsdfs:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(fac, mix.inputs["Factor"])
        nt.links.new(_src(nt, b.inputs["Base Color"]), mix.inputs[6])
        mix.inputs[7].default_value = SNOW
        nt.links.new(mix.outputs[2], b.inputs["Base Color"])
        rm = nt.nodes.new("ShaderNodeMix")
        rm.data_type = "FLOAT"
        nt.links.new(fac, rm.inputs["Factor"])
        nt.links.new(_src(nt, b.inputs["Roughness"]), rm.inputs[2])
        rm.inputs[3].default_value = 0.62
        nt.links.new(rm.outputs[0], b.inputs["Roughness"])
        if "Metallic" in b.inputs:
            mm = nt.nodes.new("ShaderNodeMix")
            mm.data_type = "FLOAT"
            nt.links.new(fac, mm.inputs["Factor"])
            nt.links.new(_src(nt, b.inputs["Metallic"]), mm.inputs[2])
            mm.inputs[3].default_value = 0.0
            nt.links.new(mm.outputs[0], b.inputs["Metallic"])
        # soft subsurface-ish sheen so lit snow glows a little warm, not flat grey
        for key, val in (("Subsurface Weight", 0.0), ("Sheen Weight", 0.25)):
            if key in b.inputs and not b.inputs[key].is_linked:
                sm = nt.nodes.new("ShaderNodeMix")
                sm.data_type = "FLOAT"
                nt.links.new(fac, sm.inputs["Factor"])
                sm.inputs[2].default_value = b.inputs[key].default_value
                sm.inputs[3].default_value = val
                nt.links.new(sm.outputs[0], b.inputs[key])
    return True


def add_snow(c, cam_loc):
    cfg = c.cfg
    done = 0
    for mat in list(bpy.data.materials):
        nm = mat.name.lower()
        if not mat.use_nodes or any(k in nm for k in SKIP):
            continue
        base = nm.split("__")[0]
        if snowify(mat, cfg, ground=base in GROUND, road=base in ("road", "roadpaint")):
            done += 1
    fm = L.rain_material(7, opacity=cfg["flake_opacity"], glow=0.03, tint=(1.0, 0.97, 0.94, 1))
    fm.name = "flake_snow"
    L.rain_streaks("snowfall", cam_loc, count=cfg["flake_count"], x_range=(-3.4, 3.0),
                   y_range=(cam_loc[1] + 1.1, cam_loc[1] + 30.0), z_range=(0.0, 10.0),
                   length=(0.018, 0.04), width=(0.014, 0.022), wind_deg=14.0, seed=11,
                   col=c.col_fx, mat=fm)
    return done


def pose(cam, shot="main", t=0.0):
    return S.pose(cam, shot, t)


def build(n, cfg=None):
    cfg = {**DEFAULTS, **(cfg or {})}
    step = next(s for s in STEPS if s["n"] == n)
    X.STATS["parts"] = 0
    c = S.Ctx(step, cfg)

    S.build_ground(c)
    S.build_left(c)
    S.build_right(c)
    S.build_street_furniture(c)
    S.build_tree(c)
    S.build_clutter(c)
    S.build_far(c)
    if step["marks"]:
        S.build_marks(c)

    cam = L.add_camera((0, 0, 1.5), rotation_deg=(90, 0, 0), lens=21.0)
    pose(cam, "main", 0.0)

    if step["sky"] == "studio":
        S.light_studio(c)
    else:
        S.light_dusk(c)
    if step["emit"]:
        S.light_practicals(c)
    if step["air"]:
        S.add_air(c)
    if step["snow"]:
        add_snow(c, tuple(cam.location))

    exposure = {1: 0.0, 2: 0.25, 3: 0.3, 4: 0.3, 5: 0.9, 6: 0.9, 7: 0.8, 8: 0.55}[n]
    return dict(camera=cam, exposure=exposure, step=step, stats=X.scene_stats(),
                look="base" if n <= 4 else "punchy")
