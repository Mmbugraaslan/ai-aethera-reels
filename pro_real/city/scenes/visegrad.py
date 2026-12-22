"""
Visegrad · Mehmed-pasa Sokolovic bridge over the Drina at dawn, fog between the hills.
Bridge along X at y = 0, river runs along Y, camera downstream (-Y).
"""
import math
import random

import numpy as np

import citylib as C
import pro_real_ext as X
import pro_real_lib as L
import real as R

SHOTS = {
    "wide": dict(loc=(-71.0, -46.0, 3.0), look=(-6.0, 0.0, 10.5), lens=25, b=(1.2, 0.5, 9.0)),
    "deck": dict(loc=(-46.0, 0.9, 14.3), look=(4.0, -0.2, 14.9), lens=26, b=(0.0, 0.1, 7.0)),
    "air": dict(loc=(-118.0, -118.0, 58.0), look=(12.0, 8.0, 2.0), lens=30, b=(10.0, -2.0, 14.0)),
}
SPANS = [10.7, 11.6, 12.2, 13.2, 14.2, 14.8, 14.6, 14.0, 13.2, 12.2, 11.2]
PIER = 3.7
HW = 3.6


def layout():
    tot = sum(SPANS) + PIER * (len(SPANS) - 1)
    x = -tot / 2
    out = []
    for s in SPANS:
        out.append((x, x + s))
        x += s + PIER
    return out, tot


def deck_z(x, tot):
    return 13.4 - 2.6 * (abs(x) / (tot / 2)) ** 1.6


def ground(x, y):
    """valley: river 150 m wide, steep wooded hills"""
    cx = 26 * np.sin((y - 20) / 210.0) - 26 * math.sin(-20 / 210.0) - 0.00028 * np.maximum(y - 60, 0) ** 2
    d = np.abs(x - cx) - (83 + 6 * np.sin(y / 70))
    n = R.nfbm(x, y, 0.012, 5, 3)
    r = R.nfbm(x, y, 0.0045, 5, 8, ridged=True)
    bank = R.sstep(0, 9, d) * 6.5
    hill = R.sstep(16, 260, d) * (95 + 95 * r + 0.16 * np.clip(y, -200, 900)) + np.clip(d - 230, 0, None) * 0.18
    z = np.where(d < 0, np.maximum(-3.0, d * 0.4), bank + hill + n * (1.0 + 16 * R.sstep(30, 200, d)))
    return z, d


def gz(x, y):
    z, d = ground(np.array([x], float), np.array([y], float))
    return float(z[0])


