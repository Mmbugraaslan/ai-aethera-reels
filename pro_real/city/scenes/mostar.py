"""
Mostar · Stari most over the Neretva (procedural, PRO_REAL city film).

X east, Y north (upstream), Z up. The river runs toward the camera (-Y).
cfg: time = "golden" (low sun behind the west tower) | "dusk" (blue hour, lights on)
"""
import math
import random

import bpy

import citylib as C
import pro_real_ext as X
import pro_real_lib as L

DEFAULTS = dict(time="golden", seed=11)

SHOTS = {
    # low on the river, the whole arch, water running at us
    "wide": dict(loc=(3.5, -62.0, 1.7), look=(-0.5, 0.0, 14.0), lens=21, b=(-0.4, 0.4, 10.0)),
    # restaurant terrace on the west bank, bridge behind the tables
    "terrace": dict(loc=(-27.6, -46.4, 6.6), look=(-13.0, -6.0, 11.2), lens=22, b=(0.8, 0.0, 1.4)),
    # long lens on the crown, east tower and the minaret
    "crown": dict(loc=(-9.0, -46.0, 9.0), look=(7.0, 0.0, 20.0), lens=52),
}

R_ARCH, ZC_ARCH, A_ARCH = 14.64, 3.86, 14.4


def chan(y):
    return 4.0 * math.sin(y / 90.0) + 0.0075 * max(0.0, y - 30.0) ** 2


def half_w(y):
    return 14.4 + (0.12 * -y if y < 0 else 0.05 * y)


def bank_d(x, y):
    return abs(x - chan(y)) - half_w(y)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def zf(x, y):
    d = bank_d(x, y)
    if d < -1.5:
        return -2.0
    n = C.fbm(x, y, 0.0, 0.07, 4)
    n2 = C.fbm(x, y, 3.1, 0.33, 3)
    if d < 0:
        return -2.0 + (d + 1.5) * 1.45 + n2 * 0.15
    beach = min(d, 3.0) / 3.0
    cliff = 9.0 * smooth((d - 2.0) / 7.5)
    slope = max(0.0, d - 9.0) * 0.15
    z = 0.18 + beach * 0.9 + cliff + slope + n * 1.7 * smooth(d / 5) + n2 * 0.45 * smooth(d / 2)
    # the restaurant terrace is cut into the west bank
    ex = max(-43.0 - x, x + 19.0, 0.0)
    ey = max(-51.5 - y, y + 21.0, 0.0)
    k = smooth(max(ex, ey) / 2.5)
    return min(z, 4.9) * (1 - k) + z * k


def intr(x):
    return ZC_ARCH + math.sqrt(max(0.0, R_ARCH ** 2 - x * x))


def deck(x):
    return 19.7 - 4.6 * (min(abs(x), 21.0) / 21.0) ** 1.2


