"""
Travnik · the fortress above the old town, a storm breaking up, wind and low sun.
Town and fortress around the origin (camera looks north, +Y); the Plava voda stream is a
second set at x = 700.
"""
import math
import random

import numpy as np

import citylib as C
import pro_real_ext as X
import pro_real_lib as L
import real as R

SX = 4000.0
FC = (6.0, 62.0)
CZ = 51.0
SHOTS = {
    "wide": dict(loc=(-46.0, -158.0, 34.0), look=(2.0, 40.0, 42.0), lens=36, b=(4.0, 1.5, 12.0)),
    "stream": dict(loc=(SX - 0.6, -15.0, 2.0), look=(SX + 0.5, 0.0, 3.5), lens=23, b=(0.35, 0.3, 2.6)),
    "castle": dict(loc=(-60.0, -44.0, 77.0), look=(9.0, 44.0, 60.5), lens=31, b=(3.0, -1.0, 9.0)),

}


def gz(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = R.nfbm(x, y, .02, 5, 2)
    base = 10 * R.sstep(-90, 0, y) + 9 * R.sstep(-70, -150, y) + .1 * np.maximum(np.abs(x) - 60, 0)
    # the spur: elongated rocky hill
    ex, ey = (x - FC[0]) / 62.0, (y - FC[1]) / 50.0
    r = np.sqrt(ex * ex + ey * ey)
    spur = 47.0 * R.sstep(1.22, .68, r + .10 * n)
    crag = 8.5 * R.nfbm(x, y, .06, 5, 11, ridged=True) * R.sstep(.55, .75, r) * R.sstep(1.25, 1.0, r)
    mtn = 420 * R.sstep(110, 1200, y) * (.6 + .75 * R.nfbm(x, y, .0022, 6, 21, ridged=True)) + 130 * R.sstep(100, 520, np.abs(x)) * (.7 + .6 * R.nfbm(x, y, .004, 5, 22))
    return base + spur + crag + mtn + n * 1.6


def g1(x, y):
    return float(gz(np.array([x]), np.array([y]))[0])


def fortress(B, rng):
    cx, cy = FC
    pts = [(-37, -8), (-22, -25), (2, -30), (26, -22), (38, -2), (30, 20), (2, 28), (-28, 20)]
    P = [(cx + a, cy + b) for a, b in pts]
    top = 66.0
    tops = [63.0, 64.5, 66, 65, 63.5, 65, 66, 65]
    for i, ((ax, ay), (bx, by)) in enumerate(zip(P, P[1:] + P[:1])):
        ln = math.hypot(bx - ax, by - ay)
        yaw = math.degrees(math.atan2(by - ay, bx - ax))
        zt = tops[i]
        zb = 34.0
        F = R.faces_of((ax + bx) / 2, (ay + by) / 2, zb, ln + 1.2, 2.6, yaw)
        H = zt - zb
        ops = [(x, H - 4.4, .3, 1.3, 0) for x in np.arange(3, ln - 2, 4.6)]
        R.wall(B, F["f"][0], "fort", ln + 1.2, H, ops, reveal=.9)
        for k in "rbl":
            G, sp = F[k]
            B.quad("fort", [G.p(0, 0), G.p(sp, 0), G.p(sp, H), G.p(0, H)])
        B.quad("fort_trim", [F["f"][0].p(0, H), F["f"][0].p(ln + 1.2, H), F["b"][0].p(0, H), F["b"][0].p(ln + 1.2, H)])
        n = int(ln / 2.3)
        for k in range(n):
            if rng.random() < .12:
                continue
            t = (k + .5) / n
            hh = rng.uniform(1.15, 1.45)
            F["f"][0].box(B, "fort", t * ln - .1, H, 1.35, hh, -.95, 0)
            F["f"][0].box(B, "fort_trim", t * ln - .16, H + hh, 1.47, .16, -1.0, .06)
    # the big polygonal tower on the south corner, a round one east, a square one north
    x, y = P[2]
    B.cyl("fort", 9.4, 42, (x + 2, y + 3, 50.5), seg=9, r2=8.6, rot=(0, 0, 12))
    B.cyl("fort_trim", 8.95, .5, (x + 2, y + 3, 68.5), seg=9, rot=(0, 0, 12))
    for i in range(18):
        a = 2 * math.pi * i / 18
        if rng.random() > .1:
            B.box("fort", (1.6, .8, 1.4), (x + 2 + math.cos(a) * 8.0, y + 3 + math.sin(a) * 8.0, 72.1), (0, 0, math.degrees(a) + 90))
    for k in range(7):
        a = math.radians(192 + k * 26)
        for zz in (56.0, 64.0):
            B.box("black", (.35, .4, 1.4), (x + 2 + math.cos(a) * 8.75, y + 3 + math.sin(a) * 8.75, zz), (0, 0, math.degrees(a) + 90))
    B.cyl("fort", 5.0, 38, (P[4][0], P[4][1], 49), seg=22, r2=4.7)
    # small mosque inside: minaret above the walls
    C.minaret(B, cx - 9, cy + 4, 58, h=24, r=.95, seg=18, wall="ashlar", lit=False)
    B.box("ashlar", (9, 9, 9), (cx - 2, cy + 6, 61))
    R.hip_roof(B, "shingle", cx - 2, cy + 6, 65.5, 9, 9, 4.2)
    B.box("fort", (7, 9, 13), (cx + 17, cy + 5, 62))
    R.hip_roof(B, "shingle", cx + 17, cy + 5, 68.5, 7, 9, 4.0)
    # stone bridge to the gate on the east side
    for k in range(10):
        x0 = P[4][0] + 3 + k * 3.0
        a = abs(k - 4.5) / 4.5
        zt = 57 - .1 * k
        zb = zt - 1.6 - 9 * a ** 2.2
        B.box("fort", (3.05, 3.6, zt - zb), (x0 + 1.5, P[4][1], (zt + zb) / 2))


def sarena(B, rng, x, y, yaw=8):
    z0 = g1(x, y - 6) - .3
    W, D = 19.0, 14.0
    for s, (F, span) in R.faces_of(x, y, z0, W, D, yaw).items():
        n = int(span / 3.4)
        ops = [((i + .5) * span / n - 1.15, .1, 2.3, 3.2, 1.15) for i in range(n)]
        up = [((i + .5) * span / n - .55, 5.4, 1.1, 2.2, .55) for i in range(n)]
        up2 = [((i + .5) * span / n - .4, 8.6, .8, 1.1, .4) for i in range(n)]
        R.wall(B, F, "plaster_white", span, 10.6, ops + up + up2, reveal=.35, rkey="limestone")
        for o in ops:
            R.window_fill(B, rng, F, *o[:4], reveal=.35, lit=.3, frame="wood_dark", arch=o[4], muntins=(1, 2), sill=None)
        for o in up + up2:
            R.window_fill(B, rng, F, *o[:4], reveal=.35, frame="wood_dark", arch=o[4], muntins=(1, 2))
        # painted bands and flowers
        for z, k in ((4.3, "paint_red"), (4.7, "paint_green"), (10.0, "paint_red")):
            F.box(B, k, 0, z, span, .16, 0, .02)
        for i in range(n + 1):
            xx = max(.35, min(span - .35, i * span / n))
            F.box(B, "paint_green", xx - .1, 5.2, .2, 4.4, 0, .02)
            for zz in (5.8, 7.0, 8.2):
                F.box(B, "paint_red", xx - .22, zz, .44, .44, .01, .035)
    R.hip_roof(B, "shingle", x, y, z0 + 10.6, W, D, 5.6, yaw, over=1.1)
    C.minaret(B, x + 11.2, y - 3.5, z0, h=31, r=1.0, seg=20, wall="ashlar", lit=False)


def stream(B, M, col, rng, rs):
    """Plava voda: clear water stepping down between cafe terraces."""
    def hz(y):
        return 1.0 + .19 * np.maximum(np.asarray(y, float) + 12, -6)
    # stepped bed: pools + weirs
    ys = np.linspace(-20, 46, 520)
    xs = np.linspace(-3.4, 3.4, 90)
    xx, yy = np.meshgrid(xs, ys)
    st = 3.3
    q = (yy + .35 * np.sin(xx * 1.4) + .5 * R.nfbm(xx, yy * .2, .8, 3, 4)) / st
    f = q - np.floor(q)
    zz = hz(np.floor(q) * st) + (hz(st) - hz(0)) * R.sstep(.82, 1.0, f) - .5
    zz = zz + .035 * R.nfbm(xx * 1.4, yy * .9, 1.6, 4, 6) + .05 * R.sstep(.7, .98, f) * R.nfbm(xx * 3, yy, 2.2, 3, 8)
    F_ = R.sstep(.80, .9, f) + R.sstep(.3, .0, f)
    # two surfaces: clear pools and white water on the weirs
    P = np.stack([SX + xx, yy, zz], -1)
    R.grid_mesh("water2", P, M("water2"), col)
    foam = P.copy()
    foam[..., 2] += np.where(F_ > .22, .012 + .05 * F_, -.12)
    R.grid_mesh("whitew", foam, M("whitew"), col)
    rocks = [R.rock_mesh(f"rs{i}", M, 20 + i, mat="rock_w") for i in range(6)]
    for i in range(230):
        x, y = rs.uniform(-3.3, 3.3), rs.uniform(-13.5, 40)
        if abs(x) < 1.6 and rs.uniform() < .65 or (y < -11.5 and abs(x) < 1.5):
            continue
        R.place(rocks[i % 6], col, (SX + x, y, float(hz(y)) - .62), rs.uniform(0, 6), rs.uniform(.12, .42))
    for s in (-1, 1):                                  # channel walls + terraces
        for i in range(22):
            y0 = -20 + i * 3.0
            zt = float(hz(y0)) + .75
            B.box("chan", (.55, 3.02, 3.4), (SX + s * 3.6, y0 + 1.5, zt - 1.7))
            B.box("fort_trim", (.75, 2.98, .14), (SX + s * 3.6, y0 + 1.5, zt + .06))
        for k in range(6):
            y0 = -14 + k * 9.0
            zt = float(hz(y0 + 4)) + .7
            B.box("deckw", (7.0, 8.7, .3), (SX + s * 7.3, y0 + 4.4, zt))
            B.box("chan", (7.0, 8.8, 3.0), (SX + s * 7.35, y0 + 4.4, zt - 1.7))
            for yy in np.arange(y0 + .3, y0 + 8.8, .95):       # railing
                B.box("wood_dark", (.05, .05, .95), (SX + s * 3.95, yy, zt + .6))
            for zz_ in (.35, .72, 1.08):
                B.box("wood_mid", (.05, 8.6, .07), (SX + s * 3.95, y0 + 4.4, zt + zz_))
            for (dx, dy) in ((5.3, 2.1), (7.9, 3.4), (5.5, 6.3), (8.6, 7.2)):
                C.table_set(B, rng, SX + s * dx, y0 + dy, zt + .15, yaw=rng.uniform(0, 90), chairs=4, cloth="cloth_red" if k % 2 else "cloth_cream")
            if k in (1, 2, 4):
                C.parasol(B, rng, SX + s * 7.4, y0 + 4.6, zt + .15, r=1.9, h=2.7, cloth="cloth_cream")
            for yy in np.arange(y0 + 1, y0 + 8, 2.3):
                B.box("terracotta", (.3, .8, .28), (SX + s * 4.15, yy, zt + 1.05))
    for y0 in (1.5, 19.0):                              # arched wooden foot bridges
        z = float(hz(y0)) + 1.0
        n = 14
        for i in range(n):
            t0, t1 = i / n * 2 - 1, (i + 1) / n * 2 - 1
            za, zb = z + .55 * (1 - t0 * t0), z + .55 * (1 - t1 * t1)
            for k in range(2):
                a, b = t0 * 4 + k * 8 / n / 2, t0 * 4 + (k + 1) * 8 / n / 2 - .03
                B.hexa("deckw", [(SX + a, y0 - .8, za - .06), (SX + b, y0 - .8, za - .06), (SX + b, y0 + .8, za - .06), (SX + a, y0 + .8, za - .06)],
                       [(SX + a, y0 - .8, za), (SX + b, y0 - .8, za), (SX + b, y0 + .8, za), (SX + a, y0 + .8, za)])
            for s in (-1, 1):
                B.tube("wood_dark", (SX + t0 * 4, y0 + s * .8, za + .95), (SX + t1 * 4, y0 + s * .8, zb + .95), .045)
                B.tube("wood_dark", (SX + t0 * 4, y0 + s * .8, za - .12), (SX + t1 * 4, y0 + s * .8, zb - .12), .08)
                B.box("wood_dark", (.05, .05, .95), (SX + t0 * 4 + .1, y0 + s * .8, za + .47))
    for i, (x, y, w, d, yaw) in enumerate(((-15.5, 2, 9, 11, 90), (15.5, -3, 9, 12, -90), (-15.0, 16, 9, 10, 90), (15.5, 13, 9, 11, -90), (-16, 31, 9, 11, 90), (16, 28, 9, 11, -90), (0, 56, 14, 9, 0))):
        R.rhouse(B, rng, SX + x, y, float(hz(y)) + .3, d if yaw else w, w if yaw else d, floors=2 if i < 6 else 3, yaw=yaw, wallk=rng.choice(("plaster_white", "plaster_white", "plaster_ochre")), roof="tile_old", roof_h=4.6, sides="frl",
                 jetty=.5, timber=True, lit=.25, over=.9, base="stone_rough")
    # ground + big trees
    xx, yy = np.meshgrid(np.linspace(-90, 90, 120), np.linspace(-30, 200, 150))
    zz = hz(yy) - 1.6 + .5 * np.maximum(np.abs(xx) - 22, 0) + .55 * np.maximum(yy - 62, 0)
    R.grid_mesh("terrain", np.stack([SX + xx, yy, np.where(np.abs(xx) < 5, zz - 3, zz)], -1), M("terrain"), col)
    big = [R.broad_tree(f"pl{i}", M, 60 + i, h=15, leaf=k, leaves=26000, size=.15, maxl=4) for i, k in enumerate(("leaf_gold", "leaf_autumn", "leaf_green"))]
    for i, (x, y, k) in enumerate(((-11.6, -6.5, .95), (11.4, 5.0, 1.05), (-11.2, 10.5, 1.1), (11.3, 20.5, 1.1), (-11.0, 25, 1.1), (4.5, 48, 1.2), (-20, 45, 1.2), (20, 40, 1.2))):
        R.place(big[i % 3], col, (SX + x, y, float(hz(y)) - .2), i * 1.7, k)
    bk = R.scatter_xy(rs, -80, 80, 62, 190, 420, 5.0)
    for x, y in bk:
        z = float(hz(y)) - 1.6 + .5 * max(abs(x) - 22, 0) + .55 * max(y - 62, 0)
        R.place(big[rs.randint(3)], col, (SX + x, y, z - .3), rs.uniform(0, 6), rs.uniform(.6, .95))
    lv = np.column_stack([rs.uniform(-10.5, 10.5, 1500), rs.uniform(-14, 30, 1500)])   # fallen leaves
    me = [R.broad_tree("dummy", M, 1, h=1, leaves=1, maxl=1)] and None
    buf = R._Buf()
    lv = lv[np.abs(lv[:, 0]) > 4.0]
    zl = np.array([float(hz(-14 + math.floor((y + 14) / 9.0) * 9.0 + 4)) + .87 for y in lv[:, 1]])
    R._leaves(buf, np.column_stack([SX + lv[:, 0], lv[:, 1], zl]), .075, rs, 0, up=4.0)
    ob = L.bpy.data.objects.new("fallen", buf.mesh("fallen", [M("leaf_autumn")])) if hasattr(L, "bpy") else None
    if ob:
        col.objects.link(ob)
        ob["aux_cls"] = 1


def build(cfg=None):
    rng = random.Random(3)
    rs = np.random.RandomState(3)
    col = L.collection("TRAVNIK")
    M = C.Mats(wet=False, lit=True)
    R.base_specs(M)
    R.extra_specs(M)
    a = M.add
    a("fort", "wall", "#a3967c", rough=.9, panel=(.52, .28), joint_w=.015, joint=(.36, .34, .31, 1), vary=.28, streaks=.85, blot=.55, bump=.9, rise=0)
    a("fort_trim", "wall", "#ada188", rough=.88, streaks=.3, blot=.5, bump=.6, grain=14, rise=0)
    a("ashlar", "wall", "#c9bfa8", rough=.85, panel=(.7, .34), joint_w=.008, vary=.12, streaks=.6, bump=.5, rise=0)
    a("chan", "wall", "#7f786a", rough=.85, panel=(.45, .24), joint_w=.02, joint=(.3, .29, .26, 1), vary=.35, streaks=.9, blot=.6, bump=1.0, rise=0)
    a("deckw", "wall", "#8a6b4a", rough=.75, panel=(.16, 4.0), joint_w=.01, joint=(.2, .18, .15, 1), vary=.25, streaks=.2, bump=.6, rise=0)
    a("paint_red", "paint", "#8e3b2c", rough=.7)
    a("paint_green", "paint", "#3f6250", rough=.7)
    M.S["glass_warm"]["emission"] = (M.S["glass_warm"]["emission"][0], 1.6)
    M.S["glass_warm2"]["emission"] = (M.S["glass_warm2"]["emission"][0], 1.2)
    M.put("rock_w", R.cliff_material("rock_w", color="#777263", dark="#38352d", moss=.9, wet=.75, moss_col="#4a5f22", cracks=.3))
    M.put("terrain", R.slope_material("terrain", "#3e4a22", "#565a30", "#2f391a", lo=.35, hi=.6, scale=.02))
    M.put("crag", R.slope_material("crag", "#46532a", "#636437", "#343f1e", lo=.22, hi=.5, rock="#8a8576", rock_dark="#4a463c"))
    M.put("water2", R.river_material("water2", deep="#1d3b36", shallow="#4a7a6c", rough=.04, wave=.5, scale=2.6, flow=(.02, -1), foam=.35), cls="water")
    mat, nb = L.new_material("whitew__city")
    P = nb.position()
    S = X.sep_xyz(nb, P)
    n = nb.noise(X.comb_xyz(nb, nb.math("MULTIPLY", S["X"], 3.2), nb.math("MULTIPLY", S["Y"], 1.1), S["Z"]), scale=2.4, detail=9, roughness=.74, distortion=.8).outputs["Fac"]
    al = nb.map_range(n, .44, .6, 0, .95, "SMOOTHSTEP")
    tr = nb.new("ShaderNodeBsdfTransparent")
    nb.output(surface=nb.mix_shader(al, tr.outputs[0], nb.principled((.86, .9, .9, 1), rough=.5, normal=nb.bump(n, .8, .06))))
    M.put("whitew", mat, cls="water")
    B = C.Batch("tr", M, col)

    # ground: fine patch around the spur, coarse mountains
    for x0, x1, y0, y1, nx, ny, k, dz in ((-150, 160, -200, 140, 420, 460, "crag", 0), (-1300, 1300, 132, 2100, 330, 260, "terrain", .8)):
        xx, yy = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
        R.grid_mesh(k, np.stack([xx, yy, gz(xx, yy) - dz], -1), M(k), col)
    for x0, x1 in ((-1000, -146), (156, 660)):
        xx, yy = np.meshgrid(np.linspace(x0, x1, 130), np.linspace(-200, 142, 80))
        R.grid_mesh("terrain", np.stack([xx, yy, gz(xx, yy) - .6], -1), M("terrain"), col)
    fortress(B, rng)
    sarena(B, rng, -17.0, -62.0)
    C.minaret(B, 58, -34, g1(58, -34), h=27, r=.9, seg=18, wall="ashlar", lit=False)
    C.minaret(B, -92, 6, g1(-92, 6), h=26, r=.9, seg=18, wall="ashlar", lit=False)
    # clock tower
    x, y = 36.0, -70.0
    z = g1(x, y) - .4
    B.box("fort", (4.6, 4.6, 17), (x, y, z + 8.5))
    B.box("fort_trim", (5.0, 5.0, .3), (x, y, z + 17))
    B.box("wood_dark", (3.8, 3.8, 2.6), (x, y, z + 18.4))
    R.hip_roof(B, "shingle", x, y, z + 19.7, 4.2, 4.2, 3.2, over=.6)
    B.cyl("white_paint", .95, .08, (x, y - 2.33, z + 14.2), rot=(90, 0, 0), seg=28)
    B.box("black", (.07, .05, .7), (x, y - 2.4, z + 14.5))
    B.box("black", (.5, .05, .07), (x + .22, y - 2.4, z + 14.2))
    # town: steep hipped roofs climbing the slope
    placed = [(-17, -62, 13), (36, -70, 5), (58, -34, 4), (-92, 6, 4)]
    n = 0
    for _ in range(5000):
        x, y = rs.uniform(-145, 150), rs.uniform(-118, 60)
        r2 = math.hypot((x - FC[0]) / 62, (y - FC[1]) / 50)
        w, d = rs.uniform(8, 11.5), rs.uniform(7.5, 9.5)
        r = max(w, d) * .55
        if r2 < 1.22 or n > 175 or any((x - q) ** 2 + (y - b) ** 2 < (r + c) ** 2 for q, b, c in placed):
            continue
        placed.append((x, y, r))
        n += 1
        R.rhouse(B, rng, x, y, min(g1(x, y - d / 2), g1(x, y)) - .4, w, d, floors=rng.choice((2, 2, 3)), yaw=rs.uniform(-30, 30), wallk=rng.choice(("plaster_white", "plaster_white", "plaster_white", "plaster_ochre", "plaster_rose")),
                 roof=rng.choice(("tile_red", "tile_old", "tile_old", "shingle")), roof_h=min(w, d) * rs.uniform(.55, .78), sides="frl" if y < -30 else "fl", base="stone_rough", timber=rng.random() < .3, over=.7, lit=.0,
                 jetty=.45 if rng.random() < .3 else 0)
    # vegetation
    near = [R.broad_tree(f"n{i}", M, 40 + i, h=11, leaf=k, leaves=9000, size=.2, maxl=3) for i, k in enumerate(("leaf_green", "leaf_gold", "leaf_autumn", "leaf_dark"))]
    far = [R.broad_tree(f"f{i}", M, 80 + i, h=12, leaf=k, leaves=2600, size=.42, maxl=3) for i, k in enumerate(("leaf_gold", "leaf_rust", "leaf_green", "leaf_dark"))]
    con = [R.conifer(f"c{i}", M, i, h=18, whorls=18, twigs=8, w=.36) for i in range(3)]
    pts = R.scatter_xy(rs, -148, 155, -122, 135, 4200, 3.2)
    for x, y in pts:
        r2 = math.hypot((x - FC[0]) / 62, (y - FC[1]) / 50)
        if r2 < .8 or (r2 < 1.2 and rs.uniform() < .25) or any((x - q) ** 2 + (y - b) ** 2 < (c + 1.0) ** 2 for q, b, c in placed):
            continue
        R.place(near[rs.randint(4)], col, (x, y, g1(x, y) - .2), rs.uniform(0, 6), rs.uniform(.35, .9) * (.6 if r2 < 1.2 else 1))
    for box, cnt, md in (((-330, 420, 138, 620), 12500, 4.6), ((-560, 760, 620, 1500), 12000, 8.5), ((-620, -150, -190, 138), 1500, 8.0), ((160, 560, -190, 138), 1300, 8.0)):
        pts = R.scatter_xy(rs, *box, cnt, md, density=lambda x, y: np.clip(.85 + 2.3 * R.nfbm(x, y, .006, 4, 90), 0, 1))
        z = gz(pts[:, 0], pts[:, 1])
        m = z + 90 * R.nfbm(pts[:, 0], pts[:, 1], .008, 3, 91) + rs.normal(size=len(pts)) * 20 > 135
        P_ = np.column_stack([pts, z - .7])
        k = (.9, 1.4) if md > 8.2 else (.7, 1.15)
        R.forest(con, col, rs, P_[m], s=k)
        R.forest(far, col, rs, P_[~m], s=k)
    bush = [R.broad_tree(f"bs{i}", M, 160 + i, h=4.2, leaf=k, leaves=3200, size=.15, maxl=2, spread=1.5, cfg=dict(ang=(40, 80), start=(.1, .15))) for i, k in enumerate(("leaf_green", "leaf_dark", "leaf_gold", "leaf_green", "leaf_dark"))]
    pts = R.scatter_xy(rs, -75, 90, -12, 135, 9500, 1.25, density=lambda x, y: np.clip(.55 + 3.2 * R.nfbm(x, y, .045, 4, 95), .04, 1))
    for x, y in pts:
        r2 = math.hypot((x - FC[0]) / 62, (y - FC[1]) / 50)
        if .74 < r2 < 1.35:
            R.place(bush[rs.randint(5)], col, (x, y, g1(x, y) - .25), rs.uniform(0, 6), rs.uniform(.45, 1.25))
    # grass on the spur, near the castle camera
    gr = [R.grass_clump(f"g{i}", M, i, n=80, h=.55, r=.5) for i in range(3)]
    pts = R.scatter_xy(rs, -20, 30, 34, 90, 500, 1.2)
    z = gz(pts[:, 0], pts[:, 1])
    for (x, y), zz in zip(pts, z):
        R.place(gr[rs.randint(3)], col, (x, y, zz - .03), rs.uniform(0, 6), rs.uniform(.6, 1.5))
    rk = [R.rock_mesh(f"rk{i}", M, i) for i in range(4)]
    for i in range(60):
        x, y = rs.uniform(-32, 0), rs.uniform(15, 36)
        R.place(rk[i % 4], col, (x, y, g1(x, y)), rs.uniform(0, 6), rs.uniform(.2, .9))
    stream(B, M, col, rng, rs)
    B.flush()

    sun = R.phys_sky(elev=21, rot=238, strength=.10, aerosol=1.4,
                     clouds=dict(cover=.74, lit="#8d98aa", near="#e9dcc8", dark="#333d50", scale=1.0, seed=8.4, f=.5, rim=1.1, soft=.2, persp=.2, opacity=1.0),
                     sun=(6.0, "#ffd3a0", .8), light=1.15)
    cam = L.add_camera(SHOTS["wide"]["loc"], look_at=SHOTS["wide"]["look"], lens=36)
    cam.data.clip_end = 8000
    # keep the castle camera above the grass
    return dict(camera=cam, M=M, exposure=0.3, look="base", sun=sun, water_z=None, stats=X.scene_stats())
