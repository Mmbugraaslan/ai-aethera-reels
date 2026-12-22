"""
Neum · the only stretch of Bosnian coast. Bura: a cold, clear, hard wind off the land, whitecaps, spray on the rocks.
Shore along X near y = 0, land rises to +Y, sea to -Y, camera on a rocky point at the west end of the bay.
"""
import math
import random

import numpy as np

import citylib as C
import pro_real_ext as X
import pro_real_lib as L
import real as R

SHOTS = {
    "wide": dict(loc=(-88.0, -112.0, 4.4), look=(40.0, 50.0, 26.0), lens=24, b=(1.4, 0.5, 9.0)),
    "town": dict(loc=(-72.0, -60.0, 2.4), look=(40.0, 40.0, 20.0), lens=40, b=(1.0, 0.3, 6.0)),
    "air": dict(loc=(-210.0, -250.0, 105.0), look=(30.0, 50.0, 18.0), lens=29, b=(10.0, -2.0, 14.0)),
}


def sh(x):
    """shoreline: a bay with a rocky point on the west"""
    x = np.asarray(x, float)
    return 10 * np.sin(x / 70.0) - 60 * np.exp(-((x + 100) / 28.0) ** 2) + 3 * R.nfbm(x, x * 0, .08, 3, 2)


def ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = y - sh(x)
    n = R.nfbm(x, y, .03, 5, 7)
    terr = .62 * np.maximum(d, 0) + 7 * np.sin(np.maximum(d, 0) / 9.0) * .25
    ridge = R.sstep(160, 360, d) * (60 + 80 * R.nfbm(x, y, .004, 4, 9, ridged=True))
    point = 9 * np.exp(-((x + 100) / 22.0) ** 2 - ((y + 40) / 22.0) ** 2)
    z = np.where(d < 0, np.maximum(-6, d * .5) + point, np.minimum(terr, 150) + ridge + point + n * (.6 + 3 * R.sstep(0, 60, d)))
    return z


def gz(x, y):
    return float(ground(np.array([x]), np.array([y]))[0])


