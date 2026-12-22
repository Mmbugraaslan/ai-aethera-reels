"""
Konjic · Stara cuprija, six stone arches over the Neretva, snow at blue hour, lit windows on both banks.
Bridge along X at y = 0, river runs along Y (to -Y), camera downstream.
"""
import math
import random

import numpy as np

import citylib as C
import pro_real_ext as X
import pro_real_lib as L
import real as R

SPANS = [12.2, 13.6, 14.8, 14.8, 13.6, 12.2]
PIER = 3.4
HW = 2.5
SHOTS = {
    "wide": dict(loc=(-37.0, -72.0, 3.4), look=(12.0, 0.0, 11.0), lens=22, b=(1.4, 0.4, 8.0)),
    "deck": dict(loc=(-41.0, 0.6, 11.4), look=(10.0, -7.0, 11.0), lens=24, b=(0.0, 0.1, 6.0)),
    "bank": dict(loc=(36.5, -38.0, 6.6), look=(-14.0, 14.0, 12.0), lens=26, b=(-1.2, 0.3, 6.0)),
}


def layout():
    tot = sum(SPANS) + PIER * (len(SPANS) - 1)
    x = -tot / 2
    out = []
    for s in SPANS:
        out.append((x, x + s))
        x += s + PIER
    return out, tot


def deck_z(x, tot):
    return 10.6 - 2.3 * (abs(x) / (tot / 2)) ** 1.7


