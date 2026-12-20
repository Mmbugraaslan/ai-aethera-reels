"""
Istanbul · a steep street below the Galata Tower, rain at dusk (procedural, PRO_REAL city film).

The street climbs along +Y to the tower. cfg: neon = False | True (the empty sign over the
corner shop lights up: the "your brand" moment of the ad).
"""
import math
import random

import bpy
from mathutils import Vector

import citylib as C
import pro_real_ext as X
import pro_real_lib as L

DEFAULTS = dict(neon=False, seed=23, sign="VAŠ BREND")
HW = 2.7            # half street width
TOWER = (0.0, 104.0)


def zs(y):
    """Street height: climbs to the little square under the tower."""
    return 0.058 * min(max(y, -20.0), 84.0)


SHOTS = {
    # low on the wet cobbles, the tower closing the street
    "street": dict(loc=(0.5, -3.0, zs(-3.0) + 1.4), look=(0.0, 100.0, 29.0), lens=24, b=(-0.3, 0.25, 7.0)),
    # the row of shop fronts on the right, the dark sign in the middle
    "shops": dict(loc=(-2.0, 29.2, zs(29.2) + 1.55), look=(2.7, 34.4, zs(34.0) + 3.0), lens=21),
    # under the tower
    "tower": dict(loc=(0.3, 66.0, zs(66.0) + 1.45), look=(0.0, 104.0, 38.0), lens=19, b=(0.2, 0.3, 4.0)),
}

WALLS = ["plaster_ochre", "plaster_rose", "plaster_grey", "plaster_white", "plaster_blue",
         "plaster_ochre", "limestone"]
SHOP_NAMES = ["KAHVE", "KİTAP", "ANTİKA", "ÇAY EVİ", "LOKANTA", "PLAK", "FIRIN", "SAHAF",
              "BAKKAL", "TERZİ", "MEYHANE", "GALERİ", "ÇİÇEK", "KUAFÖR"]


