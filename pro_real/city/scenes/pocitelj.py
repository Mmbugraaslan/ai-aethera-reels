"""
Pocitelj · the stone town climbing the hill above the Neretva: mosque, clock tower, walls and the
Gavrankapetan tower on top. Sunset, warm light on the stone.
River along Y at x = -90, hill rises to +X, camera on the west bank looking east.
"""
import math
import random

import numpy as np

import citylib as C
import pro_real_ext as X
import pro_real_lib as L
import real as R

SHOTS = {
    "wide": dict(loc=(-124.0, -70.0, 3.6), look=(20.0, 4.0, 32.0), lens=25, b=(1.2, 0.5, 9.0)),
    "kula": dict(loc=(-62.0, -52.0, 6.5), look=(30.0, 4.0, 38.0), lens=28, b=(1.4, 0.4, 5.0)),
    "air": dict(loc=(-250.0, -190.0, 98.0), look=(28.0, 6.0, 40.0), lens=30, b=(9.0, -2.0, 13.0)),
}
MOSQUE = (4.0, 6.0)
TOWER = (26.0, -16.0)
KULA = (92.0, 8.0)


def ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    rc = -92 + 10 * np.sin(y / 90.0)
    d = np.abs(x - rc) - 34
    n = R.nfbm(x, y, .03, 5, 7)
    east = x > rc
    hill = .58 * np.maximum(x + 55, 0) + 8 * R.nfbm(x, y, .01, 3, 4) * R.sstep(-40, 20, x)
    hill = np.minimum(hill, 92 + 30 * R.sstep(140, 400, x)) + R.sstep(120, 500, x) * 120 * R.nfbm(x, y, .004, 4, 9, ridged=True)
    hill = hill - 14 * np.exp(-((y + 60) / 30.0) ** 2) * R.sstep(-40, 40, x)       # a gully south of the town
    west = R.sstep(0, 8, d) * 3.5 + R.sstep(300, 900, d) * (50 + 70 * R.nfbm(x, y, .004, 4, 12, ridged=True))
    z = np.where(d < 0, np.maximum(-3, d * .35), np.where(east, R.sstep(0, 6, d) * 3 + hill, west) + n * (.4 + 2.5 * R.sstep(10, 80, d)))
    return z


def gz(x, y):
    return float(ground(np.array([x]), np.array([y]))[0])


def stone_house(B, rng, rs, x, y, lights=None):
    w, d = rs.uniform(7, 10), rs.uniform(6, 8.5)
    z0 = min(gz(x - w / 2, y), gz(x, y)) - .6
    R.rhouse(B, rng, x, y, z0, w, d, floors=rng.choice((1, 2, 2)), fh=2.9, yaw=-90 + rs.uniform(-12, 12),
             wallk=rng.choice(("pstone", "pstone", "pstone2", "plaster_white")), roof="slab_r", roof_h=min(w, d) * rs.uniform(.34, .46), over=.45,
             sides="frl", base="stone_rough", base_h=1.2, frame="wood_dark", bay=2.0, ww=.8, wh=1.0, chim=1, shutters=rng.choice((None, "wood_dark")))
    return max(w, d) * .62


def walls(B, rng, pts, h=6.0, th=1.4):
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        ln = math.hypot(bx - ax, by - ay)
        yaw = math.degrees(math.atan2(by - ay, bx - ax))
        n = max(1, int(ln / 3.0))
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            px, py = ax + (bx - ax) * (t0 + t1) / 2, ay + (by - ay) * (t0 + t1) / 2
            z = gz(px, py)
            B.box("fort", (ln / n + .05, th, h + 4), (px, py, z + h / 2 - 2), (0, 0, yaw))
            if rng.random() > .2:
                B.box("fort", (.9, th * .7, 1.0), (px, py, z + h + .5), (0, 0, yaw))