def bridge(B, rng):
    arcs, tot = layout()
    kap = (arcs[5][1] + arcs[6][0]) / 2          # kapia pier (6th)
    x0, x1 = -tot / 2 - 9, tot / 2 + 9

    def strip(a, b, bot_a, bot_b):
        ta, tb = deck_z(a, tot), deck_z(b, tot)
        B.hexa("bridge", [(a, -HW, bot_a), (b, -HW, bot_b), (b, HW, bot_b), (a, HW, bot_a)],
               [(a, -HW, ta), (b, -HW, tb), (b, HW, tb), (a, HW, ta)])
        for sg in (-1, 1):
            y0, y1 = sorted((sg * (HW + 0.22), sg * (HW - 0.02)))
            B.hexa("bridge_trim", [(a, y0, ta - .42), (b, y0, tb - .42), (b, y1, tb - .42), (a, y1, ta - .42)],
                   [(a, y0, ta - .12), (b, y0, tb - .12), (b, y1, tb - .12), (a, y1, ta - .12)])
    zs = 2.4
    for a, b in arcs:                           # arch barrels, slightly pointed
        s, c = b - a, (a + b) / 2
        n = 16
        rise = s * 0.56

        def intr(x):
            t = min(1.0, abs(x - c) / (s / 2))
            return zs + rise * (0.9 * math.sqrt(max(0, 1 - t * t)) + 0.1 * (1 - t))
        xs = [c - s / 2 * math.cos(math.pi * i / n) for i in range(n + 1)]
        for p, q in zip(xs, xs[1:]):
            strip(p, q, intr(p), intr(q))
        # voussoirs
        m = 23
        ps = [c - (s / 2) * math.cos(math.pi * i / m) for i in range(m + 1)]
        for i, (p, q) in enumerate(zip(ps, ps[1:])):
            def out(x, r):
                t = (x - c) / (s / 2)
                return (c + (x - c) * (1 + r / (s / 2)), intr(x) + r * math.sqrt(max(0.0, 1 - t * t * 0.96)))
            pi, qi, po, qo = (p, intr(p)), (q, intr(q)), out(p, 0.72), out(q, 0.72)
            for sg in (-1, 1):
                y0, y1 = sorted((sg * (HW + 0.07), sg * (HW - 0.3)))
                B.hexa("bridge_v1" if i % 2 else "bridge_v2",
                       [(pi[0], y0, pi[1]), (qi[0], y0, qi[1]), (qi[0], y1, qi[1]), (pi[0], y1, pi[1])],
                       [(po[0], y0, po[1]), (qo[0], y0, qo[1]), (qo[0], y1, qo[1]), (po[0], y1, po[1])])
    # piers with pointed cutwaters and stepped caps
    for (a, b), (c_, d_) in zip(arcs, arcs[1:]):
        p, q = b, c_
        strip(p, q, -3.0, -3.0)
        m = (p + q) / 2
        for sg, dep in ((-1, 3.4), (1, 3.4)):
            top = 7.6
            tri0 = [(p - .15, sg * HW, -3), (q + .15, sg * HW, -3), (m, sg * (HW + dep), -3)]
            tri1 = [(x, y, top) for x, y, _ in tri0]
            for i in range(3):
                j = (i + 1) % 3
                B.quad("bridge", [tri0[i], tri0[j], tri1[j], tri1[i]])
            lip = [(p - .3, sg * HW, top), (q + .3, sg * HW, top), (m, sg * (HW + dep + .25), top)]
            lip2 = [(x, y, top + .25) for x, y, _ in lip]
            for i in range(3):
                B.quad("bridge_trim", [lip[i], lip[(i + 1) % 3], lip2[(i + 1) % 3], lip2[i]])
            ap = (m, sg * (HW + .05), top + 3.1)
            B.quad("bridge_trim", lip2)
            B.quad("bridge_trim", [lip2[0], lip2[2], ap]); B.quad("bridge_trim", [lip2[2], lip2[1], ap])
        # footing just above the water
        B.hexa("bridge_wet", [(p - .5, -HW - 3.9, -3), (q + .5, -HW - 3.9, -3), (q + .5, HW + 3.9, -3), (p - .5, HW + 3.9, -3)],
               [(p - .35, -HW - 1.2, .55), (q + .35, -HW - 1.2, .55), (q + .35, HW + 1.2, .55), (p - .35, HW + 1.2, .55)])
    strip(x0, arcs[0][0], -3.0, -3.0)
    strip(arcs[-1][1], x1, -3.0, -3.0)
    # parapets and paving, in blocks
    x = x0
    while x < x1 - 0.1:
        w = min(rng.uniform(1.3, 1.9), x1 - x)
        for sg in (-1, 1):
            if abs(x + w / 2 - kap) < 4.2:
                continue
            j = rng.uniform(-.015, .015)
            ta, tb = deck_z(x, tot) - .12, deck_z(x + w, tot) - .12
            y0, y1 = sorted((sg * (HW + .12) + j, sg * (HW - .3) + j))
            B.hexa(rng.choice(("bridge_v1", "bridge_v2", "bridge_trim")),
                   [(x + .008, y0, ta), (x + w - .008, y0, tb), (x + w - .008, y1, tb), (x + .008, y1, ta)],
                   [(x + .008, y0, ta + 1.12 + j), (x + w - .008, y0, tb + 1.12 + j), (x + w - .008, y1, tb + 1.12 + j), (x + .008, y1, ta + 1.12 + j)])
        x += w
    n = 90
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        ta, tb = deck_z(a, tot), deck_z(b, tot)
        B.hexa("deck_stone", [(a, -HW, ta - .1), (b, -HW, tb - .1), (b, HW, tb - .1), (a, HW, ta - .1)],
               [(a, -HW, ta + .02), (b, -HW, tb + .02), (b, HW, tb + .02), (a, HW, ta + .02)])
    # kapia: the platform widens on both sides; sofa downstream, tall inscription wall upstream
    zt = deck_z(kap, tot)
    for sg in (-1, 1):
        y0, y1 = sorted((sg * HW, sg * (HW + 3.0)))
        B.box("bridge", (8.2, 3.0, 1.3), (kap, sg * (HW + 1.5), zt - .65))
        for k in range(4):                       # corbels
            B.box("bridge_trim", (8.0 - k * .1, 2.9 - k * .75, .5), (kap, sg * (HW + 1.45 - k * .37), zt - 1.5 - k * .5))
        for sx in (-1, 1):
            B.box("bridge_v1", (.42, 3.2, 1.15), (kap + sx * 3.95, sg * (HW + 1.55), zt + .55))
        B.box("bridge_v2", (8.3, .42, 1.15), (kap, sg * (HW + 3.0), zt + .55))
        B.box("bridge_trim", (7.2, .75, .5), (kap, sg * (HW + 2.45), zt + .25))
    B.box("bridge_v1", (4.4, .6, 5.2), (kap, HW + 3.0, zt + 2.4))
    B.box("bridge_trim", (4.8, .8, .3), (kap, HW + 3.0, zt + 5.1))
    B.box("tarih", (2.4, .06, 1.1), (kap, HW + 2.68, zt + 3.7))
    B.box("tarih", (2.4, .06, 1.1), (kap, HW + 2.68, zt + 2.2))
    return kap, tot