def townhouse(B, rng, side, y0, y1, floors, wall, lit, texts, name=None, neon=None,
              shop_cloth="cloth_stripe"):
    """A terraced house on one side of the street. Facade in the plane x = side*HW."""
    w = y1 - y0
    yc = (y0 + y1) / 2
    zb = zs(y0)
    gh, fh = 3.9, 3.15
    h = gh + floors * fh
    depth = 11.0
    xf = side * HW
    xo = -side                    # toward the street
    B.box(wall, (depth, w - 0.04, h + 2.0), (side * (HW + depth / 2), yc, zb + h / 2 - 1.0))
    # plinth, string courses, cornice
    B.box("limestone_dark", (0.12, w, 0.8), (xf + xo * 0.05, yc, zs(yc) + 0.3))
    B.box("limestone", (0.3, w + 0.05, 0.22), (xf + xo * 0.13, yc, zb + gh + 0.1))
    B.box("limestone", (0.5, w + 0.1, 0.3), (xf + xo * 0.22, yc, zb + h - 0.05))
    B.box("limestone_dark", (0.36, w + 0.06, 0.14), (xf + xo * 0.16, yc, zb + h - 0.32))
    # roof: parapet + clutter, or a low tile roof
    if rng.random() < 0.55:
        B.box(wall, (0.25, w, 0.9), (xf + side * 0.12, yc, zb + h + 0.45))
        for k in range(rng.randint(1, 3)):
            B.cyl("lead", 0.45, 1.1, (side * (HW + rng.uniform(2, 6)), rng.uniform(y0 + 1, y1 - 1),
                                      zb + h + 1.3), seg=10)
            B.box("plaster_grey", (0.6, 0.6, 1.6),
                  (side * (HW + rng.uniform(1.5, 7)), rng.uniform(y0 + 1, y1 - 1), zb + h + 0.8))
    else:
        C.roof_hip(B, "tile_roof", side * (HW + depth / 2), yc, zb + h, w, depth, 2.2,
                   yaw=90, over=0.45, ridge=0.5)
    # upper floors: windows, shutters, balconies, a bay
    n = max(2, int(w / 1.95))
    bay = rng.random() < 0.45 and n >= 3
    bay_i = n // 2
    for fl in range(floors):
        zz = zb + gh + fl * fh + fh * 0.52
        for i in range(n):
            yy = y0 + (i + 0.5) * w / n
            in_bay = bay and i == bay_i and 0 < fl + 1 <= min(floors - 1, 3)
            px = xf + xo * (0.95 if in_bay else 0.03)
            key = "glass_dark"
            if rng.random() < lit:
                key = "glass_warm" if rng.random() < 0.7 else "glass_warm2"
            if in_bay:
                B.box(wall, (0.95, w / n * 0.92, fh), (xf + xo * 0.47, yy, zz - fh * 0.02))
                B.box("limestone", (1.05, w / n * 0.98, 0.14), (xf + xo * 0.5, yy, zz - fh * 0.52))
                for sy in (-1, 1):
                    B.box(key, (0.5, 0.05, 1.7), (xf + xo * 0.5, yy + sy * w / n * 0.47, zz))
            B.box(key, (0.06, 1.0, 1.75), (px, yy, zz))
            B.box("white_paint", (0.05, 1.12, 0.07), (px + xo * 0.02, yy, zz + 0.9))
            B.box("white_paint", (0.07, 0.05, 1.75), (px + xo * 0.02, yy, zz))
            B.box("white_paint", (0.07, 1.0, 0.05), (px + xo * 0.02, yy, zz + 0.3))
            B.box("limestone", (0.16, 1.25, 0.08), (px + xo * 0.06, yy, zz - 0.92))
            B.box("limestone", (0.1, 1.3, 0.16), (px + xo * 0.03, yy, zz + 1.02))
            if not in_bay and rng.random() < 0.3:       # french balcony
                B.box("limestone", (0.7, 1.5, 0.1), (xf + xo * 0.35, yy, zz - 0.95))
                for k in range(9):
                    B.box("iron", (0.025, 0.025, 0.95), (xf + xo * 0.68, yy - 0.72 + k * 0.18, zz - 0.42))
                B.box("iron", (0.04, 1.5, 0.04), (xf + xo * 0.68, yy, zz + 0.05))
                for sy in (-1, 1):
                    B.box("iron", (0.7, 0.03, 0.03), (xf + xo * 0.35, yy + sy * 0.74, zz + 0.05))
                if rng.random() < 0.5:
                    B.box("terracotta", (0.22, 0.22, 0.22), (xf + xo * 0.5, yy + 0.4, zz - 0.8))
                    C.bush(B, rng, xf + xo * 0.5, yy + 0.4, zz - 0.72, r=0.22)
            elif not in_bay and rng.random() < 0.35:
                for sy in (-1, 1):
                    B.box("wood_dark", (0.05, 0.46, 1.75), (px + xo * 0.05, yy + sy * 0.76, zz),
                          (0, 0, rng.uniform(-12, 12)))
            if rng.random() < 0.14:
                B.box("white_paint", (0.32, 0.8, 0.55), (xf + xo * 0.2, yy + 0.2, zz - 1.35))
    B.cyl("lead", 0.05, h, (xf + xo * 0.08, y1 - 0.2, zb + h / 2), seg=6)
    # ground floor: shop front
    lamps = []
    m = max(1, int(w / 4.2))
    for j in range(m):
        ys0 = y0 + j * w / m + 0.35
        ys1 = y0 + (j + 1) * w / m - 0.35
        yc2 = (ys0 + ys1) / 2
        sw = ys1 - ys0
        z0 = zs(yc2)
        gkey = "shop_warm" if rng.random() < 0.7 else "shop_cool"
        B.box("wood_dark", (0.14, sw, 3.0), (xf + xo * 0.05, yc2, z0 + 1.6))
        B.box(gkey, (0.08, sw - 1.35, 2.0), (xf + xo * 0.12, yc2 - 0.45, z0 + 1.7))
        B.box("glass_warm", (0.08, 0.8, 0.5), (xf + xo * 0.12, ys1 - 0.55, z0 + 2.75))
        gw = sw - 1.35                      # things on display, silhouetted against the lit shop
        B.box("wood_dark", (0.3, gw, 0.06), (xf + xo * 0.2, yc2 - 0.45, z0 + 0.75))
        for k in range(rng.randint(4, 7)):
            ph = rng.uniform(0.25, 1.1)
            B.box(rng.choice(("prod_a", "prod_b", "prod_c", "prod_d", "prod_e")),
                  (0.12, rng.uniform(0.16, 0.42), ph),
                  (xf + xo * 0.2, yc2 - 0.45 + rng.uniform(-gw / 2 + 0.2, gw / 2 - 0.2), z0 + 0.78 + ph / 2),
                  (0, 0, rng.uniform(-12, 12)))
        B.box("wood_dark", (0.1, 0.06, 2.0), (xf + xo * 0.14, yc2 - 0.45, z0 + 1.7))
        B.box("wood_mid", (0.09, 0.85, 2.15), (xf + xo * 0.11, ys1 - 0.55, z0 + 1.1))
        B.box("shop_warm", (0.1, 0.5, 1.2), (xf + xo * 0.13, ys1 - 0.55, z0 + 1.45))
        B.box("limestone_dark", (0.2, sw, 0.45), (xf + xo * 0.08, yc2, z0 + 0.25))
        # sign board + lettering
        is_neon = neon is not None and j == 0
        if is_neon:
            B.box("sign_dark", (0.12, sw - 0.1, 0.95), (xf + xo * 0.2, yc2, z0 + 3.5))
            B.box("iron", (0.16, sw, 0.06), (xf + xo * 0.2, yc2, z0 + 3.99))
            B.box("iron", (0.16, sw, 0.06), (xf + xo * 0.2, yc2, z0 + 3.01))
            texts.append((neon["text"], min(0.52, (sw - 0.6) / max(4, len(neon["text"])) * 1.45),
                          (xf + xo * 0.29, yc2, z0 + 3.5), side, "neon_cyan" if neon["on"] else "neon_off"))
            B.box("neon_pink" if neon["on"] else "neon_off", (0.05, sw - 0.9, 0.05), (xf + xo * 0.29, yc2, z0 + 3.13))
            if neon["on"]:
                lamps.append(("neon", (xf + xo * 1.1, yc2, z0 + 3.4)))
        else:
            dark = rng.random() < 0.55
            B.box("sign_dark" if dark else "sign_cream", (0.1, sw - 0.3, 0.7), (xf + xo * 0.18, yc2, z0 + 3.45))
            nm = rng.choice(SHOP_NAMES)
            texts.append((nm, min(0.4, (sw - 0.9) / max(4, len(nm)) * 1.4), (xf + xo * 0.25, yc2, z0 + 3.45),
                          side, ("ink_cream" if dark else "ink_dark")))
            clear = (side < 0 and 24.0 < yc2 < 38.0) or 60.0 < yc2 < 76.0 or -8.0 < yc2 < 4.0
            if rng.random() < 0.6 and not clear:
                C.awning(B, xf + xo * 0.16, yc2 - 0.3, z0 + 3.0, sw - 0.9, 1.25, yaw=-90 * side,
                         cloth=rng.choice(("cloth_stripe", "cloth_red", "cloth_teal", "cloth_cream")),
                         drop=0.45)
        lamps.append(("shop_w" if gkey == "shop_warm" else "shop_c", (xf + xo * 1.0, yc2, z0 + 2.2)))
        # things on the pavement
        r = rng.random()
        if r < 0.3:
            C.table_set(B, rng, xf + xo * 0.75, yc2 - 0.6, z0 + 0.02, chairs=2)
        elif r < 0.6:
            B.cyl("terracotta", 0.24, 0.45, (xf + xo * 0.45, ys0 + 0.3, z0 + 0.24), seg=10, r2=0.3)
            C.bush(B, rng, xf + xo * 0.45, ys0 + 0.3, z0 + 0.6, r=0.38)
        elif r < 0.8:
            for k in range(3):
                B.box("wood_mid", (0.5, 0.36, 0.3), (xf + xo * 0.5, ys0 + 0.4 + k * 0.42, z0 + 0.17),
                      (0, 0, rng.uniform(-6, 6)))
    # bracket lantern
    if rng.random() < 0.75:
        ly = y0 + 0.4
        lz = zs(ly) + 4.3
        B.tube("iron", (xf, ly, lz + 0.3), (xf + xo * 0.75, ly, lz + 0.4), 0.025)
        B.box("lamp_glass", (0.26, 0.26, 0.38), (xf + xo * 0.75, ly, lz + 0.15))
        B.cyl("iron", 0.22, 0.16, (xf + xo * 0.75, ly, lz + 0.42), seg=4, r2=0.03, rot=(0, 0, 45))
        lamps.append(("lamp", (xf + xo * 0.75, ly, lz - 0.1)))
    return lamps, zb + h


