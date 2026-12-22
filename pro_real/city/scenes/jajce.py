"""
Jajce · the Pliva waterfall dropping into the Vrbas in the middle of the old town.
Cliff line around y = 0, lip at z = 22, Vrbas at z = 0, camera downstream side (-Y).
"""
import math
import random

import numpy as np

import citylib as C
import pro_real_ext as X
import pro_real_lib as L
import real as R

SHOTS = {
    "wide": dict(loc=(9.0, -64.0, 4.2), look=(-3.0, 0.0, 18.5), lens=25, b=(-0.8, 0.8, 9.0)),
    "close": dict(loc=(-19.5, -23.5, 3.4), look=(3.0, -2.0, 10.6), lens=22, b=(1.6, 0.5, 2.2)),
    "air": dict(loc=(40.0, -84.0, 66.0), look=(-8.0, 26.0, 21.0), lens=31, b=(-7.0, -3.0, 12.0)),
}
LIP = 22.0


def yc(x):
    """cliff line: an amphitheatre around the fall"""
    x = np.asarray(x, float)
    return -0.0125 * np.maximum(np.abs(x) - 14, 0) ** 1.75 + 1.6 * R.nfbm(x, x * 0 + 3.3, .08, 4, 2)


def bed_x(b):
    return 20 * np.sin(np.maximum(b - 8, 0) / 52.0) + .0016 * np.maximum(b - 90, 0) ** 2


