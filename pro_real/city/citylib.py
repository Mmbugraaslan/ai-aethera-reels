"""
Aethera city films · shared Blender builders (procedural, no downloaded assets).

Built on PRO_REAL (pro_real_lib / pro_real_ext). A city scene module gives
    build(cfg) -> dict(camera=cam, exposure=.., look=..)   and   SHOTS = {...}
`render_city.py` renders every shot as a beauty still + an aux pass
(depth, class id) that `animate_city.py` turns into moving footage.

Aux classes (what the animator may move):
    1 static · 2 water · 3 foliage · 4 cloth · 5 emissive · 6 glass · 7 ground · 8 birds-perch
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector, noise

import pro_real_ext as X
import pro_real_lib as L

hex_lin = L.hex_lin
CLS = dict(static=1, water=2, foliage=3, cloth=4, emissive=5, glass=6, ground=7)


# ---------------------------------------------------------------------------
# materials
# ---------------------------------------------------------------------------

class Mats:
    """spec store + realiser. M(key) -> material; M.cls[key] -> aux class."""

    def __init__(self, wet=False, lit=True):
        self.S, self.cls, self.custom = {}, {}, {}
        self.wet, self.lit = wet, lit

    def add(self, name, kind="plain", color="#808080", cls="static", **kw):
        self.S[name] = dict(name=name, kind=kind,
                            color=hex_lin(color) if isinstance(color, str) else color, **kw)
        self.cls[name] = CLS[cls]

    def put(self, name, mat, cls="static"):
        self.custom[name] = mat
        self.cls[name] = CLS[cls]

    def __call__(self, key):
        if key in self.custom:
            return self.custom[key]
        sp = self.S[key]
        f = L.make_ground_material if sp.get("puddles") else L.make_material
        return f(sp, 4, wet=self.wet, emit=self.lit, ripples=False)


def water_material(name="water", deep="#0d3a36", shallow="#2f8f7c", rough=0.05, wave=0.35,
                   scale=0.35, flow=(0.0, 1.0)):
    """River / sea surface. Mostly mirror; long swells + small chop as bump only
    (the animator adds the moving ripples, glints and foam on top)."""
    mat, nb = L.new_material(name + "__city")
    P = nb.position()
    S = X.sep_xyz(nb, P)
    # stretch the noise along the flow so it reads as current, not as a pond
    fx, fy = flow
    u = nb.math("ADD", nb.math("MULTIPLY", S["X"], fy), nb.math("MULTIPLY", S["Y"], -fx))
    v = nb.math("ADD", nb.math("MULTIPLY", S["X"], fx), nb.math("MULTIPLY", S["Y"], fy))
    uv = X.comb_xyz(nb, u, nb.math("MULTIPLY", v, 0.35), 0.0)
    n1 = nb.noise(uv, scale=scale, detail=3, roughness=0.5)
    n2 = nb.noise(uv, scale=scale * 6.0, detail=2, roughness=0.6)
    h = nb.math("ADD", n1.outputs["Fac"], nb.math("MULTIPLY", n2.outputs["Fac"], 0.25))
    col = nb.mix(nb.map_range(n1.outputs["Fac"], 0.35, 0.7, 0.0, 1.0), hex_lin(deep),
                 hex_lin(shallow))
    normal = nb.bump(h, strength=wave, distance=0.15)
    nb.output(surface=nb.principled(col, rough=rough, normal=normal, spec=0.6, coat=0.4))
    return mat


def rock_material(name="rock", color="#8f8676", dark="#4a443b", scale=0.22):
    mat, nb = L.new_material(name + "__city")
    P = nb.position()
    S = X.sep_xyz(nb, P)
    strat = X.comb_xyz(nb, nb.math("MULTIPLY", S["X"], 0.25), nb.math("MULTIPLY", S["Y"], 0.25),
                       nb.math("MULTIPLY", S["Z"], 1.6))
    n1 = nb.noise(strat, scale=scale * 3, detail=6, roughness=0.62, distortion=0.4)
    n2 = nb.noise(P, scale=scale * 14, detail=4, roughness=0.6)
    vor = nb.voronoi(strat, scale=scale * 5)
    col = nb.mix(nb.map_range(n1.outputs["Fac"], 0.3, 0.72, 0.0, 1.0), hex_lin(dark),
                 hex_lin(color))
    col = nb.mix(nb.map_range(vor.outputs["Distance"], 0.0, 0.12, 0.55, 0.0), col,
                 hex_lin("#2b2823"))
    # moss / damp near the water
    moss = nb.math("MULTIPLY", nb.map_range(S["Z"], 0.0, 3.5, 1.0, 0.0, "SMOOTHSTEP"),
                   nb.map_range(n2.outputs["Fac"], 0.4, 0.7, 0.2, 1.0))
    col = nb.mix(nb.math("MULTIPLY", moss, 0.7), col, hex_lin("#34402a"))
    h = nb.math("ADD", nb.math("MULTIPLY", n1.outputs["Fac"], 1.0),
                nb.math("ADD", nb.math("MULTIPLY", n2.outputs["Fac"], 0.35),
                        nb.map_range(vor.outputs["Distance"], 0.0, 0.2, -0.8, 0.0)))
    nb.output(surface=nb.principled(col, rough=0.86, normal=nb.bump(h, strength=0.9,
                                                                   distance=0.25)))
    return mat


def base_specs(M, warm_k=2700, gain=1.0):
    """Materials shared by the three cities."""
    warm = (*L.kelvin_rgb(warm_k), 1.0)
    warm2 = (*L.kelvin_rgb(3400), 1.0)
    a = M.add
    a("limestone", "wall", "#b9ad97", rough=0.86, panel=(0.62, 0.3), joint_w=0.01,
      joint=(0.30, 0.28, 0.25, 1), vary=0.16, streaks=0.5, wet=0.55, bump=0.55)
    a("limestone_dark", "wall", "#8e8370", rough=0.88, panel=(0.5, 0.26), joint_w=0.012,
      joint=(0.22, 0.2, 0.18, 1), vary=0.2, streaks=0.65, wet=0.55, bump=0.6)
    a("stone_rough", "wall", "#9c927f", rough=0.9, panel=(0.38, 0.2), joint_w=0.016,
      joint=(0.25, 0.23, 0.2, 1), vary=0.26, streaks=0.6, wet=0.5, bump=0.7)
    a("plaster_white", "wall", "#d8d1c2", rough=0.85, streaks=0.5, wet=0.4, blot=0.35)
    a("plaster_ochre", "wall", "#c9a56a", rough=0.85, streaks=0.5, wet=0.4, blot=0.35)
    a("plaster_rose", "wall", "#b98572", rough=0.85, streaks=0.5, wet=0.4, blot=0.35)
    a("plaster_blue", "wall", "#7e93a3", rough=0.85, streaks=0.5, wet=0.4, blot=0.35)
    a("plaster_grey", "wall", "#8f8f8c", rough=0.86, streaks=0.6, wet=0.4, blot=0.3)
    a("concrete", "wall", "#84817b", rough=0.88, panel=(1.8, 0.9), joint_w=0.008, streaks=0.5,
      vary=0.06, wet=0.4)
    a("slab_roof", "wall", "#7b7a75", rough=0.82, panel=(0.55, 0.42), joint_w=0.02,
      joint=(0.2, 0.2, 0.2, 1), vary=0.25, streaks=0.2, wet=0.6, bump=0.8)
    a("tile_roof", "rooftile", "#a8492c", rough=0.6, wet=0.5, bump=0.9, bump_dist=0.04)
    a("tile_roof_x", "rooftile", "#a8492c", rough=0.6, wet=0.5, bump=0.9, bump_dist=0.04,
      across="X")
    a("lead", "metal", "#6f7780", metal=0.75, rough=0.42, rust=0.1, wet=0.5)
    a("copper_green", "metal", "#4f8a78", metal=0.55, rough=0.5, rust=0.15, wet=0.5)
    a("gold", "metal", "#c9a03a", metal=1.0, rough=0.3, rust=0.0)
    a("wood_dark", "wall", "#3a2c21", rough=0.72, panel=(0.16, 6.0), vertical=True,
      joint=(0.1, 0.1, 0.1, 1), joint_w=0.03, vary=0.25, streaks=0.3, grain=120, bump=0.6,
      wet=0.4)
    a("wood_mid", "wood", "#7a5a3c", rough=0.75, wet=0.35)
    a("iron", "metal", "#26231f", metal=0.85, rough=0.5, rust=0.4, wet=0.5)
    a("metal_dark", "metal", "#1c1d1f", metal=0.8, rough=0.5, rust=0.3, wet=0.4)
    a("cobble", "pavers", "#8a8378", wet=0.8, bump=0.6, tile=(0.16, 0.16), cls="ground",
      puddles=True, puddle_world=True, puddle_scale=0.5, puddle_amount=0.52)
    a("paving", "pavers", "#a39c8e", wet=0.75, bump=0.45, tile=(0.5, 0.35), cls="ground",
      puddles=True, puddle_world=True, puddle_scale=0.6, puddle_amount=0.56)
    a("asphalt", "road", "#3a3a3c", wet=0.85, bump=0.5, cls="ground", puddles=True,
      puddle_world=True, puddle_scale=0.42, puddle_amount=0.55)
    a("earth", "plain", "#6b5b45", rough=0.95, grime=0.4, cls="ground")
    a("grass", "foliage", "#4d5f2c", rough=0.8, leaf_scale=40, bump=0.3, cls="ground")
    a("foliage", "foliage", "#3f5a2a", rough=0.6, leaf_scale=9, bump=0.5, cls="foliage")
    a("foliage_dark", "foliage", "#24401f", rough=0.6, leaf_scale=12, bump=0.5, cls="foliage")
    a("foliage_autumn", "foliage", "#a8782a", rough=0.6, leaf_scale=10, bump=0.5,
      cls="foliage")
    a("bark", "wood", "#4a3a2c", rough=0.9)
    a("glass_dark", "glass", "#1a2028", rough=0.06, cls="glass")
    a("glass_warm", "glass", "#232a33", rough=0.06, emission=(warm, 5.0 * gain),
      day_curtain=hex_lin("#b89a66"), cls="emissive")
    a("glass_warm2", "glass", "#232a33", rough=0.06, emission=(warm2, 4.0 * gain),
      day_curtain=hex_lin("#c9c0a8"), cls="emissive")
    a("lamp_glass", "bulb", "#f5e6c2", emission=(warm, 28.0 * gain), cls="emissive")
    a("bulb", "bulb", "#ffe0a8", emission=(warm, 40.0 * gain), cls="emissive")
    a("cloth_cream", "fabric", "#d9cfb8", rough=0.9, cls="cloth")
    a("cloth_red", "fabric", "#a8322a", rough=0.9, cls="cloth")
    a("cloth_stripe", "fabric", "#d8d2c2", rough=0.9, stripe=(hex_lin("#9c3a2c"), 0.22),
      cls="cloth")
    a("cloth_blue", "fabric", "#2f5d8a", rough=0.9, cls="cloth")
    a("cloth_teal", "fabric", "#1f7a70", rough=0.9, cls="cloth")
    a("sign_dark", "paint", "#1d1b22", rough=0.4, wet=0.3)
    a("sign_cream", "paint", "#e4dccb", rough=0.5, wet=0.3)
    a("ink_dark", "plain", "#141312", rough=0.6, grime=0.0)
    a("ink_cream", "plain", "#eee7d6", rough=0.5, grime=0.1)
    a("neon_cyan", "emissive", "#7ee7ff", rough=0.4, emission=((0.3, 0.85, 1.0, 1), 9.0),
      cls="emissive")
    a("neon_warm", "emissive", "#ffc371", rough=0.4, emission=((1.0, 0.62, 0.25, 1), 7.0),
      cls="emissive")
    a("neon_pink", "emissive", "#ff6aa8", rough=0.4, emission=((1.0, 0.25, 0.5, 1), 7.0),
      cls="emissive")
    a("neon_off", "plain", "#4a4d52", rough=0.35, grime=0.1)
    a("terracotta", "plain", "#9c5a3c", rough=0.8, grime=0.4)
    a("white_paint", "paint", "#e6e2d8", rough=0.5, wet=0.3)
    a("black", "plain", "#0a0a0b", rough=0.5)


# ---------------------------------------------------------------------------
# sky + sun
# ---------------------------------------------------------------------------

SKIES = {
    # golden hour: sun low, warm horizon, clear blue above, broken cloud
    "golden": dict(horizon="#ffb46a", glow="#ff8a3c", away="#8fa8c8", mid="#6f93c4",
                   zenith="#2a4a8c", cloud_dark="#8a6f7c", cloud_lit="#ffc79a", coverage=0.5,
                   strength=1.35, light=1.0, sun=(6.5, "#ff9a4c"), fill=(0.0, "#9fb8e0"),
                   cloud_all=0.85, band=0.55),
    # dusk after rain / blue hour
    "dusk": dict(horizon="#ff8f66", glow="#ff5a6e", away="#4f4868", mid="#6a5f96",
                 zenith="#1c1d44", cloud_dark="#2c2845", cloud_lit="#ff8c86", coverage=0.56,
                 strength=1.0, light=3.2, sun=(0.9, "#ff7f66"), fill=(0.0, "#ffffff")),
    # heavy overcast, rain: cold grey-blue, a pale tear near the horizon
    "rain": dict(horizon="#9aa3b4", glow="#c7b9a8", away="#4a5364", mid="#566176",
                 zenith="#2c3445", cloud_dark="#2a303c", cloud_lit="#aab0bc", coverage=0.86,
                 strength=0.9, light=3.0, sun=(0.35, "#c8d0e0"), fill=(0.0, "#ffffff")),
    # windy clear sunset: long streaked clouds, strong orange/teal split
    "windy": dict(horizon="#ffa25a", glow="#ff6a3a", away="#6f8fb0", mid="#4f7fb5",
                  zenith="#1f3f7a", cloud_dark="#5a4a5c", cloud_lit="#ffc48a", coverage=0.5,
                  strength=1.4, light=1.8, sun=(2.8, "#ff9a5a"), fill=(0.45, "#9fb8e0")),
}


def world_sky(strength=1.0, sun_dir=(0.0, 1.0, 0.05),
               horizon=hex_lin("#ff8f66"), glow=hex_lin("#ff5a6e"),
               away=hex_lin("#4f4868"), mid=hex_lin("#7a5f96"),
               zenith=hex_lin("#221f47"), cloud_dark=hex_lin("#2c2845"),
               cloud_lit=hex_lin("#ff8c86"), coverage=0.56, cloud_scale=1.0,
               seed=3.0, ground=hex_lin("#0b0b10"), cloud_opacity=0.93,
               light_gain=1.0, glossy_gain=1.0, cloud_all=0.0, band=0.0):
    """Procedural after-sunset sky. No HDRI, no image file.

    * gradient: hot horizon towards `sun_dir`, dusty violet away from it,
      deep indigo zenith
    * cloud deck: fBm sampled on a virtual plane above the camera, so clouds
      shrink and converge towards the horizon like real ones
    * clouds near the sun azimuth are lit pink from below; thick cores stay dark
    * `light_gain` / `glossy_gain`: how much stronger the sky LIGHTS the scene
      (diffuse / reflections) than the camera sees it. A dusk sky exposed
      correctly leaves the street black; eyes and film cameras lift it. 1 = physical.
    """
    w, nb = X._new_world("World_city")
    tc = nb.texcoord()
    D = X.vmath(nb, "NORMALIZE", tc.outputs["Generated"])
    S = X.sep_xyz(nb, D)
    z = S["Z"]
    sd = Vector(sun_dir).normalized()
    dot = X.vmath(nb, "DOT_PRODUCT", D, tuple(sd))
    sunprox = nb.map_range(dot, 0.25, 1.0, 0.0, 1.0, "SMOOTHSTEP")

    g1 = nb.map_range(z, 0.0, 0.3, 0.0, 1.0, "SMOOTHSTEP")
    g2 = nb.map_range(z, 0.18, 0.85, 0.0, 1.0, "SMOOTHSTEP")
    hor = nb.mix(sunprox, away, horizon)
    sky = nb.mix(g1, hor, mid)
    sky = nb.mix(g2, sky, zenith)
    hot = nb.math("MULTIPLY", nb.math("POWER", sunprox, 2.5),
                  nb.map_range(z, 0.0, 0.26, 1.0, 0.0, "SMOOTHSTEP"))
    sky = nb.mix(hot, sky, X.lighten(glow, 1.0), "ADD")
    if band:        # anti-twilight band: pink glow low on the side away from the sun
        bz = nb.math("MULTIPLY", nb.map_range(z, 0.0, 0.07, 0.0, 1.0, "SMOOTHSTEP"),
                     nb.map_range(z, 0.07, 0.38, 1.0, 0.0, "SMOOTHSTEP"))
        sky = nb.mix(nb.math("MULTIPLY", nb.math("MULTIPLY", bz, nb.math("SUBTRACT", 1.0, sunprox)), band),
                     sky, X.lighten(glow, 1.0))

    # perspective cloud plane
    inv = nb.math("DIVIDE", cloud_scale, nb.math("ADD", nb.math("MAXIMUM", z, 0.0), 0.11))
    uv = X.comb_xyz(nb, nb.math("MULTIPLY", S["X"], inv), nb.math("MULTIPLY", S["Y"], inv), seed)
    n1 = nb.noise(uv, scale=0.55, detail=9, roughness=0.62, distortion=0.35)
    n2 = nb.noise(uv, scale=2.6, detail=5, roughness=0.6)
    f = nb.math("ADD", n1.outputs["Fac"],
                nb.math("MULTIPLY", nb.math("SUBTRACT", n2.outputs["Fac"], 0.5), 0.28))
    th = 1.0 - coverage
    cov = nb.map_range(f, th - 0.06, th + 0.12, 0.0, 1.0, "SMOOTHSTEP")
    core = nb.map_range(f, th + 0.04, th + 0.3, 0.0, 1.0, "SMOOTHSTEP")
    low = nb.map_range(z, 0.03, 0.55, 1.0, 0.0, "SMOOTHSTEP")
    lit = nb.math("MULTIPLY", nb.math("POWER", sunprox, 1.4), low)
    if cloud_all:   # golden hour: the cloud deck opposite the sun is lit too
        lit = nb.math("MAXIMUM", lit, nb.math("MULTIPLY", low, cloud_all))
    ccol = nb.mix(lit, cloud_dark, cloud_lit)
    ccol = nb.mix(nb.math("MULTIPLY", core, 0.72), ccol, X.lighten(cloud_dark, 0.62))
    # silver/pink lining on thin edges facing the sun
    edge = nb.math("MULTIPLY", nb.math("MULTIPLY", cov, nb.math("SUBTRACT", 1.0, core)), lit)
    ccol = nb.mix(nb.math("MULTIPLY", edge, 0.7), ccol, X.lighten(horizon, 1.25))
    fade = nb.map_range(z, 0.0, 0.09, 0.0, 1.0, "SMOOTHSTEP")
    sky = nb.mix(nb.math("MULTIPLY", nb.math("MULTIPLY", cov, fade), cloud_opacity), sky, ccol)
    sky = nb.mix(nb.map_range(z, -0.03, 0.0, 0.0, 1.0), ground, sky)

    bgn = nb.new("ShaderNodeBackground")
    nb.l.new(sky, bgn.inputs["Color"])
    if light_gain == 1.0 and glossy_gain == 1.0:
        bgn.inputs["Strength"].default_value = strength
    else:
        lp = nb.new("ShaderNodeLightPath")
        st = nb.mixf(lp.outputs["Is Glossy Ray"], strength * light_gain, strength * glossy_gain)
        st = nb.mixf(lp.outputs["Is Camera Ray"], st, strength)
        nb.l.new(st, bgn.inputs["Strength"])
    out = nb.new("ShaderNodeOutputWorld")
    nb.l.new(bgn.outputs[0], out.inputs["Surface"])
    bpy.context.scene.world = w
    return w


def sky(kind, sun_dir, seed=3.0, cloud_scale=1.0, **over):
    s = dict(SKIES[kind], **over)
    sd = Vector(sun_dir).normalized()
    world_sky(strength=s["strength"], sun_dir=tuple(sd), horizon=hex_lin(s["horizon"]),
                 glow=hex_lin(s["glow"]), away=hex_lin(s["away"]), mid=hex_lin(s["mid"]),
                 zenith=hex_lin(s["zenith"]), cloud_dark=hex_lin(s["cloud_dark"]),
                 cloud_lit=hex_lin(s["cloud_lit"]), coverage=s["coverage"],
                 cloud_scale=cloud_scale, seed=seed, light_gain=s["light"],
              glossy_gain=1.2, cloud_all=s.get("cloud_all", 0.0), band=s.get("band", 0.0))
    power, col = s["sun"]
    if power > 0:
        ob = L.add_light("SUN", "sun", tuple(sd * 100), power, color=hex_lin(col)[:3])
        ob.rotation_euler = (-sd).to_track_quat("-Z", "Y").to_euler()
        ob.data.angle = math.radians(3.0)
    fp, fc = s["fill"]
    if fp > 0:  # soft sky bounce from the camera side so backlit faces keep detail
        fd = Vector((-sd.x * 0.3, -1.0, 0.5)).normalized()
        ob = L.add_light("SUN", "fill", tuple(fd * 100), fp, color=hex_lin(fc)[:3])
        ob.rotation_euler = (-fd).to_track_quat("-Z", "Y").to_euler()
        ob.data.angle = math.radians(40.0)
        ob.data.use_shadow = False
    return sd


# ---------------------------------------------------------------------------
# geometry helpers (all go into a pro_real_ext.Batch)
# ---------------------------------------------------------------------------

def rot2(x, y, yaw):
    a = math.radians(yaw)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def roof_hip(B, key, cx, cy, z, w, d, h, yaw=0.0, over=0.35, ridge=0.35):
    """Hipped roof on a w x d footprint. `ridge` = ridge length as share of w."""
    hw, hd = w / 2 + over, d / 2 + over
    r = w * ridge / 2

    def P(x, y, zz):
        rx, ry = rot2(x, y, yaw)
        return (cx + rx, cy + ry, zz)
    a, b, c, e = P(-hw, -hd, z), P(hw, -hd, z), P(hw, hd, z), P(-hw, hd, z)
    r0, r1 = P(-r, 0, z + h), P(r, 0, z + h)
    B.quad(key, [a, b, r1, r0])
    B.quad(key, [c, e, r0, r1])
    B.quad(key, [b, c, r1])
    B.quad(key, [e, a, r0])
    # eave fascia
    B.box("wood_dark", (w + 2 * over, d + 2 * over, 0.08), P(0, 0, z - 0.04), (0, 0, yaw))


def roof_gable(B, key, cx, cy, z, w, d, h, yaw=0.0, over=0.3, wall="plaster_white"):
    """Gable roof, ridge along local X."""
    hw, hd = w / 2 + over, d / 2 + over

    def P(x, y, zz):
        rx, ry = rot2(x, y, yaw)
        return (cx + rx, cy + ry, zz)
    B.quad(key, [P(-hw, -hd, z), P(hw, -hd, z), P(hw, 0, z + h), P(-hw, 0, z + h)])
    B.quad(key, [P(hw, hd, z), P(-hw, hd, z), P(-hw, 0, z + h), P(hw, 0, z + h)])
    B.quad(wall, [P(-w / 2, -d / 2, z), P(-w / 2, d / 2, z), P(-w / 2, 0, z + h * 0.93)])
    B.quad(wall, [P(w / 2, d / 2, z), P(w / 2, -d / 2, z), P(w / 2, 0, z + h * 0.93)])


def windows(B, rng, cx, cy, z0, w, d, floors, fh, yaw, lit=0.4, frame="wood_dark",
            sides="fblr", ww=0.85, wh=1.25, bay=2.2, shutters=None, sill="limestone"):
    """Punch windows on the faces of a box house (thin boxes proud of the wall)."""
    faces = dict(f=(0, -d / 2, w, 0), b=(0, d / 2, w, 180), l=(-w / 2, 0, d, -90),
                 r=(w / 2, 0, d, 90))
    for s in sides:
        fx, fy, span, fyaw = faces[s]
        n = max(1, int(span / bay))
        for fl in range(floors):
            for i in range(n):
                t = (i + 0.5) / n - 0.5
                # local offset along the face
                if s in "fb":
                    lx, ly = t * span * (1 if s == "f" else -1), fy
                    out = (0, -0.03 if s == "f" else 0.03)
                else:
                    lx, ly = fx, t * span
                    out = (-0.03 if s == "l" else 0.03, 0)
                rx, ry = rot2(lx + out[0], ly + out[1], yaw)
                zz = z0 + fl * fh + fh * 0.55
                key = "glass_dark"
                r = rng.random()
                if r < lit:
                    key = "glass_warm" if rng.random() < 0.65 else "glass_warm2"
                rz = yaw + (0 if s in "fb" else 90)
                B.box(key, (ww, 0.05, wh), (cx + rx, cy + ry, zz), (0, 0, rz))
                B.box(frame, (ww + 0.14, 0.035, 0.07), (cx + rx, cy + ry, zz + wh / 2 + 0.03),
                      (0, 0, rz))
                B.box(sill, (ww + 0.2, 0.12, 0.06), (cx + rx, cy + ry, zz - wh / 2 - 0.03),
                      (0, 0, rz))
                B.box(frame, (0.04, 0.06, wh), (cx + rx, cy + ry, zz), (0, 0, rz))
                B.box(frame, (ww, 0.06, 0.04), (cx + rx, cy + ry, zz + wh * 0.12), (0, 0, rz))
                if shutters and rng.random() < 0.7:
                    for sgn in (-1, 1):
                        ox, oy = rot2(*(((ww / 2 + 0.2) * sgn, 0) if s in "fb"
                                        else (0, (ww / 2 + 0.2) * sgn)), yaw)
                        B.box(shutters, (0.36, 0.04, wh), (cx + rx + ox, cy + ry + oy, zz),
                              (0, 0, rz + rng.uniform(-8, 8)))


def house(B, rng, cx, cy, z0, w, d, floors=2, fh=2.9, yaw=0.0, wall="limestone",
          roof="slab_roof", roof_kind="hip", roof_h=None, lit=0.35, sides="fblr",
          shutters=None, chimney=True, base=None, door=True, **wkw):
    h = floors * fh
    B.box(wall, (w, d, h), (cx, cy, z0 + h / 2), (0, 0, yaw))
    if base:
        B.box(base, (w + 0.12, d + 0.12, 0.9), (cx, cy, z0 + 0.45), (0, 0, yaw))
    rh = roof_h if roof_h is not None else min(w, d) * 0.32
    if roof_kind == "hip":
        roof_hip(B, roof, cx, cy, z0 + h, w, d, rh, yaw)
    elif roof_kind == "gable":
        roof_gable(B, roof, cx, cy, z0 + h, w, d, rh, yaw, wall=wall)
    else:  # flat with parapet
        B.box(wall, (w + 0.1, d + 0.1, 0.5), (cx, cy, z0 + h + 0.25), (0, 0, yaw))
        B.box("concrete", (w - 0.3, d - 0.3, 0.1), (cx, cy, z0 + h + 0.3), (0, 0, yaw))
    windows(B, rng, cx, cy, z0, w, d, floors, fh, yaw, lit=lit, sides=sides,
            shutters=shutters, **wkw)
    if door and "f" in sides:
        rx, ry = rot2(rng.uniform(-w * 0.3, w * 0.3), -d / 2 - 0.03, yaw)
        B.box("wood_dark", (1.0, 0.06, 2.1), (cx + rx, cy + ry, z0 + 1.05), (0, 0, yaw))
    if chimney and roof_kind != "flat":
        rx, ry = rot2(rng.uniform(-w * 0.25, w * 0.25), rng.uniform(-d * 0.2, d * 0.2), yaw)
        B.box(wall, (0.5, 0.5, rh + 0.9), (cx + rx, cy + ry, z0 + h + (rh + 0.9) / 2),
              (0, 0, yaw))
        B.box("slab_roof", (0.66, 0.66, 0.08), (cx + rx, cy + ry, z0 + h + rh + 0.94),
              (0, 0, yaw))
    return h


def dome(B, key, cx, cy, z, r, drum=None, drum_h=1.2, finial="gold", squash=0.82, sub=3):
    if drum:
        B.cyl(drum, r * 1.02, drum_h, (cx, cy, z + drum_h / 2), seg=16)
        for k in range(8):   # small drum windows
            a = k * math.pi / 4
            B.box("glass_dark", (0.5, 0.08, drum_h * 0.55),
                  (cx + math.cos(a) * r * 1.02, cy + math.sin(a) * r * 1.02,
                   z + drum_h * 0.5), (0, 0, math.degrees(a) + 90))
        z += drum_h
    B.ball(key, r, (cx, cy, z), scale=(1, 1, squash), subdiv=sub)
    top = z + r * squash
    if finial:
        B.cyl(finial, 0.06, 1.2, (cx, cy, top + 0.5), seg=6)
        B.ball(finial, 0.18, (cx, cy, top + 0.3), subdiv=1)
        B.ball(finial, 0.12, (cx, cy, top + 0.65), subdiv=1)


def minaret(B, cx, cy, z0, h=30.0, r=1.05, wall="limestone", cap="lead", balconies=1,
            seg=14, lit=True):
    base_h = h * 0.16
    B.cyl(wall, r * 1.55, base_h, (cx, cy, z0 + base_h / 2), seg=8)
    B.cyl(wall, r * 1.2, 0.8, (cx, cy, z0 + base_h + 0.4), seg=seg, r2=r)
    shaft = h * 0.62
    B.cyl(wall, r, shaft, (cx, cy, z0 + base_h + 0.8 + shaft / 2), seg=seg, r2=r * 0.92)
    zb = z0 + base_h + 0.8 + shaft
    for k in range(balconies):
        zz = zb - k * h * 0.2
        B.cyl(wall, r * 0.95, 0.9, (cx, cy, zz - 0.3), seg=seg, r2=r * 1.75)   # corbel
        B.cyl(wall, r * 1.8, 0.14, (cx, cy, zz + 0.2), seg=seg)
        for i in range(seg):      # balustrade
            a = 2 * math.pi * i / seg
            B.box(wall, (0.5, 0.07, 0.95),
                  (cx + math.cos(a) * r * 1.72, cy + math.sin(a) * r * 1.72, zz + 0.72),
                  (0, 0, math.degrees(a) + 90))
        if lit:
            B.cyl("lamp_glass", r * 1.74, 0.05, (cx, cy, zz + 0.12), seg=seg)
    top = h * 0.1
    B.cyl(wall, r * 0.8, top, (cx, cy, zb + 0.2 + top / 2), seg=seg)
    cone = h * 0.13
    B.cyl(cap, r * 0.92, cone, (cx, cy, zb + 0.2 + top + cone / 2), seg=seg, r2=0.03)
    B.cyl("gold", 0.045, 1.3, (cx, cy, zb + 0.2 + top + cone + 0.5), seg=6)
    B.ball("gold", 0.14, (cx, cy, zb + 0.2 + top + cone + 0.4), subdiv=1)
    return zb + 0.2 + top + cone


def tree(B, rng, x, y, z, h=6.0, r=2.2, leaf="foliage", trunk="bark", blobs=7):
    B.cyl(trunk, 0.16 + h * 0.012, h * 0.55, (x, y, z + h * 0.27), seg=7, r2=0.09)
    for i in range(blobs):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0, r * 0.6)
        B.ball(leaf, rng.uniform(r * 0.5, r * 0.85),
               (x + math.cos(a) * rr, y + math.sin(a) * rr, z + h * rng.uniform(0.55, 0.95)),
               scale=(1, 1, rng.uniform(0.7, 0.95)), subdiv=2)


def cypress(B, rng, x, y, z, h=9.0, r=0.9, leaf="foliage_dark"):
    B.cyl("bark", 0.12, 1.0, (x, y, z + 0.5), seg=6)
    B.cyl(leaf, r, h * 0.55, (x, y, z + 0.8 + h * 0.275), seg=9, r2=r * 0.72)
    B.cyl(leaf, r * 0.72, h * 0.45, (x, y, z + 0.8 + h * 0.55 + h * 0.225), seg=9, r2=0.05)
    B.ball(leaf, r * 1.02, (x, y, z + 1.3), scale=(1, 1, 0.9), subdiv=2)


def poplar(B, rng, x, y, z, h=14.0, r=1.4, leaf="foliage"):
    B.cyl("bark", 0.2, h * 0.3, (x, y, z + h * 0.15), seg=7, r2=0.14)
    for i in range(6):
        t = i / 5
        B.ball(leaf, r * (0.75 + 0.45 * math.sin(math.pi * (0.15 + 0.8 * t))),
               (x + rng.uniform(-0.2, 0.2), y + rng.uniform(-0.2, 0.2), z + h * (0.3 + 0.62 * t)),
               scale=(1, 1, 1.5), subdiv=2)


def bush(B, rng, x, y, z, r=0.8, leaf="foliage"):
    for i in range(3):
        B.ball(leaf, r * rng.uniform(0.6, 1.0),
               (x + rng.uniform(-r, r) * 0.6, y + rng.uniform(-r, r) * 0.6, z + r * 0.4),
               scale=(1, 1, 0.75), subdiv=2)


def lamp_post(B, x, y, z, h=4.2, arm=0.0, yaw=0.0, style="lantern"):
    B.cyl("iron", 0.07, h, (x, y, z + h / 2), seg=8, r2=0.05)
    B.cyl("iron", 0.14, 0.5, (x, y, z + 0.25), seg=8, r2=0.08)
    ax, ay = rot2(arm, 0, yaw)
    if arm:
        B.tube("iron", (x, y, z + h - 0.1), (x + ax, y + ay, z + h + 0.15), 0.03)
    lx, ly, lz = x + ax, y + ay, z + h + (0.0 if arm else 0.1)
    B.box("lamp_glass", (0.3, 0.3, 0.42), (lx, ly, lz + 0.05))
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        B.box("iron", (0.03, 0.03, 0.46), (lx + sx * 0.15, ly + sy * 0.15, lz + 0.05))
    B.cyl("iron", 0.26, 0.2, (lx, ly, lz + 0.38), seg=4, r2=0.04, rot=(0, 0, 45))
    return (lx, ly, lz)


def parasol(B, rng, x, y, z, r=1.5, h=2.4, cloth="cloth_cream", open_=True):
    B.cyl("wood_mid", 0.03, h, (x, y, z + h / 2), seg=6)
    B.cyl("iron", 0.22, 0.06, (x, y, z + 0.03), seg=10)
    if open_:
        B.cyl(cloth, r, 0.55, (x, y, z + h - 0.2), seg=8, r2=0.05)
        B.cyl(cloth, r, 0.16, (x, y, z + h - 0.55), seg=8, r2=r * 1.0, cap=False)   # valance
    else:
        B.cyl(cloth, 0.14, 1.5, (x, y, z + h - 0.9), seg=8, r2=0.05)


def table_set(B, rng, x, y, z, yaw=0.0, chairs=4, top="wood_mid", cloth=None):
    B.cyl(top, 0.42, 0.04, (x, y, z + 0.74), seg=12)
    B.cyl("iron", 0.03, 0.72, (x, y, z + 0.36), seg=6)
    B.cyl("iron", 0.22, 0.03, (x, y, z + 0.015), seg=10)
    if cloth:
        B.cyl(cloth, 0.44, 0.25, (x, y, z + 0.64), seg=12, cap=False)
    # candle glass
    B.cyl("lamp_glass", 0.035, 0.09, (x, y, z + 0.81), seg=6)
    for i in range(chairs):
        a = math.radians(yaw) + 2 * math.pi * i / chairs + 0.4
        px, py = x + math.cos(a) * 0.72, y + math.sin(a) * 0.72
        deg = math.degrees(a)
        B.box("wood_dark", (0.4, 0.4, 0.04), (px, py, z + 0.45), (0, 0, deg))
        B.box("wood_dark", (0.04, 0.4, 0.45), (px + math.cos(a) * 0.19, py + math.sin(a) * 0.19,
                                               z + 0.7), (0, 0, deg))
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            ox, oy = rot2(sx * 0.17, sy * 0.17, deg)
            B.box("wood_dark", (0.035, 0.035, 0.45), (px + ox, py + oy, z + 0.225))


def string_lights(B, p0, p1, n=14, sag=0.5, bulb="bulb"):
    a, b = Vector(p0), Vector(p1)
    B.wire("black", a, b, sag=sag, r=0.006, n=12)
    for i in range(1, n):
        t = i / n
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        B.ball(bulb, 0.045, (p.x, p.y, p.z - 0.06), subdiv=1)


def awning(B, x, y, z, w, depth, yaw=0.0, cloth="cloth_stripe", drop=0.5):
    """Sloped shop awning attached to a wall facing local -Y."""
    def P(lx, ly, lz):
        rx, ry = rot2(lx, ly, yaw)
        return (x + rx, y + ry, z + lz)
    B.quad(cloth, [P(-w / 2, 0, 0), P(w / 2, 0, 0), P(w / 2, -depth, -drop),
                   P(-w / 2, -depth, -drop)])
    B.quad(cloth, [P(-w / 2, -depth, -drop), P(w / 2, -depth, -drop),
                   P(w / 2, -depth, -drop - 0.28), P(-w / 2, -depth, -drop - 0.28)])
    for sx in (-1, 1):
        B.tube("iron", P(sx * w / 2, 0, -0.9), P(sx * w / 2, -depth, -drop), 0.015)


def flag(B, x, y, z, h=6.0, w=1.8, fh=1.1, yaw=0.0, cloth="cloth_red", wave=0.18, n=8):
    """Pole + a flag already caught mid-wave (the animator moves it further)."""
    B.cyl("metal_dark", 0.045, h, (x, y, z + h / 2), seg=8, r2=0.03)
    B.ball("gold", 0.08, (x, y, z + h + 0.05), subdiv=1)
    prev = None
    for i in range(n + 1):
        t = i / n
        lx = t * w
        ly = math.sin(t * 5.5) * wave * t
        rx, ry = rot2(lx, ly, yaw)
        top = (x + rx, y + ry, z + h - 0.1 - 0.12 * t * t)
        bot = (x + rx, y + ry, z + h - 0.1 - fh - 0.2 * t * t)
        if prev:
            B.quad(cloth, [prev[1], bot, top, prev[0]])
        prev = (top, bot)


def bunting(B, rng, p0, p1, n=16, sag=0.6, cloths=("cloth_red", "cloth_cream", "cloth_blue")):
    a, b = Vector(p0), Vector(p1)
    B.wire("black", a, b, sag=sag, r=0.006, n=12)
    d = (b - a).normalized()
    for i in range(n):
        t = (i + 0.5) / n
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        s = 0.16
        B.quad(cloths[i % len(cloths)], [tuple(p - d * s), tuple(p + d * s),
                                         (p.x + rng.uniform(-0.05, 0.05), p.y, p.z - 0.36)])


def sign_text(name, body, size, loc, face="-y", mat=None, font="latin", col=None):
    rot = {"-y": (90, 0, 0), "+y": (90, 0, 180), "+x": (90, 0, 90), "-x": (90, 0, -90),
           "up": (0, 0, 0)}[face] if isinstance(face, str) else face
    return X.text_mesh(name, body, size, loc, rot, font=font, mat=mat, col=col)


def terrain_patch(name, M, key, x0, x1, y0, y1, zf, nx=40, ny=40, col=None, smooth=True):
    """Grid mesh z = zf(x, y)."""
    bm = bmesh.new()
    vs = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny,
                         zf(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)))
           for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            f.smooth = smooth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = L._obj_from_bm(bm, name, col)
    ob.data.materials.append(M(key))
    X.STATS["parts"] += 1
    return ob


def fbm(x, y, z=0.0, scale=1.0, octaves=4):
    return noise.fractal(Vector((x * scale, y * scale, z)), 1.0, 2.0, octaves,
                         noise_basis="PERLIN_ORIGINAL")


def skyline_block(B, rng, x, y, z, w, d, h, wall="concrete", lit=0.3, cell=(2.4, 3.0)):
    """Far building: a box with a grid of small window quads on the camera side (-Y)."""
    B.box(wall, (w, d, h), (x, y, z + h / 2))
    nx, nz = max(1, int(w / cell[0])), max(1, int(h / cell[1]))
    for i in range(nx):
        for k in range(nz):
            r = rng.random()
            key = ("glass_warm" if r < lit * 0.6 else "glass_warm2" if r < lit
                   else "glass_dark")
            B.box(key, (cell[0] * 0.55, 0.06, cell[1] * 0.5),
                  (x - w / 2 + (i + 0.5) * w / nx, y - d / 2 - 0.02, z + (k + 0.55) * h / nz))


# ---------------------------------------------------------------------------
# aux pass (depth + class id) and camera export
# ---------------------------------------------------------------------------

def aux_materials(M):
    """Swap every material for a flat emission: R = 20/(20+viewZ), G = class/16."""
    cache = {}

    def aux(cid):
        if cid in cache:
            return cache[cid]
        mat, nb = L.new_material(f"AUX_{cid}")
        cam = nb.new("ShaderNodeCameraData")
        r = nb.math("DIVIDE", 20.0, nb.math("ADD", cam.outputs["View Z Depth"], 20.0))
        comb = nb.new("ShaderNodeCombineColor")
        nb.l.new(r, comb.inputs[0])
        comb.inputs[1].default_value = cid / 16.0
        comb.inputs[2].default_value = 0.0
        nb.output(surface=nb.emission(comb.outputs[0], 1.0))
        cache[cid] = mat
        return mat

    by_name = {}
    for key, cid in M.cls.items():
        by_name[key] = cid
    for ob in bpy.context.scene.objects:
        if ob.type == "LIGHT":
            ob.hide_render = True
            continue
        if ob.type != "MESH":
            continue
        for sl in ob.material_slots:
            if not sl.material:
                continue
            if sl.material.name.startswith("AUX_"):      # shared mesh, already swapped
                continue
            base = sl.material.name.split("__")[0]
            cid = by_name.get(base, ob.get("aux_cls", 1))
            sl.material = aux(cid)
    w = bpy.data.worlds.new("AUX_world")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0, 0, 0, 1)
    bpy.context.scene.world = w


def camera_json(cam, res):
    mw = cam.matrix_world
    return dict(loc=list(mw.translation), R=[list(r)[:3] for r in mw.to_3x3()],
                lens=cam.data.lens, sensor=cam.data.sensor_width, res=list(res))


# ---------------------------------------------------------------------------
# fast batch: pro_real_ext.Batch builds parts with bmesh.ops, which get slower
# as the mesh grows (O(n) each). City scenes have 10^4+ parts, so parts are
# written straight into the bmesh here.
# ---------------------------------------------------------------------------

from mathutils import Euler, Matrix  # noqa: E402

_ICO = {}


def _ico(subdiv):
    if subdiv not in _ICO:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
        bm.verts.index_update()
        _ICO[subdiv] = ([v.co.copy() for v in bm.verts],
                        [[v.index for v in f.verts] for f in bm.faces])
        bm.free()
    return _ICO[subdiv]


def _rot(rot):
    return Euler([math.radians(a) for a in rot]).to_matrix() if any(rot) else None


class Batch(X.Batch):
    _CUBE_F = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))

    def box(self, key, size, loc, rot=(0, 0, 0)):
        bm = self.bm(key)
        R = _rot(rot)
        o = Vector(loc)
        hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
        vs = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    p = Vector((sx * hx, sy * hy, sz * hz))
                    vs.append(bm.verts.new((R @ p if R else p) + o))
        for f in self._CUBE_F:
            bm.faces.new([vs[i] for i in f])
        X.STATS["parts"] += 1

    def _cone(self, key, r1, r2, depth, M, o, seg, cap):
        bm = self.bm(key)
        bot, top = [], []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            c, s = math.cos(a), math.sin(a)
            bot.append(bm.verts.new(M @ Vector((c * r1, s * r1, -depth / 2)) + o))
            top.append(bm.verts.new(M @ Vector((c * r2, s * r2, depth / 2)) + o))
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
            f.smooth = True
        if cap:
            bm.faces.new(bot[::-1])
            bm.faces.new(top)
        X.STATS["parts"] += 1

    def cyl(self, key, r, depth, loc, rot=(0, 0, 0), seg=10, r2=None, cap=True):
        R = _rot(rot) or Matrix.Identity(3)
        self._cone(key, r, max(1e-4, r if r2 is None else r2), depth, R, Vector(loc), seg, cap)

    def tube(self, key, p0, p1, r, seg=6, cap=False, r2=None):
        a, b = Vector(p0), Vector(p1)
        d = b - a
        if d.length < 1e-6:
            return
        self._cone(key, r, max(1e-4, r if r2 is None else r2), d.length,
                   d.to_track_quat("Z", "Y").to_matrix(), (a + b) / 2, seg, cap)

    def ball(self, key, r, loc, scale=(1, 1, 1), subdiv=2, rot=(0, 0, 0)):
        bm = self.bm(key)
        cos, faces = _ico(subdiv)
        R = _rot(rot)
        o = Vector(loc)
        sc = Vector(scale) * r
        vs = []
        for c in cos:
            p = Vector((c.x * sc.x, c.y * sc.y, c.z * sc.z))
            vs.append(bm.verts.new((R @ p if R else p) + o))
        for f in faces:
            fa = bm.faces.new([vs[i] for i in f])
            fa.smooth = True
        X.STATS["parts"] += 1