def build_bridge(B):
    n = 56
    xs = [-21.0 + 42.0 * i / n for i in range(n + 1)]
    for i in range(n):
        x0, x1 = xs[i], xs[i + 1]
        b0 = intr(x0) if abs(x0) < A_ARCH else -2.0
        b1 = intr(x1) if abs(x1) < A_ARCH else -2.0
        if abs(x0) < A_ARCH <= abs(x1) or abs(x1) < A_ARCH <= abs(x0):
            b0 = b1 = min(b0, b1) if min(b0, b1) > 0 else 6.5
        t0, t1 = deck(x0), deck(x1)
        B.hexa("limestone", [(x0, -2, b0), (x1, -2, b1), (x1, 2, b1), (x0, 2, b0)],
               [(x0, -2, t0), (x1, -2, t1), (x1, 2, t1), (x0, 2, t0)])
        # cornice + parapets follow the hump
        B.hexa("limestone_dark",
               [(x0, -2.14, t0 - 0.2), (x1, -2.14, t1 - 0.2), (x1, 2.14, t1 - 0.2),
                (x0, 2.14, t0 - 0.2)],
               [(x0, -2.14, t0), (x1, -2.14, t1), (x1, 2.14, t1), (x0, 2.14, t0)])
        for ya, yb in ((-2.02, -1.74), (1.74, 2.02)):
            B.hexa("limestone", [(x0, ya, t0), (x1, ya, t1), (x1, yb, t1), (x0, yb, t0)],
                   [(x0, ya, t0 + 0.92), (x1, ya, t1 + 0.92), (x1, yb, t1 + 0.92),
                    (x0, yb, t0 + 0.92)])
            B.hexa("limestone_dark",
                   [(x0, ya - 0.05, t0 + 0.92), (x1, ya - 0.05, t1 + 0.92),
                    (x1, yb + 0.05, t1 + 0.92), (x0, yb + 0.05, t0 + 0.92)],
                   [(x0, ya - 0.05, t0 + 1.02), (x1, ya - 0.05, t1 + 1.02),
                    (x1, yb + 0.05, t1 + 1.02), (x0, yb + 0.05, t0 + 1.02)])
        # walking surface with the raised ribs
        B.hexa("paving", [(x0, -1.74, t0), (x1, -1.74, t1), (x1, 1.74, t1), (x0, 1.74, t0)],
               [(x0, -1.74, t0 + 0.05), (x1, -1.74, t1 + 0.05), (x1, 1.74, t1 + 0.05),
                (x0, 1.74, t0 + 0.05)])
    # voussoir ring, proud of both faces
    m = 46
    phi0 = math.asin(A_ARCH / R_ARCH)
    for i in range(m):
        p0 = -phi0 + 2 * phi0 * i / m
        p1 = -phi0 + 2 * phi0 * (i + 1) / m
        ri, ro = R_ARCH - 0.02, R_ARCH + 0.78

        def pt(p, r, y):
            return (r * math.sin(p), y, ZC_ARCH + r * math.cos(p))
        gap = 0.004
        B.hexa("limestone_dark" if i % 2 else "stone_rough",
               [pt(p0 + gap, ri, -2.08), pt(p1 - gap, ri, -2.08), pt(p1 - gap, ri, 2.08),
                pt(p0 + gap, ri, 2.08)],
               [pt(p0 + gap, ro, -2.08), pt(p1 - gap, ro, -2.08), pt(p1 - gap, ro, 2.08),
                pt(p0 + gap, ro, 2.08)])
    # abutments: stepped masonry growing out of the rock
    for s in (-1, 1):
        B.box("limestone_dark", (9.0, 7.0, 9.0), (s * 19.0, 0, 3.5))
        B.box("stone_rough", (6.0, 9.0, 5.0), (s * 18.0, 0, 1.0))
        B.box("limestone", (5.0, 5.4, 8.0), (s * 23.0, 0, 11.0))


def build_towers(B, rng, lit):
    # west: Halebija, square with a low stone pyramid
    x, z0, zt = -27.0, 9.0, 29.0
    B.box("limestone_dark", (8.0, 9.0, zt - z0), (x, 0.5, (z0 + zt) / 2))
    C.roof_hip(B, "slab_roof", x, 0.5, zt, 8.0, 9.0, 3.2, over=0.5, ridge=0.05)
    for zz in (15.0, 20.0, 25.0):
        for yy in (-2.2, 2.4):
            B.box("glass_warm" if lit and rng.random() < 0.6 else "glass_dark",
                  (0.07, 0.7, 1.3), (x + 4.03, yy + 0.5, zz))
        B.box("glass_warm" if lit and rng.random() < 0.6 else "glass_dark", (0.7, 0.07, 1.3),
              (x + 1.2, -4.03, zz))
    B.box("limestone", (5.0, 6.0, 9.0), (x - 5.5, -1.0, 13.5))
    C.roof_hip(B, "slab_roof", x - 5.5, -1.0, 18.0, 5.0, 6.0, 1.8)
    # gate passage roof over the deck end
    B.box("limestone", (2.4, 5.0, 3.0), (-22.2, 0, deck(21) + 3.9))
    # east: Tara, half-round, heavier
    x, z0, zt = 27.5, 8.0, 30.5
    B.cyl("limestone_dark", 7.2, zt - z0, (x, 0.0, (z0 + zt) / 2), seg=22)
    B.cyl("limestone", 7.5, 0.5, (x, 0.0, zt - 0.2), seg=22)
    B.cyl("slab_roof", 7.9, 3.4, (x, 0.0, zt + 1.7), seg=22, r2=0.3)
    for k in range(5):
        a = math.radians(200 + k * 35)
        for zz in (16.0, 22.0, 26.5):
            B.box("glass_warm" if lit and rng.random() < 0.5 else "glass_dark",
                  (0.6, 0.1, 1.1), (x + math.cos(a) * 7.2, math.sin(a) * 7.2, zz),
                  (0, 0, math.degrees(a) + 90))
    B.box("limestone", (2.4, 5.0, 3.0), (22.2, 0, deck(21) + 3.9))
    B.box("limestone", (7.0, 8.0, 8.0), (36.0, 3.0, 14.0))
    C.roof_hip(B, "slab_roof", 36.0, 3.0, 18.0, 7.0, 8.0, 2.2)