def build_tower(B, rng, zb):
    x, y = TOWER
    r = 8.2
    B.cyl("limestone_dark", r + 0.5, 2.0, (x, y, zb + 1.0), seg=28)
    B.cyl("stone_rough", r, 34.0, (x, y, zb + 2.0 + 17.0), seg=28, r2=r * 0.95)
    for k, zz in enumerate((9.0, 16.0, 23.0, 30.0)):     # slit windows spiralling up
        for j in range(4):
            a = math.radians(-90 + (j - 1.5) * 34 + k * 9)
            B.box("glass_warm", (0.55, 0.14, 1.5),
                  (x + math.cos(a) * r * 0.975, y + math.sin(a) * r * 0.975, zb + zz),
                  (0, 0, math.degrees(a) + 90))
    z1 = zb + 36.0
    B.cyl("limestone", r * 0.98, 0.5, (x, y, z1 + 0.25), seg=28)
    # arcade storey with tall lit arches
    B.cyl("limestone", r * 0.93, 7.0, (x, y, z1 + 4.0), seg=28)
    for j in range(14):
        a = 2 * math.pi * j / 14
        B.box("glass_warm2", (1.5, 0.16, 3.6), (x + math.cos(a) * r * 0.925, y + math.sin(a) * r * 0.925,
                                                z1 + 3.4), (0, 0, math.degrees(a) + 90))
        B.cyl("glass_warm2", 0.75, 0.16, (x + math.cos(a) * r * 0.925, y + math.sin(a) * r * 0.925, z1 + 5.2),
              rot=(90, 0, math.degrees(a) + 90), seg=12)
    z2 = z1 + 7.5
    # balcony on corbels
    B.cyl("limestone_dark", r * 0.93, 1.2, (x, y, z2 + 0.2), seg=28, r2=r * 1.12)
    B.cyl("limestone", r * 1.14, 0.25, (x, y, z2 + 0.95), seg=28)
    for j in range(42):
        a = 2 * math.pi * j / 42
        B.box("iron", (0.05, 0.05, 1.1), (x + math.cos(a) * r * 1.1, y + math.sin(a) * r * 1.1, z2 + 1.6))
    B.cyl("iron", r * 1.1, 0.06, (x, y, z2 + 2.15), seg=42, cap=False)
    B.cyl("lamp_glass", r * 1.08, 0.06, (x, y, z2 + 1.12), seg=42, cap=False)
    # upper drum with windows
    B.cyl("limestone", r * 0.8, 5.5, (x, y, z2 + 3.8), seg=28)
    for j in range(16):
        a = 2 * math.pi * j / 16
        B.box("glass_warm", (1.0, 0.14, 2.6), (x + math.cos(a) * r * 0.8, y + math.sin(a) * r * 0.8, z2 + 3.6),
              (0, 0, math.degrees(a) + 90))
    z3 = z2 + 6.55
    B.cyl("limestone_dark", r * 0.86, 0.5, (x, y, z3 + 0.25), seg=28)
    # the cone
    B.cyl("lead", r * 0.88, 13.0, (x, y, z3 + 0.5 + 6.5), seg=28, r2=0.12)
    B.cyl("gold", 0.07, 3.4, (x, y, z3 + 13.5 + 1.5), seg=6)
    B.ball("gold", 0.34, (x, y, z3 + 13.9), subdiv=2)
    B.ball("gold", 0.22, (x, y, z3 + 14.7), subdiv=2)
    return z2 + 1.0