def build(cfg=None):
    rng = random.Random(17)
    rs = np.random.RandomState(17)
    col = L.collection("NEUM")
    M = C.Mats(wet=False, lit=False)
    R.base_specs(M)
    R.extra_specs(M)
    M.put("terrain", R.slope_material("terrain", "#5b6130", "#717339", "#474d26", rock="#b2aa98", rock_dark="#5f584c", lo=.62, hi=.86, scale=.05))
    M.put("rock_w", R.cliff_material("rock_w", color="#b9b2a2", dark="#5a5548", moss=.1, wet=.55, cracks=.55))
    M.put("water", R.river_material(deep="#082a47", shallow="#14607a", rough=.1, wave=1.5, scale=.22, foam=.5, flow=(-.3, -1)), cls="water")
    M.add("prom", "pavers", "#bdb6a6", rough=.7, tile=(.5, .5), cls="ground")
    B = C.Batch("nm", M, col)

    L.plane("water", (5000, 5000), (0, -2400, 0), col=col, mat=M("water"))
    xx, yy = np.meshgrid(np.linspace(-420, 420, 420), np.linspace(-120, 520, 330))
    yy = np.maximum(yy, sh(xx) - 25)
    R.grid_mesh("terrain", np.stack([xx, yy, ground(xx, yy)], -1), M("terrain"), col)
    for a in (-1, 1):
        xx, yy = np.meshgrid(np.linspace(410, 2400, 160), np.linspace(-80, 1400, 160))
        yy = np.maximum(yy, sh(a * xx) - 25)
        R.grid_mesh("terrain", np.stack([a * xx, yy, ground(a * xx, yy) + 30 * R.sstep(500, 1600, xx)], -1), M("terrain"), col)
    xx, yy = np.meshgrid(np.linspace(-420, 420, 160), np.linspace(510, 1800, 140))
    R.grid_mesh("terrain", np.stack([xx, yy, ground(xx, yy) + 60 * R.sstep(500, 1500, yy)], -1), M("terrain"), col)
    # Klek peninsula across the bay (behind the air shot)
    xx, yy = np.meshgrid(np.linspace(-2400, 1200, 200), np.linspace(-1300, -800, 60))
    kz = 70 * np.exp(-((yy + 1050) / 140.0) ** 2) * (1 + .4 * R.nfbm(xx, yy, .004, 4, 3)) - 8
    R.grid_mesh("terrain", np.stack([xx, yy, kz], -1), M("terrain"), col)

    # rocks along the whole shore, a heap on the point
    rocks = [R.rock_mesh(f"rk{i}", M, i, mat="rock_w") for i in range(6)]
    for i in range(520):
        x = rs.uniform(-260, 260)
        y = float(sh(x)) + rs.uniform(-6, 3)
        if -10 < x < 150 and rs.uniform() < .6:
            continue
        R.place(rocks[i % 6], col, (x, y, gz(x, y) - rs.uniform(.2, 1.0)), rs.uniform(0, 6), rs.uniform(.5, 2.4))
    for i in range(140):
        x, y = -100 + rs.normal() * 16, -40 + rs.normal() * 14
        if np.hypot(x + 108, y + 74) < 7:
            continue
        R.place(rocks[i % 6], col, (x, y, gz(x, y) - .4), rs.uniform(0, 6), rs.uniform(.8, 3.2))

    # promenade and beach wall in front of the town
    xs = np.linspace(-10, 175, 120)
    for a, b in zip(xs, xs[1:]):
        ya, yb = float(sh(a)), float(sh(b))
        B.hexa("prom", [(a, ya - 1, 1.0), (b, yb - 1, 1.0), (b, yb + 7, 1.0), (a, ya + 7, 1.0)], [(a, ya - 1, 1.25), (b, yb - 1, 1.25), (b, yb + 7, 1.25), (a, ya + 7, 1.25)])
        B.hexa("stone_rough", [(a, ya - 1.6, -2.5), (b, yb - 1.6, -2.5), (b, yb - .9, -2.5), (a, ya - .9, -2.5)], [(a, ya - 1.6, 1.3), (b, yb - 1.6, 1.3), (b, yb - .9, 1.3), (a, ya - .9, 1.3)])
    for x in np.arange(-4, 175, 14.0):
        C.lamp_post(B, float(x), float(sh(x)) - .2, 1.25, h=4.0)
    # small piers with moored boats
    for px in (40.0, 118.0):
        py = float(sh(px))
        B.box("concrete", (3.0, 26, 1.0), (px, py - 13, .6))
        for k, (dx, dy) in enumerate(((3.6, -8), (-3.6, -14), (3.6, -20))):
            bx, by = px + dx, py + dy
            hull = "white_paint" if k % 2 == 0 else "plaster_blue"
            B.box(hull, (2.0, 6.0, .9), (bx, by, .25))
            B.box("wood_mid", (1.7, 5.4, .08), (bx, by, .72))
            B.box("white_paint", (1.4, 1.8, .8), (bx, by + .8, 1.1))

    # the town: terraced houses and a few hotel blocks
    placed = []
    n = 0
    for _ in range(6000):
        x = rs.uniform(-60, 260)
        d = rs.uniform(12, 210) ** 1.0
        y = float(sh(x)) + d
        if n > 260:
            break
        w, dd = rs.uniform(9, 13), rs.uniform(8, 11)
        r = max(w, dd) * .6
        if any((x - a) ** 2 + (y - b) ** 2 < (r + c) ** 2 for a, b, c in placed):
            continue
        placed.append((x, y, r))
        n += 1
        z0 = min(gz(x, y), gz(x, y - dd / 2)) - .5
        if rs.uniform() < .07 and d < 120:
            h = rs.uniform(14, 22)
            C.skyline_block(B, rng, x, y, z0, rs.uniform(26, 38), 12, h, wall=rng.choice(("plaster_white", "plaster_ochre", "concrete")), lit=0.0, cell=(3.2, 3.0))
            for k in range(int(h / 3)):
                B.box("white_paint", (30, 1.4, .14), (x, y - 6.6, z0 + 3 * (k + 1) - .2))
            placed[-1] = (x, y, 20)
            continue
        R.rhouse(B, rng, x, y, z0, w, dd, floors=rng.choice((2, 2, 3, 3, 4)), yaw=rs.uniform(-14, 14),
                 wallk=rng.choice(("plaster_white", "plaster_white", "plaster_white", "plaster_ochre", "plaster_rose", "limestone")),
                 roof="tile_red", roof_h=min(w, dd) * rs.uniform(.25, .38), sides="frl" if d < 70 else "f", base="stone_rough", base_h=1.0,
                 frame=rng.choice(("white_paint", "wood_mid")), shutters=rng.choice((None, "wood_dark", "plaster_blue")), chim=1)
    # church tower and mosque minaret above the centre
    tx, ty = 92.0, float(sh(92)) + 70
    z = gz(tx, ty) - .4
    B.box("limestone", (4.5, 4.5, 22), (tx, ty, z + 11))
    for sx in (-1, 1):
        B.box("glass_dark", (.9, .1, 2.2), (tx + sx * .9, ty - 2.27, z + 18))
    R.hip_roof(B, "tile_red", tx, ty, z + 22, 4.6, 4.6, 4.0, over=.25)
    C.minaret(B, 150, float(sh(150)) + 58, gz(150, float(sh(150)) + 58) - .4, h=26, r=.9, seg=16, wall="plaster_white", lit=False)

    # pines, olives and cypress, wind-bent
    pine = [R.broad_tree(f"pn{i}", M, 50 + i, h=10, leaf="needle", leaves=7000, size=.22, maxl=3, spread=1.4, cfg=dict(ang=(55, 85))) for i in range(3)]
    oli = [R.broad_tree(f"ol{i}", M, 60 + i, h=5, leaf="leaf_willow", leaves=4000, size=.12, maxl=3, spread=1.3) for i in range(2)]
    cyp = R.conifer("cyp", M, 3, h=12, whorls=26, twigs=6, w=.12)
    mq = [R.broad_tree(f"mq{i}", M, 70 + i, h=2.2, leaf=k, leaves=2000, size=.1, maxl=2, spread=1.5) for i, k in enumerate(("leaf_dark", "leaf_green"))]
    pts = R.scatter_xy(rs, -300, 300, -120, 520, 9000, 3.2, density=lambda x, y: ((y - sh(x)) > 4) * np.clip(.7 + R.nfbm(x, y, .02, 3, 31), 0, 1))
    for x, y in pts:
        if any((x - a) ** 2 + (y - b) ** 2 < (c + 1.5) ** 2 for a, b, c in placed):
            continue
        d = y - float(sh(x))
        r = rs.uniform()
        if d > 230 or (x < -40 and r < .55):
            q = mq[rs.randint(2)]
            s = rs.uniform(.8, 1.8)
        elif r < .45:
            q, s = pine[rs.randint(3)], rs.uniform(.7, 1.2)
        elif r < .8:
            q, s = oli[rs.randint(2)], rs.uniform(.8, 1.3)
        else:
            q, s = cyp, rs.uniform(.7, 1.1)
        R.place(q, col, (x, y, gz(x, y) - .2), rs.uniform(0, 6), s, (.06, 0))
    pts = R.scatter_xy(rs, -1400, 1400, 400, 1800, 7000, 12)
    z = ground(pts[:, 0], pts[:, 1]) + 60 * R.sstep(500, 1500, pts[:, 1])
    R.forest(mq + oli, col, rs, np.column_stack([pts, z - .3]), s=(1.6, 2.6))
    B.flush()

    sun = R.phys_sky(elev=24, rot=168, strength=.14, aerosol=.7, air=1.2,
                     clouds=dict(cover=.22, lit="#f6f6f4", near="#ffffff", dark="#a7b1c0", scale=1.4, seed=3.3, f=.75, rim=1.1, soft=.12, opacity=.9),
                     sun=(4.4, "#fff6e8", .6), light=1.15)
    cam = L.add_camera(SHOTS["wide"]["loc"], look_at=SHOTS["wide"]["look"], lens=24)
    cam.data.clip_end = 8000
    return dict(camera=cam, M=M, exposure=0.35, look="base", sun=sun, water_z=0.0, stats=X.scene_stats())