def build_town(B, rng, lit_share):
    walls = ["limestone", "stone_rough", "plaster_white", "limestone", "plaster_ochre",
             "limestone_dark"]
    placed = []

    def free(x, y, r):
        if abs(y) < 9 and abs(x) < 45:          # bridge + towers
            return False
        if -52 < y < -22 and -42 < x < -19:      # terrace + restaurant
            return False
        if 36 < y < 74 and 22 < x < 54:          # mosque
            return False
        return all((x - px) ** 2 + (y - py) ** 2 > (r + pr) ** 2 for px, py, pr in placed)

    for side in (-1, 1):
        for row, d0 in enumerate((6.5, 15.0, 25.0, 37.0, 51.0, 66.0)):
            y = -72.0 if row else -64.0
            while y < 235:
                w, dd = rng.uniform(6.0, 10.0), rng.uniform(5.5, 8.5)
                d = d0 + rng.uniform(-1.5, 2.5)
                x = chan(y) + side * (half_w(y) + d + dd / 2)
                r = max(w, dd) * 0.52
                if free(x, y, r) and rng.random() < 0.9:
                    floors = rng.choice((2, 2, 3) if row else (2, 3, 3))
                    z0 = min(zf(x, y), zf(x - side * dd / 2, y)) - 0.2
                    yaw = side * -90 + math.degrees(math.atan2(4.0 / 90 * math.cos(y / 90), 1)) \
                        + rng.uniform(-9, 9)
                    wall = rng.choice(walls)
                    C.house(B, rng, x, y, z0, w, dd, floors=floors, fh=rng.uniform(2.7, 3.1),
                            yaw=yaw, wall=wall,
                            roof="slab_roof" if rng.random() < 0.75 else "tile_roof_x",
                            roof_kind="hip", lit=lit_share, sides="fblr",
                            shutters="wood_dark" if rng.random() < 0.5 else None)
                    B.box("stone_rough", (w + 0.3, dd + 0.3, 7.0), (x, y, z0 - 3.5), (0, 0, yaw))
                    placed.append((x, y, r))
                    if rng.random() < 0.55:
                        tx, ty = x + rng.uniform(-6, 6), y + rng.uniform(4.5, 7.5)
                        if free(tx, ty, 1.5):
                            (C.cypress if rng.random() < 0.45 else C.tree)(
                                B, rng, tx, ty, zf(tx, ty) - 0.3,
                                h=rng.uniform(6.5, 11.0))
                y += w + rng.uniform(1.5, 5.0)
    # scrub hanging on the cliffs
    for i in range(260):
        y = rng.uniform(-80, 200)
        side = rng.choice((-1, 1))
        d = rng.uniform(1.5, 9.0)
        x = chan(y) + side * (half_w(y) + d)
        if abs(y) < 7 or (-52 < y < -22 and side < 0):
            continue
        C.bush(B, rng, x, y, zf(x, y) - 0.1, r=rng.uniform(0.5, 1.3),
               leaf="foliage" if rng.random() < 0.7 else "foliage_dark")
    # boulders in the shallows
    for i in range(46):
        y = rng.uniform(-82, 60)
        side = rng.choice((-1, 1))
        x = chan(y) + side * (half_w(y) - rng.uniform(-0.5, 3.2))
        r = rng.uniform(0.35, 1.5)
        B.ball("rock", r, (x, y, rng.uniform(-0.3, 0.25) * r),
               scale=(rng.uniform(0.9, 1.5), rng.uniform(0.9, 1.4), rng.uniform(0.5, 0.8)),
               subdiv=2, rot=(rng.uniform(-15, 15), rng.uniform(-15, 15), rng.uniform(0, 180)))