def build(cfg=None):
    rng = random.Random(19)
    rs = np.random.RandomState(19)
    col = L.collection("POCITELJ")
    M = C.Mats(wet=False, lit=False)
    R.base_specs(M)
    R.extra_specs(M)
    M.add("pstone", "wall", "#c2b59a", rough=.9, panel=(.55, .28), joint_w=.014, joint=(.42, .39, .34, 1), vary=.3, streaks=.5, blot=.4, bump=.85, rise=0)
    M.add("pstone2", "wall", "#ad9f84", rough=.9, panel=(.45, .3), joint_w=.016, joint=(.4, .37, .33, 1), vary=.35, streaks=.6, blot=.5, bump=.9, rise=0)
    M.add("fort", "wall", "#b3a68c", rough=.9, panel=(.6, .3), joint_w=.014, joint=(.36, .34, .3, 1), vary=.25, streaks=.8, blot=.5, bump=.8, rise=0)
    M.put("terrain", R.slope_material("terrain", "#6a6a34", "#86793f", "#54552b", rock="#b5a88f", rock_dark="#62594a", lo=.66, hi=.86, scale=.05))
    M.put("water", R.river_material(deep="#0f3a36", shallow="#2b6f5f", rough=.035, wave=.35, scale=.8, flow=(0, -1)), cls="water")
    M.add("road", "plain", "#3b3a38", rough=.75, cls="ground")
    B = C.Batch("pc", M, col)
    lights = []

    L.plane("water", (300, 3000), (-92, 0, 0), col=col, mat=M("water"))
    xx, yy = np.meshgrid(np.linspace(-520, 360, 420), np.linspace(-420, 420, 340))
    R.grid_mesh("terrain", np.stack([xx, yy, ground(xx, yy)], -1), M("terrain"), col)
    for y0, y1 in ((-1800, -412), (412, 1800)):
        xx, yy = np.meshgrid(np.linspace(-1400, 1400, 200), np.linspace(y0, y1, 100))
        R.grid_mesh("terrain", np.stack([xx, yy, ground(xx, yy) - .4], -1), M("terrain"), col)
    for x0, x1 in ((-1600, -512), (352, 1600)):
        xx, yy = np.meshgrid(np.linspace(x0, x1, 150), np.linspace(-420, 420, 120))
        R.grid_mesh("terrain", np.stack([xx, yy, ground(xx, yy) - .4], -1), M("terrain"), col)
    # the road on the east bank, at the foot of the town
    ys = np.linspace(-400, 400, 160)
    for a, b in zip(ys, ys[1:]):
        xa, xb = -92 + 10 * math.sin(a / 90) + 37, -92 + 10 * math.sin(b / 90) + 37
        B.hexa("road", [(xa, a, 3.05), (xb, b, 3.05), (xb + 7, b, 3.05), (xa + 7, a, 3.05)], [(xa, a, 3.2), (xb, b, 3.2), (xb + 7, b, 3.2), (xa + 7, a, 3.2)])
        B.hexa("stone_rough", [(xa - .6, a, -1.5), (xb - .6, b, -1.5), (xb, b, -1.5), (xa, a, -1.5)], [(xa - .6, a, 3.6), (xb - .6, b, 3.6), (xb, b, 3.6), (xa, a, 3.6)])

    # fortress walls climbing the ridge, the octagonal tower on top
    walls(B, rng, [(-30, -52), (8, -48), (40, -40), (70, -22), (88, -6), (KULA[0], KULA[1]), (96, 34), (70, 52), (40, 60), (8, 58), (-28, 50)], h=6.5)
    kz = gz(*KULA) - 2
    B.cyl("fort", 6.2, 22, (KULA[0], KULA[1], kz + 11), seg=8)
    for i in range(8):
        a = (i + .5) * math.pi / 4
        B.box("fort", (2.4, 1.0, 1.2), (KULA[0] + math.cos(a) * 6.0, KULA[1] + math.sin(a) * 6.0, kz + 22.6), (0, 0, math.degrees(a) + 90))
        if i % 2:
            B.box("glass_dark", (.5, .2, 1.4), (KULA[0] + math.cos(a) * 6.05, KULA[1] + math.sin(a) * 6.05, kz + 16), (0, 0, math.degrees(a) + 90))
    B.box("fort", (14, 10, 9), (KULA[0] - 6, KULA[1] + 14, gz(KULA[0] - 6, KULA[1] + 14) + 2.5))

    # Hajji Alija mosque: cube, drum, lead dome, porch, minaret
    mx, my = MOSQUE
    z0 = gz(mx, my) - .6
    B.box("stone_rough", (16, 18, 2.5), (mx, my, z0 - .2))
    for s, (F, span) in R.faces_of(mx, my, z0 + 1, 11, 11, -90).items():
        ops = [(x, z, .9, 1.6 if z < 3 else 1.2, .45) for x in (2.0, 5.05, 8.1) for z in (1.2, 4.4)]
        R.wall(B, F, "pstone", 11, 7.6, ops)
        for o in ops:
            R.window_fill(B, rng, F, *o[:4], arch=.45, frame="iron", muntins=(1, 2))
        F.box(B, "limestone_dark", -.2, 7.3, 11.4, .3, -.1, .25)
    C.dome(B, "lead", mx, my, z0 + 8.6, 5.2, drum="pstone", drum_h=1.6, sub=4)
    B.box("pstone", (3.2, 11.6, .35), (mx - 7.2, my, z0 + 5.0))
    for yy in np.linspace(my - 5.2, my + 5.2, 4):
        B.cyl("limestone", .22, 4.0, (mx - 8.4, yy, z0 + 3.0), seg=10)
    for yy in (my - 2.6, my + 2.6):
        C.dome(B, "lead", mx - 7.2, yy, z0 + 5.2, 1.5, finial=None, sub=3)
    C.minaret(B, mx + 1.0, my - 8.2, z0, h=24, r=.85, seg=16, wall="pstone", lit=False)

    # Sahat kula
    tx, ty = TOWER
    tz0 = gz(tx, ty) - .6
    B.box("pstone2", (4.0, 4.0, 15.0), (tx, ty, tz0 + 7.5))
    B.box("limestone_dark", (4.4, 4.4, .3), (tx, ty, tz0 + 15.1))
    for F, span in R.faces_of(tx, ty, tz0 + 11.5, 4.0, 4.0, 0).values():
        F.box(B, "wood_dark", 1.3, 0, 1.4, 1.8, -.2, .02)
    R.hip_roof(B, "slab_r", tx, ty, tz0 + 15.2, 4.6, 4.6, 2.6, over=.3)

    # houses on the terraces
    placed = [(mx, my, 11), (mx - 7, my, 6), (tx, ty, 4), (KULA[0], KULA[1], 9), (KULA[0] - 6, KULA[1] + 14, 9)]
    n = 0
    for _ in range(4000):
        x = rs.uniform(-48, 86)
        y = rs.uniform(-46, 54)
        if n > 75:
            break
        if any((x - a) ** 2 + (y - b) ** 2 < (5.5 + c) ** 2 for a, b, c in placed):
            continue
        r = stone_house(B, rng, rs, x, y)
        placed.append((x, y, r))
        n += 1
    # terrace retaining walls
    for i in range(60):
        x = rs.uniform(-50, 80)
        y = rs.uniform(-50, 56)
        if any((x - a) ** 2 + (y - b) ** 2 < (c + 1) ** 2 for a, b, c in placed):
            continue
        B.box("pstone2", (1.0, rs.uniform(6, 14), 2.2), (x, y, gz(x, y) - .4), (0, 0, rs.uniform(-8, 8)))

    # vegetation: pomegranate and fig in the yards, cypress, oak scrub on the hill
    fig = [R.broad_tree(f"fig{i}", M, 40 + i, h=5, leaf=k, leaves=4500, size=.14, maxl=3, spread=1.3) for i, k in enumerate(("leaf_green", "leaf_gold", "leaf_autumn"))]
    cyp = R.conifer("cyp", M, 5, h=13, whorls=26, twigs=6, w=.11)
    scrub = [R.broad_tree(f"sc{i}", M, 60 + i, h=3.2, leaf=k, leaves=2200, size=.12, maxl=2, spread=1.5) for i, k in enumerate(("leaf_dark", "leaf_rust", "leaf_green"))]
    pop = [R.broad_tree(f"pop{i}", M, 80 + i, h=16, leaf="leaf_gold", leaves=8000, size=.18, maxl=3, spread=.6, cfg=dict(ang=(8, 22))) for i in range(2)]
    pts = R.scatter_xy(rs, -60, 120, -110, 110, 2600, 3.0)
    for x, y in pts:
        if np.hypot(x + 62, y + 52) < 14 or any((x - a) ** 2 + (y - b) ** 2 < (c + .8) ** 2 for a, b, c in placed):
            continue
        intown = -48 < x < 86 and -46 < y < 54
        r = rs.uniform()
        if intown:
            q, s = (cyp, rs.uniform(.7, 1.1)) if r < .2 else (fig[rs.randint(3)], rs.uniform(.7, 1.2))
        else:
            q, s = scrub[rs.randint(3)], rs.uniform(.8, 1.8)
        R.place(q, col, (x, y, gz(x, y) - .2), rs.uniform(0, 6), s, (.03, 0))
    pts = R.scatter_xy(rs, -500, 340, -400, 400, 9000, 5.5, density=lambda x, y: np.clip(.5 + R.nfbm(x, y, .01, 3, 33), 0, 1))
    for x, y in pts:
        if (-60 < x < 120 and -110 < y < 110) or np.hypot(x + 62, y + 52) < 14:
            continue
        rc = -92 + 10 * math.sin(y / 90.0)
        if abs(x - rc) < 37:
            continue
        near_bank = abs(x - rc) < 52 and x < rc
        q = pop[rs.randint(2)] if near_bank and rs.uniform() < .5 else scrub[rs.randint(3)]
        R.place(q, col, (x, y, gz(x, y) - .2), rs.uniform(0, 6), rs.uniform(.9, 2.0))
    pts = R.scatter_xy(rs, -1400, 1400, -1800, 1800, 7000, 14)
    pts = pts[(np.abs(pts[:, 1]) > 400) | (np.abs(pts[:, 0] + 80) > 430)]
    R.forest(scrub, col, rs, np.column_stack([pts, ground(pts[:, 0], pts[:, 1]) - .3]), s=(2.0, 3.2))
    # grass near the camera bank
    gr = [R.grass_clump(f"g{i}", M, i, n=70, h=.6, r=.45, mat="grass_blade") for i in range(3)]
    pts = R.scatter_xy(rs, -175, -128, -100, -20, 2200, .55)
    for x, y in pts:
        if abs(x - (-92 + 10 * math.sin(y / 90.0))) < 35.5:
            continue
        R.place(gr[rs.randint(3)], col, (x, y, gz(x, y)), rs.uniform(0, 6), rs.uniform(.8, 1.5))
    B.flush()

    sun = R.phys_sky(elev=8.0, rot=-70, strength=.17, aerosol=3.2,
                     clouds=dict(cover=.36, lit="#f3c79a", near="#ffcf8a", dark="#8a7d8f", scale=1.0, seed=8.1, f=.55, rim=1.6, soft=.2, opacity=.95),
                     sun=(4.8, "#ffa35c", 1.2), light=1.2)
    cam = L.add_camera(SHOTS["wide"]["loc"], look_at=SHOTS["wide"]["look"], lens=25)
    cam.data.clip_end = 6000
    return dict(camera=cam, M=M, exposure=0.7, look="base", sun=sun, water_z=0.0, stats=X.scene_stats())