def build(cfg=None):
    cfg = {**DEFAULTS, **(cfg or {})}
    rng = random.Random(cfg["seed"])
    col = L.collection("ISTANBUL")
    M = C.Mats(wet=True, lit=True)
    C.base_specs(M, warm_k=2600, gain=0.55)
    warm = (*L.kelvin_rgb(2800), 1.0)
    cool = (*L.kelvin_rgb(5200), 1.0)
    M.add("shop_warm", "glass", "#3a3026", rough=0.05, emission=(warm, 3.4), cls="emissive")
    M.add("shop_cool", "glass", "#2a3238", rough=0.05, emission=(cool, 2.6), cls="emissive")
    for nm, hx in (("prod_a", "#7a2f26"), ("prod_b", "#1f5a55"), ("prod_c", "#a8842f"), ("prod_d", "#d8cfbc"),
                   ("prod_e", "#2a2f4a")):
        M.add(nm, "plain", hx, rough=0.6, grime=0.1)
    B = C.Batch("istanbul", M, col)

    # street: wet cobbles with a centre drain line
    def ground(x, y):
        return zs(y) - 0.035 * (1 - min(1.0, abs(x) / 0.5)) + C.fbm(x, y, 0, 0.6, 2) * 0.012
    C.terrain_patch("street", M, "cobble", -HW - 0.3, HW + 0.3, -22.0, 86.0, ground, nx=14, ny=110,
                    col=col)
    zp = zs(84.0)
    B.box("cobble", (70.0, 60.0, 0.5), (0.0, 84.0 + 30.0, zp - 0.25))
    for side in (-1, 1):             # kerb stones
        B.box("limestone_dark", (0.24, 106.0, 0.2), (side * (HW - 0.12), 31.0, zs(31.0) + 0.02),
              (math.degrees(math.atan(0.058)), 0, 0))

    texts, lamps, tops = [], [], {}
    for side in (-1, 1):
        y = -22.0
        k = 0
        while y < 82.0:
            w = rng.uniform(6.5, 10.5)
            y1 = min(y + w, 84.0)
            neon = None
            if side == 1 and y < 32.0 < y1 + 3.0 and y1 != 32.0 and y < 31.9:
                y1 = 32.0
            elif side == 1 and abs(y - 32.0) < 1e-6:
                y1 = 40.0
                neon = dict(text=cfg["sign"], on=cfg["neon"])
            lm, top = townhouse(B, rng, side, y, y1, rng.choice((3, 4, 4, 5)), WALLS[(k * 3 + (side > 0)) % len(WALLS)],
                                0.5, texts, neon=neon)
            lamps += lm
            tops[(side, k)] = (y, y1, top)
            y = y1
            k += 1
    # the square: houses left and right of the tower, and a low wall
    for side in (-1, 1):
        for j in range(3):
            xx = side * (17.0 + j * 9.5)
            C.house(B, rng, xx, 100.0 + rng.uniform(-3, 6), zp, 9.0, 11.0, floors=rng.choice((3, 4)), fh=3.2,
                    yaw=0, wall=rng.choice(WALLS), roof="tile_roof", roof_kind="hip", lit=0.5,
                    sides="f", bay=1.9, chimney=False)
    for side in (-1, 1):
        C.tree(B, rng, side * 9.5, 92.0, zp, h=7.5, r=2.4, leaf="foliage_dark")
        lx, ly, lz = C.lamp_post(B, side * 6.0, 88.5, zp, h=4.4)
        lamps.append(("lamp", (lx, ly, lz)))
    gal_z = build_tower(B, rng, zp)

    # wires and strings of bulbs across the street
    for y in range(4, 80, 7):
        za = zs(y) + rng.uniform(8.5, 11.5)
        B.wire("black", (-HW, y, za), (HW, y + rng.uniform(-2, 2), za + rng.uniform(-0.8, 0.8)), sag=0.35,
               r=0.012, n=8)
    for y in (10, 22, 34, 46, 58, 70):
        za = zs(y) + 6.3
        C.string_lights(B, (-HW + 0.1, y, za), (HW - 0.1, y + 1.5, za + 0.2), n=11, sag=0.55)
    # a few umbrellas left open outside a cafe
    for yy, cl in ((13.0, "cloth_red"), (51.0, "cloth_cream")):
        C.parasol(B, rng, -HW + 1.05, yy, zs(yy), r=1.05, h=2.35, cloth=cl)
        C.table_set(B, rng, -HW + 1.05, yy, zs(yy) + 0.02, chairs=2)
    B.flush()
    for i, (txt, size, loc, side, key) in enumerate(texts):
        C.sign_text(f"sign_{i}", txt, size, loc, face="-x" if side > 0 else "+x", mat=M(key), col=col)

    # light: overcast dusk, the street lit by its own windows
    C.sky("rain", (-0.35, 0.9, 0.12), seed=7.0, cloud_scale=1.3, strength=2.2, light=3.2,
          horizon="#b4bccb", mid="#6f7d96", zenith="#3c4a68", away="#5d6a82", cloud_dark="#39425a",
          cloud_lit="#c0c6d2", sun=(0.5, "#b8c6e6"))
    wcol = L.kelvin_rgb(2500)
    for kind, loc in lamps:
        if kind == "lamp":
            L.add_light("POINT", "lamp", loc, 70, color=wcol, size=0.18, col=col)
        elif kind == "neon":
            L.add_light("AREA", "neon", loc, 150, color=(0.3, 0.85, 1.0), size=2.2, size_y=0.6,
                        rotation_deg=(0, 90, 0), col=col)
        else:
            c = L.kelvin_rgb(2900) if kind == "shop_w" else L.kelvin_rgb(5000)
            L.add_light("AREA", kind, loc, 26, color=c, size=2.0, size_y=1.6,
                        rotation_deg=(0, 90 if loc[0] > 0 else -90, 0), col=col)
    # the tower is floodlit
    for a in (-150, -90, -30):
        ar = math.radians(a)
        p = Vector((TOWER[0] + math.cos(ar) * 17.0, TOWER[1] + math.sin(ar) * 17.0, zp + 1.0))
        ob = L.add_light("SPOT", "flood", tuple(p), 30000, color=(1.0, 0.68, 0.4), spot_deg=84, blend=0.7,
                         size=1.0, col=col)
        ob.rotation_euler = (Vector((TOWER[0], TOWER[1], zp + 42.0)) - p).to_track_quat("-Z", "Y").to_euler()
    L.add_light("POINT", "gallery", (TOWER[0], TOWER[1] - 9.5, gal_z + 1.0), 350, color=wcol, size=0.5, col=col)
    cam = L.add_camera(SHOTS["street"]["loc"], look_at=SHOTS["street"]["look"], lens=SHOTS["street"]["lens"])
    cam.data.clip_end = 5000
    return dict(camera=cam, M=M, exposure=0.35, look="punchy", sun=(-0.35, 0.9, 0.12),
                stats=X.scene_stats())