def build_mosque(B, rng, lit):
    x, y = 38.0, 55.0
    z0 = zf(x, y) - 0.5
    B.box("stone_rough", (14.0, 14.0, 8.0), (x, y, z0 - 3.0))
    B.box("limestone", (12.0, 12.0, 9.5), (x, y, z0 + 4.75))
    B.cyl("limestone", 6.3, 1.6, (x, y, z0 + 10.3), seg=8)
    C.dome(B, "lead", x, y, z0 + 11.0, 6.0, drum="limestone", drum_h=1.0)
    for sx in (-1, 1):
        for zz in (z0 + 3.0, z0 + 6.6):
            B.box("glass_warm" if lit else "glass_dark", (1.0, 0.1, 1.8),
                  (x + sx * 3.2, y - 6.03, zz))
    # portico with three small domes
    for i in (-1, 0, 1):
        B.box("limestone", (0.5, 0.5, 4.2), (x + i * 4.0 - 2.0, y - 9.5, z0 + 2.1))
        C.dome(B, "lead", x + i * 4.0, y - 8.0, z0 + 4.6, 1.75, finial=None, sub=2)
    B.box("limestone", (0.5, 0.5, 4.2), (x + 6.0, y - 9.5, z0 + 2.1))
    B.box("limestone", (13.0, 3.6, 0.5), (x, y - 8.0, z0 + 4.4))
    C.minaret(B, x - 8.2, y - 5.0, z0, h=32.0, r=1.0, lit=lit)
    # a second, distant minaret upstream on the west bank
    C.minaret(B, -46.0, 118.0, zf(-46.0, 118.0), h=27.0, r=0.95, lit=lit)
    C.dome(B, "lead", -52.0, 122.0, zf(-52, 122) + 8.0, 4.5, drum="limestone")
    B.box("limestone", (9.5, 9.5, 8.0), (-52.0, 122.0, zf(-52, 122) + 4.0))