def ground(x, y):
    """river 64 m wide between low quays, town terraces, then the snowy Prenj behind"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    cx = 6 * np.sin(y / 120.0)
    d = np.abs(x - cx) - 32
    n = R.nfbm(x, y, .02, 5, 3)
    bank = R.sstep(0, 6, d) * 4.2
    town = R.sstep(40, 220, d) * 38 * (1 + .4 * R.nfbm(x, y, .006, 3, 8))
    mtn = R.sstep(250, 900, y) * (260 + 320 * R.nfbm(x, y, .0025, 5, 14, ridged=True)) + R.sstep(260, 700, np.abs(x)) * 120 * (.7 + .5 * R.nfbm(x, y, .004, 4, 15, ridged=True))
    z = np.where(d < 0, np.maximum(-3.0, d * .4), bank + town + mtn + n * (.3 + 6 * R.sstep(60, 300, d)))
    return z


def gz(x, y):
    return float(ground(np.array([x]), np.array([y]))[0])


def bridge(B, rng, posts):
    arcs, tot = layout()
    x0, x1 = -tot / 2 - 8, tot / 2 + 8

    def strip(a, b, bot_a, bot_b):
        ta, tb = deck_z(a, tot), deck_z(b, tot)
        B.hexa("bridge", [(a, -HW, bot_a), (b, -HW, bot_b), (b, HW, bot_b), (a, HW, bot_a)],
               [(a, -HW, ta), (b, -HW, tb), (b, HW, tb), (a, HW, ta)])
    zs = 1.6
    for a, b in arcs:
        s, c = b - a, (a + b) / 2
        n = 16
        rise = s * .5

        def intr(x):
            t = min(1.0, abs(x - c) / (s / 2))
            return zs + rise * (.92 * math.sqrt(max(0, 1 - t * t)) + .08 * (1 - t))
        xs = [c - s / 2 * math.cos(math.pi * i / n) for i in range(n + 1)]
        for p, q in zip(xs, xs[1:]):
            strip(p, q, intr(p), intr(q))
        m = 21
        ps = [c - (s / 2) * math.cos(math.pi * i / m) for i in range(m + 1)]
        for i, (p, q) in enumerate(zip(ps, ps[1:])):
            def out(x, r):
                t = (x - c) / (s / 2)
                return (c + (x - c) * (1 + r / (s / 2)), intr(x) + r * math.sqrt(max(0.0, 1 - t * t * .96)))
            pi, qi, po, qo = (p, intr(p)), (q, intr(q)), out(p, .6), out(q, .6)
            for sg in (-1, 1):
                y0, y1 = sorted((sg * (HW + .06), sg * (HW - .3)))
                B.hexa("bridge_v1" if i % 2 else "bridge_v2",
                       [(pi[0], y0, pi[1]), (qi[0], y0, qi[1]), (qi[0], y1, qi[1]), (pi[0], y1, pi[1])],
                       [(po[0], y0, po[1]), (qo[0], y0, qo[1]), (qo[0], y1, qo[1]), (po[0], y1, po[1])])
    for (a, b), (c_, d_) in zip(arcs, arcs[1:]):
        p, q = b, c_
        strip(p, q, -3.0, -3.0)
        m = (p + q) / 2
        for sg in (-1, 1):
            top = 5.2
            tri0 = [(p - .1, sg * HW, -3), (q + .1, sg * HW, -3), (m, sg * (HW + 3.0), -3)]
            tri1 = [(x, y, top) for x, y, _ in tri0]
            for i in range(3):
                j = (i + 1) % 3
                B.quad("bridge", [tri0[i], tri0[j], tri1[j], tri1[i]])
            lip = [(p - .25, sg * HW, top), (q + .25, sg * HW, top), (m, sg * (HW + 3.25), top)]
            ap = (m, sg * (HW + .05), top + 2.6)
            B.quad("snow", lip)
            B.quad("bridge_trim", [lip[0], lip[2], ap]); B.quad("bridge_trim", [lip[2], lip[1], ap])
        B.hexa("bridge_wet", [(p - .5, -HW - 3.4, -3), (q + .5, -HW - 3.4, -3), (q + .5, HW + 3.4, -3), (p - .5, HW + 3.4, -3)],
               [(p - .35, -HW - 1.0, .45), (q + .35, -HW - 1.0, .45), (q + .35, HW + 1.0, .45), (p - .35, HW + 1.0, .45)])
    strip(x0, arcs[0][0], -3.0, -3.0)
    strip(arcs[-1][1], x1, -3.0, -3.0)
    x = x0
    while x < x1 - .1:
        w = min(rng.uniform(1.2, 1.8), x1 - x)
        for sg in (-1, 1):
            j = rng.uniform(-.012, .012)
            ta, tb = deck_z(x, tot) - .1, deck_z(x + w, tot) - .1
            y0, y1 = sorted((sg * (HW + .1) + j, sg * (HW - .28) + j))
            B.hexa(rng.choice(("bridge_v1", "bridge_v2", "bridge_trim")),
                   [(x + .008, y0, ta), (x + w - .008, y0, tb), (x + w - .008, y1, tb), (x + .008, y1, ta)],
                   [(x + .008, y0, ta + .95 + j), (x + w - .008, y0, tb + .95 + j), (x + w - .008, y1, tb + .95 + j), (x + .008, y1, ta + .95 + j)])
            # snow roll on the parapet
            B.ball("snow", 1.0, (x + w / 2, sg * (HW - .09), (ta + tb) / 2 + 1.0), scale=(w * .56, .24, .1), subdiv=2)
        x += w
    n = 80
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        ta, tb = deck_z(a, tot), deck_z(b, tot)
        B.hexa("snow", [(a, -HW + .25, ta - .1), (b, -HW + .25, tb - .1), (b, HW - .25, tb - .1), (a, HW - .25, ta - .1)],
               [(a, -HW + .25, ta + .08), (b, -HW + .25, tb + .08), (b, HW - .25, tb + .08), (a, HW - .25, ta + .08)])
    # a path trodden through the snow
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        ta, tb = deck_z(a, tot), deck_z(b, tot)
        j = .25 * math.sin(i * .7)
        B.hexa("slush", [(a, -.5 + j, ta + .06), (b, -.5 + j, tb + .06), (b, .5 + j, tb + .06), (a, .5 + j, ta + .06)],
               [(a, -.5 + j, ta + .09), (b, -.5 + j, tb + .09), (b, .5 + j, tb + .09), (a, .5 + j, ta + .09)])
    for xp in np.linspace(x0 + 6, x1 - 6, 6):
        for sg in (-1, 1):
            z = deck_z(xp, tot) + .9
            posts.append(C.lamp_post(B, float(xp), sg * (HW - .1), z, h=3.0))
    return tot


def build(cfg=None):
    rng = random.Random(13)
    rs = np.random.RandomState(13)
    col = L.collection("KONJIC")
    M = C.Mats(wet=False, lit=True)
    R.base_specs(M)
    R.extra_specs(M)
    R.snow_specs(M)
    for k, c, v in (("bridge", "#b0a894", .2), ("bridge_v1", "#bab29d", .1), ("bridge_v2", "#9e9785", .1), ("bridge_trim", "#958e7c", .16), ("bridge_wet", "#4c4a40", .2)):
        M.add(k, "wall", c, rough=.88, panel=(.9, .4) if k in ("bridge", "bridge_wet") else None, joint_w=.012, joint=(.38, .36, .33, 1), vary=v,
              streaks=.75 if k in ('bridge', 'bridge_wet') else .15, grain=14, blot=.5, blot_scale=.8, bump=.75, rise=0)
    M.add("quaywall", "wall", "#7d776b", rough=.9, panel=(.8, .38), joint_w=.018, joint=(.35, .34, .32, 1), vary=.3, streaks=.9, blot=.5, bump=.9, rise=0)
    M.add("slush", "plain", "#3a3d42", rough=.3)
    M.put("water", R.river_material(deep="#0b1a1a", shallow="#1b3532", rough=.04, wave=.4, scale=1.0, flow=(0, -1), foam=.15), cls="water")
    M.put("hillsnow", R.slope_material("hillsnow", "#c9d0da", "#b8c1cd", "#dfe4ea", rock="#59585a", rock_dark="#2c2c30", lo=.5, hi=.72, scale=.02), cls="static")
    M.S['glass_warm']['emission'] = (M.S['glass_warm']['emission'][0], 2.4)
    M.S['glass_warm2']['emission'] = (M.S['glass_warm2']['emission'][0], 1.8)
    B = C.Batch("kj", M, col)
    lights, posts = [], []

    L.plane("water", (1200, 2400), (0, 500, 0), col=col, mat=M("water"))
    for x0, x1, y0, y1, nx, ny in ((-420, 420, -300, 420, 400, 340), (-1800, 1800, 410, 2600, 260, 200)):
        xx, yy = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
        R.grid_mesh("hillsnow", np.stack([xx, yy, ground(xx, yy)], -1), M("hillsnow"), col)
    for x0, x1 in ((-1800, -420), (420, 1800)):
        xx, yy = np.meshgrid(np.linspace(x0 - 6, x1 + 6, 140), np.linspace(-300, 424, 110))
        R.grid_mesh("hillsnow", np.stack([xx, yy, ground(xx, yy) - .4], -1), M("hillsnow"), col)
    # stone quays with a snow roll
    for sg in (-1, 1):
        for y in np.arange(-260, 300, 8.0):
            cx = 6 * math.sin(y / 120.0) + sg * 32.3
            B.box("quaywall", (1.2, 8.2, 5.2), (cx, y + 4, -.6))

    tot = bridge(B, rng, posts)

    # town: houses stepping up from both quays, lit windows
    placed = [(0, 0, 8), (-37, -72, 18), (36.5, -38, 16)]
    n = 0
    for _ in range(6000):
        x = rs.choice((-1, 1)) * (40 + 220 * rs.uniform() ** 1.6)
        y = rs.uniform(-130, 260)
        d = abs(x - 6 * math.sin(y / 120.0)) - 32
        if d < 6 or n > 300 or (abs(y) < 7 and abs(x) < 70):
            continue
        w, dd = rs.uniform(8, 12), rs.uniform(7.5, 10)
        r = max(w, dd) * .6
        if any((x - a) ** 2 + (y - b) ** 2 < (r + c) ** 2 for a, b, c in placed):
            continue
        placed.append((x, y, r))
        n += 1
        yaw = (90 if x > 0 else -90) + rs.uniform(-20, 20)
        R.rhouse(B, rng, x, y, min(gz(x, y), gz(x - math.copysign(dd / 2, x), y)) - .4, w, dd, floors=rng.choice((2, 2, 3)), yaw=yaw,
                 wallk=rng.choice(("plaster_white", "plaster_white", "plaster_ochre", "plaster_grey", "plaster_rose")), roof="tile_old", sides="frl" if d < 60 else "f",
                 lit=.5 if d < 120 else .38, snow=.26, over=.55, base="stone_rough", door=d < 40, chim=1)
    for mx, my, h in ((-62, 34, 26), (74, 120, 24), (-120, 170, 24)):
        z = gz(mx, my) - .5
        C.minaret(B, mx, my, z, h=h, r=.85, seg=16, wall="plaster_white", lit=True)
        B.box("plaster_white", (9, 9, 6.5), (mx + (7 if mx < 0 else -7), my, z + 3.2))
        R.hip_roof(B, "tile_old", mx + (7 if mx < 0 else -7), my, z + 6.5, 9, 9, 3.6, snow=.26)
        lights.append(((mx, my - 2.5, z + h * .72), 380))

    # trees: bare willows and limes on the banks, spruces up the slopes
    bare = [R.broad_tree(f"bare{i}", M, 70 + i, h=9, bare=True, bark="bark_r", maxl=5, cfg=dict(kids=(8, 6, 5, 4, 3), segs=(6, 5, 4, 3, 3, 2))) for i in range(3)]
    con = [R.conifer(f"con{i}", M, i, h=15, whorls=20, twigs=9, w=.32) for i in range(3)]
    for sg in (-1, 1):
        for y in np.arange(-180, 240, 9.0):
            x = 6 * math.sin(y / 120.0) + sg * rs.uniform(35.5, 38)
            if abs(y) < 9 or math.hypot(x + 37, y + 72) < 12 or math.hypot(x - 36.5, y + 38) < 12:
                continue
            R.place(bare[rs.randint(3)], col, (x, y, gz(x, y) - .2), rs.uniform(0, 6), rs.uniform(.8, 1.15))
    pts = R.scatter_xy(rs, -900, 900, -280, 1600, 9000, 7.0, density=lambda x, y: np.clip(.3 + 1.4 * R.nfbm(x, y, .01, 3, 60) + R.sstep(300, 500, np.abs(x) + y * .5), 0, 1) * (np.abs(x) > 60))
    keep = [(x, y) for x, y in pts if not any((x - a) ** 2 + (y - b) ** 2 < (c + 2) ** 2 for a, b, c in placed)] if len(pts) else []
    for x, y in keep:
        q = con if rs.uniform() < .7 else bare
        R.place(q[rs.randint(len(q))], col, (x, y, gz(x, y) - .3), rs.uniform(0, 6), rs.uniform(.8, 1.4))
    # quay lamps
    for sg in (-1, 1):
        for y in np.arange(-150, 160, 18.0):
            if abs(y) < 10:
                continue
            x = 6 * math.sin(y / 120.0) + sg * 34.2
            posts.append(C.lamp_post(B, x, float(y), gz(x, y) + .1, h=4.4))
    for (x, y, z) in posts:
        B.ball("snow", .25, (x, y, z + .45), scale=(1, 1, .5), subdiv=2)
    B.flush()
    R.snowify(amount=.95)

    sun = R.phys_sky(elev=-2.0, rot=245, strength=.55, aerosol=2.0,
                     clouds=dict(cover=.9, lit="#4a5d82", near="#8a7f99", dark="#33425e", scale=1.0, seed=6.0, f=.5, rim=1.1, soft=.3, opacity=.98),
                     fog=("#5a6d90", .2, .8), light=1.25)
    warm = L.kelvin_rgb(2650)
    for (x, y, z) in posts:
        L.add_light("POINT", "lamp", (x, y, z - .35), 170, color=warm, size=.18, col=col)
    for (p, e) in lights:
        L.add_light("POINT", "min", tuple(p), e, color=L.kelvin_rgb(2750), size=.3, col=col)
    cam = L.add_camera(SHOTS["wide"]["loc"], look_at=SHOTS["wide"]["look"], lens=25)
    cam.data.clip_end = 6000
    return dict(camera=cam, M=M, exposure=0.75, look="base", sun=(0, 1, .2), water_z=0.0, stats=X.scene_stats())