def top_z(x, y):
    """ground above the cliff"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    back = y - yc(x)
    b0 = np.maximum(back, 0)
    river = R.sstep(1.0, .72, np.abs(x - bed_x(b0)) / (22.5 - 8.5 * R.sstep(10, 90, b0)))      # Pliva bed
    base = LIP + 1.2 + 5.5 * R.sstep(15, 42, np.abs(x)) + .045 * np.maximum(back, 0)
    hill = 74 * np.exp(-(((x + 34) / 74) ** 2 + ((y - 215) / 92) ** 2) * 1.1)
    far = 150 * R.sstep(300, 900, y) * (0.7 + .6 * R.nfbm(x, y, .003, 4, 5, ridged=True)) + 70 * R.sstep(110, 420, np.abs(x)) * (.6 + .8 * R.nfbm(x, y, .005, 4, 9, ridged=True))
    z = base + hill + far + R.nfbm(x, y, .05, 4, 6) * (.8 + 2.5 * R.sstep(60, 200, y))
    bed = LIP - 1.0
    k = river * R.sstep(330, 250, y)
    return z * (1 - k) + bed * k


def tz(x, y):
    return float(top_z(np.array([x]), np.array([y]))[0])


def cliff(M, col):
    ns, nt = 620, 230
    s = np.linspace(-120, 120, ns)
    t = np.linspace(-.12, 1, nt)
    S, T = np.meshgrid(s, t)
    ztop = top_z(S, yc(S) + 1.2)
    Z = ztop * T
    talus = (1 - .85 * R.sstep(24, 17, np.abs(S))) * 9.0 * np.clip(1 - T * 2.2, 0, 1) ** 2.0 * (0.55 + .6 * R.nfbm(S, S * 0, .09, 3, 31) + .35)
    ledge = 1.5 * np.sin(Z * .8 + 2.5 * R.nfbm(S, Z, .07, 3, 12)) * .5
    d = 2.6 * R.nfbm(S, Z * .8, .10, 6, 21, ridged=True) + 1.2 * R.nfbm(S, Z * 1.6, .55, 5, 22) + ledge
    lean = 2.2 * (1 - T)
    Y = yc(S) - lean - talus - d * R.sstep(1.0, .9, T) + 1.2 * R.sstep(.93, 1, T)
    Z = Z + .5 * R.nfbm(S * 1.3, Y + Z, .5, 4, 23) * R.sstep(1.0, .93, T)
    R.grid_mesh("cliff", np.stack([S, Y, Z], -1), M("cliff_r"), col)
    return S, Y, Z


def falls(M, col, rs):
    """main curtain + side strands, each a ballistic sheet torn by noise"""
    def sheet(x0, x1, z0, z1, v0, off, seed, nx, nt=150, spread=.10, k="fall"):
        x = np.linspace(x0, x1, nx)
        T = np.linspace(0, math.sqrt(2 * (z0 - z1) / 9.81), nt)
        X_, T_ = np.meshgrid(x, T)
        v = v0 + .7 * R.nfbm(X_, X_ * 0, .3, 3, seed)
        Z = z0 + .3 * R.nfbm(X_, X_ * 0 + 9, .45, 4, 71) - .5 * 9.81 * T_ ** 2
        Y = yc(X_) + off + .5 * R.nfbm(X_, X_ * 0 + 4, .6, 3, 72) - v * T_ * 1.15 - .22 * R.nfbm(X_ * 1.5, Z * .1, 1.0, 3, seed + 4) * (.3 + T_)
        w = (X_ - (x0 + x1) / 2) * (1 + spread * T_)
        R.grid_mesh("fall", np.stack([(x0 + x1) / 2 + w, Y, Z], -1), M(k), col)
    sheet(-15.8, 15.8, LIP + .25, -.4, 2.2, .4, 3, 260)
    sheet(-15.0, 15.0, LIP + .2, -.4, 2.9, .4, 9, 260, k="fall2")
    sheet(-13.0, 5.0, LIP + .15, -.4, 3.7, .3, 19, 200, k="fall3")
    sheet(3.0, 14.0, LIP + .15, -.4, 3.5, .3, 24, 160, k="fall3")
    sheet(-22.5, -17.5, LIP + 1.0, 4.0, 1.7, -.2, 21, 60, k="fall2")
    sheet(18.0, 21.5, LIP + .8, 2.0, 1.9, -.4, 27, 50, k="fall3")
    sheet(24.0, 26.0, LIP + 1.6, 1.0, 1.7, -.8, 33, 30, k="fall2")


def fortress(B, rng, cx, cy):
    z0 = tz(cx, cy)
    pts = [(-40, -20), (-14, -31), (16, -28), (36, -12), (38, 12), (18, 27), (-12, 29), (-38, 14)]
    pts = [(cx + a, cy + b) for a, b in pts]
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        ln = math.hypot(bx - ax, by - ay)
        yaw = math.degrees(math.atan2(by - ay, bx - ax))
        zt = max(tz(ax, ay), tz(bx, by)) + 7.5
        B.box("fort", (ln + 1.5, 1.7, 22), ((ax + bx) / 2, (ay + by) / 2, zt - 11), (0, 0, yaw))
        n = int(ln / 1.9)
        for i in range(n):
            if rng.random() < .16:
                continue
            t = (i + .5) / n
            B.box("fort", (1.05, .7, 1.1), (ax + (bx - ax) * t, ay + (by - ay) * t, zt + .5), (0, 0, yaw))
    for (tx, ty), h, r in ((pts[1], 13, 4.2), (pts[3], 11, 3.6)):
        B.cyl("fort", r, h + 14, (tx, ty, tz(tx, ty) + h / 2 - 7), seg=18)
    x, y = cx - 8, cy - 4
    B.box("fort", (6.5, 6.5, 16), (x, y, z0 + 8))
    R.hip_roof(B, "shingle", x, y, z0 + 16, 6.5, 6.5, 3.4, over=.5)


def build(cfg=None):
    rng = random.Random(7)
    rs = np.random.RandomState(7)
    col = L.collection("JAJCE")
    M = C.Mats(wet=False, lit=False)
    R.base_specs(M)
    R.extra_specs(M)
    M.add("fort", "wall", "#a79d88", rough=.9, panel=(.6, .3), joint_w=.014, joint=(.35, .33, .3, 1), vary=.25, streaks=.8, blot=.5, bump=.8, rise=0)
    M.put("cliff_r", R.cliff_material("cliff_r", color="#978d76", dark="#4c463a", moss=.95, wet=.55, moss_col="#4c5c24", strata=1.0, cracks=.25))
    M.put("rock_w", R.cliff_material("rock_w", color="#6f695b", dark="#35322b", moss=.8, wet=.75, moss_col="#45571f", cracks=.3))
    M.put("terrain", R.ground_material("terrain", "#4f5f2a", "#66703a", "#3b451f", scale=.06, cls_scale=1.6))
    M.put("water", R.river_material(deep="#14332c", shallow="#285a4b", rough=.05, wave=.85, scale=1.5, foam=1, flow=(1, 0), foam_at=(0, -7, 6, 40)), cls="water")
    M.put("wtop", R.river_material("wtop", deep="#1d3a31", shallow="#3f6b58", rough=.08, wave=.7, scale=1.1, foam=.8, flow=(0, 1)), cls="static")
    M.put("fall", R.fall_material(dens=.075), cls="fall")
    M.put("fall2", R.fall_material("fall2", dens=.04, seed=13.7), cls="fall")
    M.put("fall3", R.fall_material("fall3", dens=.0, seed=29.1), cls="fall")
    B = C.Batch("jj", M, col)

    L.plane("water", (900, 400), (0, -190, 0), col=col, mat=M("water"))
    L.plane("wtop", (200, 330), (20, 164.4, LIP - .02), col=col, mat=M("wtop"))
    cliff(M, col)
    for x0, x1, y0, y1, nx, ny in ((-125, 125, 0, 330, 260, 330), (-900, 900, 322, 1500, 220, 140)):
        u = np.linspace(x0, x1, nx)
        if y0 == 0:                                   # first row follows the cliff edge
            v = np.linspace(0, 1, ny) ** 1.35
            xx, vv = np.meshgrid(u, v)
            e = yc(xx) + 1.2
            yy = e + (y1 - e) * vv
        else:
            xx, yy = np.meshgrid(u, np.linspace(y0, y1, ny))
        zz = top_z(xx, yy) - (0 if y0 == 0 else .6)
        R.grid_mesh("terrain", np.stack([xx, yy, zz], -1), M("terrain"), col)
    for a, b in ((-900, -118), (118, 900)):
        xx, vv = np.meshgrid(np.linspace(a, b, 130), np.linspace(0, 1, 110))
        yy = -260 + 590 * vv
        zz = np.where(yy < -40, 8 + .16 * np.abs(np.abs(xx) - 118), 0) + top_z(xx, np.maximum(yy, yc(np.clip(xx, -118, 118)) + 2)) * R.sstep(-90, -30, yy) - .5
        R.grid_mesh("terrain", np.stack([xx, yy, zz], -1), M("terrain"), col)
    falls(M, col, rs)

    # plunge pool boulders
    rocks = [R.rock_mesh(f"rk{i}", M, i, mat="rock_w") for i in range(6)]
    for i in range(150):
        x = rs.normal() * 17
        y = float(yc(x)) - 3.5 - abs(rs.normal()) * 5.0
        R.place(rocks[i % 6], col, (x, y, rs.uniform(-.5, .5)), rs.uniform(0, 6), rs.uniform(.4, 1.9))
    for x, y, k in ((-23, -17.5, 2.0), (-16.6, -17.2, 1.1), (-25, -12.5, 2.4), (-14.2, -20.2, .8), (-20.5, -19.2, .7), (13.5, -52, 1.5), (15.5, -49, 1.1), (3.0, -51, .8), (17.5, -55, 1.7)):
        R.place(rocks[int(abs(x)) % 6], col, (x, y, .1), x, k)

    # greenery on the cliff: bushes on ledges, trees along the rim, hanging grass
    tr = [R.broad_tree(f"t{i}", M, 40 + i, h=10, leaf=k, leaves=9000, size=.2, maxl=3) for i, k in enumerate(("leaf_green", "leaf_dark", "leaf_green", "leaf_gold"))]
    bu = [R.broad_tree(f"b{i}", M, 60 + i, h=2.6, leaf=k, leaves=3000, size=.1, maxl=2, spread=1.6, cfg=dict(ang=(40, 85))) for i, k in enumerate(("leaf_green", "leaf_dark", "leaf_willow"))]
    far = [R.broad_tree(f"f{i}", M, 80 + i, h=12, leaf=k, leaves=2600, size=.42, maxl=3) for i, k in enumerate(("leaf_green", "leaf_dark", "leaf_dark"))]
    con = [R.conifer(f"c{i}", M, i, h=17, whorls=18, twigs=8, w=.36) for i in range(2)]
    gr = [R.grass_clump(f"g{i}", M, i, n=70, h=.55, r=.45) for i in range(3)]
    for i in range(520):
        x = rs.uniform(-75, 75)
        if abs(x) < 16.5:
            continue
        t = rs.uniform(.08, .97)
        z = tz(x, float(yc(x)) + 1.2) * t
        y = float(yc(x)) - 2.2 * (1 - t) - 9 * max(0, 1 - t * 2.2) ** 2 * .9 - rs.uniform(.2, 1.4)
        R.place(bu[i % 3], col, (x, y, z), rs.uniform(0, 6), rs.uniform(.5, 1.5), (rs.uniform(.15, .7), rs.normal() * .2))
    for i in range(800):
        x = rs.uniform(-70, 70)
        if abs(x) < 15.5:
            continue
        t = rs.uniform(.05, 1.0)
        z = tz(x, float(yc(x)) + 1.2) * t
        y = float(yc(x)) - 2.4 * (1 - t) - 9 * max(0, 1 - t * 2.2) ** 2 * .9 - rs.uniform(-.2, .8)
        R.place(gr[i % 3], col, (x, y, z), rs.uniform(0, 6), rs.uniform(.7, 1.7), (rs.uniform(.3, 1.1), 0))
    for i in range(130):
        x = rs.uniform(-85, 85)
        if abs(x) < 17:
            continue
        y = float(yc(x)) + rs.uniform(1.5, 10)
        R.place(tr[rs.randint(4)], col, (x, y, tz(x, y) - .2), rs.uniform(0, 6), rs.uniform(.5, 1.05))

    # old town climbing the hill
    placed = []

    def free(x, y, r):
        return all((x - a) ** 2 + (y - b) ** 2 > (r + c) ** 2 for a, b, c in placed)
    placed.append((-34, 215, 34))
    mx, my = 33.0, 44.0                              # mosque
    placed.append((mx, my, 13))
    tx, ty = -36.0, 60.0                             # bell tower
    placed.append((tx, ty, 6))
    placed.append((-62.0, 40.0, 9))
    n = 0
    for _ in range(2600):
        x, y = rs.uniform(-112, 108), rs.uniform(6, 190)
        if abs(x - bed_x(np.array(max(0, y - float(yc(x)))))) < 24 and y < 260:
            continue
        b = y - float(yc(x))
        w, d = rs.uniform(8, 12.5), rs.uniform(7, 10)
        r = max(w, d) * .56
        if b < 9 or not free(x, y, r) or n > 125:
            continue
        placed.append((x, y, r))
        n += 1
        fl = rng.choice((2, 2, 3))
        R.rhouse(B, rng, x, y, min(tz(x, y - d / 2), tz(x, y)) - .3, w, d, floors=fl, yaw=rs.uniform(-28, 28), wallk=rng.choice(("plaster_white", "plaster_white", "plaster_ochre", "plaster_rose", "plaster_grey")),
                 roof=rng.choice(("tile_red", "tile_red", "tile_old")), roof_h=min(w, d) * rs.uniform(.38, .6), sides="frl" if y < 90 else "f", base="stone_rough", base_h=.9, timber=rng.random() < .15, shutters=rng.choice((None, None, "wood_dark")))
    fortress(B, rng, -34, 215)
    # bell tower of St Luke: square shaft, twin windows, flat top
    z0 = tz(tx, ty) - .5
    lv = 0
    for i, (h, ops) in enumerate(((7.0, [(1.7, 1.2, .8, 1.6, .4)]), (4.6, [(.95, 1.3, .9, 2.2, .45), (2.35, 1.3, .9, 2.2, .45)]), (4.6, [(.65, 1.2, .8, 2.4, .4), (1.7, 1.2, .8, 2.4, .4), (2.75, 1.2, .8, 2.4, .4)]), (4.8, [(.65, 1.2, .8, 2.6, .4), (1.7, 1.2, .8, 2.6, .4), (2.75, 1.2, .8, 2.6, .4)]))):
        for F, span in R.faces_of(tx, ty, z0 + lv, 4.2, 4.2, 8).values():
            R.wall(B, F, "fort", 4.2, h, ops, reveal=.5)
            F.box(B, "limestone_dark", -.18, h - .3, 4.56, .3, -.1, .18)
        lv += h
    B.box("fort", (4.4, 4.4, .4), (tx, ty, z0 + lv + .2), (0, 0, 8))
    # Esma Sultana mosque: cube, drum, dome, minaret
    z0 = tz(mx, my) - .6
    for s, (F, span) in R.faces_of(mx, my, z0, 13, 13, -10).items():
        ops = [(x, z, 1.1, 2.0 if z < 5 else 1.5, .5) for x in (2.2, 5.95, 9.7) for z in (1.4, 5.6)]
        R.wall(B, F, "limestone", 13, 9.2, ops)
        for o in ops:
            R.window_fill(B, rng, F, *o[:4], arch=.5, frame="iron", muntins=(1, 2))
        F.box(B, "limestone_dark", -.2, 8.9, 13.4, .35, -.1, .25)
    C.dome(B, "lead", mx, my, z0 + 9.2, 6.1, drum="limestone", drum_h=1.8, sub=4)
    C.minaret(B, mx + 8.4, my - 4, z0, h=33, r=1.0, seg=20, lit=False)
    C.minaret(B, -82, 96, tz(-82, 96) - .5, h=25, r=.85, seg=16, lit=False)
    # Bear tower
    bz = tz(-62, 40)
    B.cyl("fort", 6.2, 20, (-62, 40, bz + 4), seg=26, r2=5.9)
    for i in range(16):
        a = i * math.pi / 8
        B.box("fort", (1.2, .7, 1.1), (-62 + math.cos(a) * 5.6, 40 + math.sin(a) * 5.6, bz + 14.5), (0, 0, math.degrees(a) + 90))
    # town trees and forest
    pts = R.scatter_xy(rs, -118, 118, 4, 270, 3200, 3.6)
    for x, y in pts:
        if not free(x, y, 1.8) or (abs(x - bed_x(np.array(max(0, y - float(yc(x)))))) < 17.5 and y < 300):
            continue
        R.place((far if y > 45 else tr)[rs.randint(3)], col, (x, y, tz(x, y) - .2), rs.uniform(0, 6), rs.uniform(.45, .95))
    pts = R.scatter_xy(rs, -620, 620, 200, 1150, 6500, 8.5, density=lambda x, y: np.clip(.9 + 1.2 * R.nfbm(x, y, .008, 3, 50), 0, 1) * (np.hypot(x + 34, y - 215) > 55))
    z = top_z(pts[:, 0], pts[:, 1])
    m = R.nfbm(pts[:, 0], pts[:, 1], .01, 3, 51) + rs.normal(size=len(pts)) * .2 > .08
    P = np.column_stack([pts, z - .4])
    R.forest(con, col, rs, P[m], s=(1.0, 1.5))
    R.forest(far, col, rs, P[~m], s=(1.0, 1.5))
    for a in (-1, 1):
        pts = R.scatter_xy(rs, 121, 420, -40, 330, 900, 7.5)
        for x, y in pts:
            R.place((con + far)[rs.randint(5)], col, (a * x, y, tz(a * x, y) - .8), rs.uniform(0, 6), rs.uniform(.8, 1.4))
    # near bank twig framing
    R.place(tr[0], col, (24.0, -47.0, -1.0), 2.0, 1.0)
    B.flush()

    sun = R.phys_sky(elev=34, rot=236, strength=.12, aerosol=1.6,
                     clouds=dict(cover=.52, lit="#f4f1ea", near="#ffffff", dark="#9aa3b2", scale=1.1, seed=7.7, f=.55, rim=1.1, soft=.14, opacity=.97),
                     sun=(3.6, "#fff0d8", .8), light=1.2)
    cam = L.add_camera(SHOTS["wide"]["loc"], look_at=SHOTS["wide"]["look"], lens=25)
    cam.data.clip_end = 6000
    return dict(camera=cam, M=M, exposure=0.45, look="base", sun=sun, water_z=0.0, stats=X.scene_stats())