def build_terrace(B, rng, lit):
    """Restaurant terrace on the west bank, downstream of the bridge."""
    cx, cy, zt = -26.8, -36.0, 5.0
    B.box("stone_rough", (11.0, 22.0, 7.5), (cx, cy, zt - 3.75))
    B.box("paving", (11.0, 22.0, 0.12), (cx, cy, zt + 0.06))
    xr = cx + 5.5                      # river edge
    # iron railing
    for i in range(23):
        yy = cy - 11.0 + i * 1.0
        B.box("iron", (0.04, 0.04, 1.0), (xr - 0.08, yy, zt + 0.6))
    B.box("iron", (0.05, 22.0, 0.05), (xr - 0.08, cy, zt + 1.1))
    B.box("iron", (0.03, 22.0, 0.03), (xr - 0.08, cy, zt + 0.55))
    for yy in (cy - 11.0, cy + 11.0):
        B.box("iron", (11.0, 0.05, 0.05), (cx, yy, zt + 1.1))
    # the restaurant building behind
    hx = cx - 9.5
    C.house(B, rng, hx, cy, zt, 18.0, 8.0, floors=2, fh=3.0, yaw=90, wall="limestone",
            roof="slab_roof", lit=0.9 if lit else 0.0, sides="f", bay=2.6, ww=1.1, wh=1.6,
            shutters="wood_dark", chimney=True, door=False)
    B.box("stone_rough", (8.4, 18.4, 8.0), (hx, cy, zt - 4.0))
    C.awning(B, hx + 4.02, cy - 4.0, zt + 2.75, 6.5, 2.6, yaw=90, cloth="cloth_stripe")
    C.awning(B, hx + 4.02, cy + 4.6, zt + 2.75, 6.5, 2.6, yaw=90, cloth="cloth_stripe")
    B.box("wood_dark", (0.08, 1.5, 2.3), (hx + 4.02, cy + 0.3, zt + 1.15))
    B.box("glass_warm" if lit else "glass_dark", (0.06, 1.1, 1.6), (hx + 4.05, cy + 0.3, zt + 1.3))
    # sign board
    B.box("sign_dark", (0.1, 5.2, 0.9), (hx + 4.06, cy - 4.0, zt + 3.55))
    # tables, parasols, planters
    spots = [(-1.8, -8.2), (2.2, -7.0), (-1.2, -3.2), (2.6, -2.0), (-2.0, 2.2), (2.4, 3.6),
             (-0.8, 7.4), (2.8, 8.4)]
    for i, (dx, dy) in enumerate(spots):
        C.table_set(B, rng, cx + dx, cy + dy, zt + 0.12, yaw=rng.uniform(0, 90),
                    chairs=rng.choice((2, 4, 4)), cloth="cloth_cream" if i % 2 else None)
    for dx, dy, cl in ((2.3, -7.0, "cloth_cream"), (2.5, 3.6, "cloth_red"),
                       (-1.6, -3.0, "cloth_cream"), (-0.8, 7.4, "cloth_cream")):
        C.parasol(B, rng, cx + dx + 0.5, cy + dy + 0.4, zt + 0.12, r=1.55, h=2.55, cloth=cl)
    for i in range(6):
        yy = cy - 10.2 + i * 4.1
        B.cyl("terracotta", 0.3, 0.5, (xr - 0.55, yy, zt + 0.37), seg=10, r2=0.36)
        C.bush(B, rng, xr - 0.55, yy, zt + 0.75, r=0.42,
               leaf="foliage" if i % 2 else "foliage_dark")
    # string lights between posts
    posts = [(xr - 0.3, cy - 10.6), (xr - 0.3, cy), (xr - 0.3, cy + 10.6),
             (cx - 5.2, cy - 10.6), (cx - 5.2, cy), (cx - 5.2, cy + 10.6)]
    for px, py in posts:
        B.cyl("wood_dark", 0.05, 3.3, (px, py, zt + 1.65), seg=6)
    top = zt + 3.25
    for a, b in ((0, 1), (1, 2), (3, 4), (4, 5), (0, 3), (1, 4), (2, 5), (0, 4), (1, 5)):
        C.string_lights(B, (*posts[a], top), (*posts[b], top), n=12, sag=0.45,
                        bulb="bulb" if lit else "lamp_glass")
    # A-board at the entrance
    B.box("sign_dark", (0.06, 0.62, 0.95), (cx - 3.6, cy - 10.2, zt + 0.6), (0, 14, 0))
    return (hx + 4.13, cy - 4.0, zt + 3.55), (cx - 3.56, cy - 10.2, zt + 0.68)