def build(cfg=None):
    rng = random.Random(4)
    rs = np.random.RandomState(4)
    col = L.collection("VISEGRAD")
    M = C.Mats(wet=False, lit=False)
    R.base_specs(M)
    R.extra_specs(M)
    for k, c, v in (("bridge", "#a89f8b", .22), ("bridge_v1", "#b3a992", .1), ("bridge_v2", "#97907f", .1), ("bridge_trim", "#8d8674", .16), ("bridge_wet", "#4c4a40", .2)):
        M.add(k, "wall", c, rough=.88, panel=(.95, .42) if k in ("bridge", "bridge_wet") else None, joint_w=.012, joint=(.38, .36, .33, 1), vary=v,
              streaks=.75 if k in ('bridge', 'bridge_wet') else .15, grain=14, blot=.5, blot_scale=.8, bump=.75, rise=0)
    M.add("tarih", "wall", "#cfc8b8", rough=.6, streaks=.3)
    M.add("deck_stone", "pavers", "#8d877a", rough=.7, wet=.5, bump=.8, tile=(.62, .4), cls="ground")
    M.put("terrain", R.ground_material("terrain", "#4a4c26", "#5f5b30", "#34351d", scale=.05, cls_scale=1.5))
    M.put("water", R.river_material(deep="#122722", shallow="#26463b", rough=.03, wave=.12, scale=.5), cls="water")
    B = C.Batch("vg", M, col)

    L.plane("water", (1400, 2600), (0, 700, 0), col=col, mat=M("water"))
    for x0, x1, y0, y1, nx, ny in ((-330, 330, -260, 420, 330, 340), (-1100, 1100, 412, 1900, 260, 170)):
        xx, yy = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
        zz, _ = ground(xx, yy)
        R.grid_mesh("terrain", np.stack([xx, yy, zz], -1), M("terrain"), col)
    # masks behind the camera side are not needed: hills left / right of the 1st patch
    for x0, x1 in ((-1100, -330), (330, 1100)):
        xx, yy = np.meshgrid(np.linspace(x0 - 8, x1 + 8, 120), np.linspace(-260, 424, 110))
        zz, _ = ground(xx, yy)
        R.grid_mesh("terrain", np.stack([xx, yy, zz - .4], -1), M("terrain"), col)

    kap, tot = bridge(B, rng)

    # forests
    con = [R.conifer(f"con{i}", M, i, h=rng.uniform(15, 20), whorls=20, twigs=9, w=.34) for i in range(3)]
    dec = [R.broad_tree(f"dec{i}", M, 20 + i, h=12, leaf=k, leaves=3800, size=.34, maxl=3) for i, k in
           enumerate(("leaf_rust", "leaf_gold", "leaf_dark", "leaf_autumn"))]

    def dens(x, y):
        z, d = ground(x, y)
        clear = R.nfbm(x, y, .011, 3, 40)
        return np.where((d > 12), np.clip(.8 + 1.5 * clear + R.sstep(20, 90, d) * .5, 0, 1), 0) * (np.hypot(x + 71, y + 46) > 24)
    for box, n, md in (((-300, 300, -150, 330), 9000, 4.3), ((-650, 650, 330, 1150), 6500, 8.0)):
        pts = R.scatter_xy(rs, *box, n, md, density=dens)
        z, d = ground(pts[:, 0], pts[:, 1])
        mix = R.nfbm(pts[:, 0], pts[:, 1], .014, 3, 77) + R.sstep(20, 180, d) * .5 - .15 + rs.normal(size=len(pts)) * .22
        P = np.column_stack([pts, z - .3])
        R.forest(con, col, rs, P[mix > 0], s=(.75, 1.25) if md < 8 else (1.0, 1.5))
        R.forest(dec, col, rs, P[mix <= 0], s=(.7, 1.15) if md < 8 else (1.0, 1.4))
    # near bank: boulders, grass, reeds and one good tree leaning over the frame
    rocks = [R.rock_mesh(f"rk{i}", M, i) for i in range(5)]
    for i in range(110):
        y = rs.uniform(-75, 60)
        side = -1 if rs.uniform() < .75 else 1
        for _ in range(1):
            x = side * (83 + rs.uniform(-2.5, 5))
            z = gz(x, y)
            R.place(rocks[i % 5], col, (x, y, max(z, -.2)), rs.uniform(0, 6), rs.uniform(.25, 1.1))
    gr = [R.grass_clump(f"gr{i}", M, i, n=60, h=.55, r=.5) for i in range(3)]
    pts = R.scatter_xy(rs, -96, -66, -62, -10, 2600, .35, density=lambda x, y: (ground(x, y)[1] > 1.0) * 1.0)
    for x, y in pts:
        R.place(gr[rs.randint(3)], col, (x, y, gz(x, y)), rs.uniform(0, 6), rs.uniform(.6, 1.4))
    hero = R.broad_tree("hero", M, 91, h=11, leaf="leaf_gold", leaves=30000, size=.1, maxl=4)
    R.place(hero, col, (-86.5, -24.0, gz(-86.5, -24)), 1.0, 1.0)
    R.place(hero, col, (-90.0, -8.0, gz(-90, -8)), 3.0, .9)
    # a few houses on the far bank
    for i in range(15):
        y = rs.uniform(-60, 210)
        x = 83 + rs.uniform(22, 80)
        zz, d = ground(np.array([x]), np.array([y]))
        if d[0] > 14:
            R.rhouse(B, rng, x, y, float(zz[0]) - .4, rs.uniform(8, 11), rs.uniform(7, 9), floors=2, yaw=-90 + rs.uniform(-15, 15),
                     wallk=rng.choice(("plaster_white", "plaster_ochre")), roof="tile_red", sides="fr", base="stone_rough")
    B.flush()

    sun = R.phys_sky(elev=15, rot=-14, strength=.15, aerosol=3.0,
                     clouds=dict(cover=.42, lit="#d9cfc6", near="#ffd9ad", dark="#8f97a6", scale=1.0, seed=2.2, f=.5, rim=1.25, soft=.22),
                     sun=(4.2, "#ffc48e", 1.5), light=1.35)
    cam = L.add_camera(SHOTS["wide"]["loc"], look_at=SHOTS["wide"]["look"], lens=25)
    cam.data.clip_end = 6000
    return dict(camera=cam, M=M, exposure=0.95, look="base", sun=sun, water_z=0.0, stats=X.scene_stats())