def build(cfg=None):
    cfg = {**DEFAULTS, **(cfg or {})}
    dusk = cfg["time"] == "dusk"
    rng = random.Random(cfg["seed"])
    col = L.collection("MOSTAR")
    M = C.Mats(wet=False, lit=dusk)
    C.base_specs(M, gain=1.0)
    M.add("hill", "foliage", "#6a6f52", rough=0.95, leaf_scale=0.09, bump=0.15)
    M.put("rock", C.rock_material(color="#a39884", dark="#5a5245"))
    M.put("water", C.water_material(deep="#0c3b38" if not dusk else "#0a2a33",
                                    shallow="#2f9a84" if not dusk else "#1f6a72",
                                    rough=0.06, wave=0.45, scale=0.45), cls="water")
    B = C.Batch("mostar", M, col)

    # river + banks
    wp = L.plane("water", (700.0, 900.0), (0.0, 250.0, 0.0), col=col, mat=M("water"))
    C.terrain_patch("banks", M, "rock", -110.0, 230.0, -100.0, 250.0, zf, nx=210, ny=220, col=col)

    def far_z(x, y):
        h = 150 * math.exp(-((x + 230) ** 2 / 190 ** 2 + (y - 400) ** 2 / 150 ** 2))
        h += 210 * math.exp(-((x - 250) ** 2 / 230 ** 2 + (y - 470) ** 2 / 170 ** 2))
        h += 60 * math.exp(-((x - 20) ** 2 / 300 ** 2 + (y - 620) ** 2 / 120 ** 2))
        d = max(0.0, abs(x) - 26)
        return 6 + min(d * 0.2, 18) + h + C.fbm(x, y, 1.0, 0.012, 4) * 14
    C.terrain_patch("hills", M, "hill", -560.0, 620.0, 150.0, 760.0, far_z, nx=80, ny=50,
                    col=col)

    build_bridge(B)
    build_towers(B, rng, dusk)
    build_town(B, rng, 0.62 if dusk else 0.0)
    build_mosque(B, rng, dusk)
    sign_loc, board_loc = build_terrace(B, rng, dusk)

    # bridge approaches (Kujundziluk) and lamp posts
    lamps = []
    for s in (-1, 1):
        B.box("cobble", (40.0, 4.4, 0.4), (s * 51.0, 0.0, deck(21) - 0.15))
        B.box("stone_rough", (40.0, 5.0, 12.0), (s * 51.0, 0.0, deck(21) - 6.3))
        for k in range(4):
            lamps.append(C.lamp_post(B, s * (33.0 + k * 9.0), -2.6, deck(21) + 0.05, h=3.6))
    for yy in (-45.0, -30.0):
        lamps.append(C.lamp_post(B, -22.0, yy, 5.1, h=3.4))
    # foreground: boulders + an overhanging fig branch (depth cue, moves in the wind)
    for (bx, by, r) in ((10.5, -52.0, 1.6), (12.5, -48.0, 1.2), (-7.5, -50.5, 1.0),
                        (9.0, -55.5, 0.7), (-11.0, -45.0, 1.7), (14.0, -41.0, 2.0)):
        B.ball("rock", r, (bx, by, r * 0.15), scale=(1.3, 1.1, 0.62), subdiv=3,
               rot=(8, -6, by * 7))

    bx, by = 13.5, -47.0
    B.hexa("wood_mid", [(bx - 0.5, by - 2.0, 0.0), (bx + 0.5, by - 2.0, 0.0), (bx + 0.5, by + 2.0, 0.0),
                        (bx - 0.5, by + 2.0, 0.0)],
           [(bx - 0.85, by - 2.4, 0.55), (bx + 0.85, by - 2.4, 0.55), (bx + 0.85, by + 2.6, 0.6),
            (bx - 0.85, by + 2.6, 0.6)])
    B.box("wood_dark", (1.5, 0.25, 0.05), (bx, by - 0.6, 0.45))
    B.box("wood_dark", (1.5, 0.25, 0.05), (bx, by + 0.9, 0.45))
    B.flush()
    C.sign_text("sign_rest", "RESTORAN", 0.5, sign_loc, face="+x", mat=M("ink_cream"), col=col)
    C.sign_text("sign_board", "MENI", 0.16, board_loc, face=(76, 0, 90), mat=M("ink_cream"),
                col=col)

    # light
    sun = (-0.78, -0.38, 0.3) if not dusk else (-0.5, 0.86, 0.02)
    C.sky("dusk" if dusk else "golden", sun, seed=5.0 if not dusk else 3.0)
    if dusk:
        warm = L.kelvin_rgb(2700)
        for (lx, ly, lz) in lamps:
            L.add_light("POINT", "lamp", (lx, ly, lz), 260, color=warm, size=0.2, col=col)
        # the arch is floodlit from both banks
        for s in (-1, 1):
            ob = L.add_light("SPOT", "flood", (s * 17.0, -16.0, 2.0), 6500, color=(1.0, 0.62, 0.3),
                             spot_deg=70, blend=0.6, size=0.6, col=col)
            from mathutils import Vector
            ob.rotation_euler = (Vector((s * 2.0, 0.0, 15.0)) - Vector(ob.location)) \
                .to_track_quat("-Z", "Y").to_euler()
        L.add_light("AREA", "terrace_glow", (-27.0, -36.0, 8.1), 420, color=warm, size=9.0,
                    size_y=20.0, col=col)
        L.add_light("POINT", "mosque", (38.0, 44.0, zf(38, 55) + 3.0), 1500, color=warm, size=0.5,
                    col=col)
    cam = L.add_camera(SHOTS["wide"]["loc"], look_at=SHOTS["wide"]["look"],
                       lens=SHOTS["wide"]["lens"])
    return dict(camera=cam, M=M, exposure=0.1 if not dusk else 1.1, look="punchy",
                sun=sun, water_z=0.0, stats=X.scene_stats())
