"""
Blagaj · the Buna spring flowing out of the cave under a 120 m cliff, the dervish house (tekija) on the
right bank. Morning, mist lying on the water.
Cliff along X around y = 0 facing -Y, cave mouth at x = -4, river flows to -Y, camera downstream.
"""
import math
import random

import numpy as np

import citylib as C
import pro_real_ext as X
import pro_real_lib as L
import real as R

SHOTS = {
    "wide": dict(loc=(13.0, -100.0, 4.4), look=(7.0, 0.0, 31.0), lens=23, b=(-1.4, 0.6, 9.0)),
    "tekija": dict(loc=(-5.0, -42.0, 2.0), look=(19.0, -14.0, 8.5), lens=29, b=(1.4, 0.3, 3.5)),
    "air": dict(loc=(-70.0, -170.0, 58.0), look=(6.0, -10.0, 30.0), lens=30, b=(8.0, -2.0, 12.0)),
}
H = 118.0
CAVE = (-4.0, 15.0, 11.0)          # x, width, height


def yc(x):
    """foot line of the cliff: a shallow amphitheatre"""
    x = np.asarray(x, float)
    return -0.0016 * x ** 2 + 2.0 * R.nfbm(x, x * 0 + 1.7, .05, 4, 3)


def rx(y):
    """river centre"""
    y = np.asarray(y, float)
    return -4.0 + 16 * np.sin(np.minimum(y + 60, 0) / 55.0) * R.sstep(-60, -110, y)


def hw(y):
    return 13.5 + 6.0 * R.sstep(-20, -90, y)


def ground(x, y):
    """valley floor in front of the cliff (y < yc)"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = np.abs(x - rx(y)) - hw(y)
    n = R.nfbm(x, y, .03, 5, 7)
    side = R.sstep(60, 210, np.abs(x)) * (45 + 40 * R.nfbm(x, y, .006, 4, 11, ridged=True))
    talus = R.sstep(-40, -2, y) * R.sstep(14, 40, np.abs(x - CAVE[0])) * 14 * R.sstep(-28, 0, y)
    bank = R.sstep(0, 10, d) * 2.6 + R.sstep(18, 80, d) * 7
    z = np.where(d < 0, np.maximum(-2.6, d * .35), bank + talus + side + n * (.5 + 3 * R.sstep(20, 90, d)))
    return z


def gz(x, y):
    return float(ground(np.array([x]), np.array([y]))[0])


def top_z(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return H + 6 * R.sstep(0, 80, y) + 30 * R.nfbm(x, y, .006, 4, 19, ridged=True) + 70 * R.sstep(150, 600, y) + 3 * R.nfbm(x, y, .05, 3, 4)


def cliff(M, col):
    ns, nt = 560, 300
    s = np.linspace(-170, 170, ns)
    t = np.linspace(-.05, 1, nt)
    S, T = np.meshgrid(s, t)
    ztop = top_z(S, yc(S) + 1.5)
    Z = ztop * T
    # overhang near the top, ledges, ridged strata, vertical gullies
    ledge = 1.6 * np.sin(Z * .35 + 3.0 * R.nfbm(S, Z, .05, 3, 12))
    d = 3.0 * R.nfbm(S, Z * .6, .05, 6, 21, ridged=True) + .5 * R.nfbm(S, Z * 1.4, .4, 5, 22) + .6 * ledge \
        + 4.0 * R.nfbm(S * 1.0, Z * .08, .09, 5, 31, ridged=True) + 1.2 * R.nfbm(S * 2.0, Z * .2, .3, 4, 32)
    gully = 5.0 * R.sstep(.55, .85, R.nfbm(S * .7, S * 0, .045, 3, 41)) * (1 - T)
    lean = -6.0 * T ** 1.6 + 3.0 * T                       # leaning out at the top
    # cave: a dark recess at the foot
    cx, cw, ch = CAVE
    u = np.abs(S - cx) / (cw / 2)
    arch = ch * np.sqrt(np.clip(1 - u ** 2, 0, 1)) * (1 + .25 * R.nfbm(S, Z, .3, 3, 9))
    cave = np.where((u < 1) & (Z < arch), 16 * np.clip(1 - (Z / np.maximum(arch, .1)) ** 3, 0, 1) * np.clip(1 - u ** 4, 0, 1), 0)
    Y = yc(S) - lean - d * R.sstep(1.0, .9, T) + gully + cave + 1.5 * R.sstep(.95, 1, T)
    Z = Z + .5 * R.nfbm(S * 1.3, Y + Z, .5, 4, 23) * R.sstep(1.0, .95, T)
    R.grid_mesh("cliff", np.stack([S, Y, Z], -1), M("cliff_r"), col)
    # back of the cave
    B = np.linspace(-1, 1, 40)
    zz = np.linspace(-2, ch + 1, 20)
    Bx, Bz = np.meshgrid(B, zz)
    R.grid_mesh("cave", np.stack([cx + Bx * cw * .55, 17 + 2 * np.abs(Bx) + yc(cx), Bz], -1), M("cave_r"), col)


def tekija(B, rng, lights):
    """the dervish house: stone base in the water, white walls, timber upper floor on brackets,
    stone slab roofs; the turbe (two tombs) under a small roof next to it"""
    x0, y0 = 19.0, -13.0
    z0 = 1.1
    # terrace wall rising out of the water
    B.box("stone_rough", (16.5, 13.0, 3.6), (x0 + 1.5, y0, z0 - 1.9))
    B.box("limestone_dark", (16.9, 13.4, .25), (x0 + 1.5, y0, z0 - .05))
    # main house: ground floor masonry, upper floor overhanging the river
    R.rhouse(B, rng, x0 + 2.0, y0 - .5, z0, 9.5, 8.0, floors=2, fh=3.0, yaw=-90, wallk="plaster_white", roof="slab_r", roof_h=2.6,
             over=1.1, sides="frl", base="stone_rough", base_h=1.1, jetty=.9, frame="wood_dark", bay=1.6, ww=.8, wh=1.0, chim=1, shutters=None)
    # the smaller wing toward the cliff
    R.rhouse(B, rng, x0 + 3.5, y0 + 8.0, z0 + .4, 7.0, 6.0, floors=2, fh=2.9, yaw=-90, wallk="plaster_white", roof="slab_r", roof_h=2.2,
             over=.9, sides="fl", base="stone_rough", base_h=1.0, frame="wood_dark", bay=1.7, ww=.8, wh=1.0, chim=0)
    # timber balcony (kamerija) over the water on carved posts
    bx = x0 - 4.0
    B.box("wood_dark", (2.4, 7.0, .2), (bx, y0 - .8, z0 + 3.1))
    for yy in np.linspace(y0 - 4.1, y0 + 2.5, 5):
        B.box("wood_dark", (.18, .18, 4.4), (bx - 1.0, yy, z0 + .9))
        B.box("wood_dark", (.12, .12, 1.0), (bx - 1.1, yy, z0 + 3.7))
    B.box("wood_mid", (.08, 7.0, .1), (bx - 1.15, y0 - .8, z0 + 4.2))
    for yy in np.linspace(y0 - 4.2, y0 + 2.6, 22):
        B.box("wood_mid", (.05, .05, 1.0), (bx - 1.15, yy, z0 + 3.7))
    R.hip_roof(B, "slab_r", bx + .2, y0 - .8, z0 + 5.6, 2.8, 7.4, .9, yaw=0, over=.5)
    for yy in np.linspace(y0 - 4.1, y0 + 2.5, 5):
        B.box("wood_dark", (.16, .16, 1.5), (bx - 1.0, yy, z0 + 4.85))
    lights.append(((bx + .3, y0 - .8, z0 + 4.4), 60))
    # turbe: small open pavilion with a pyramid slab roof
    tx, ty = x0 + 2.0, y0 - 9.5
    B.box("stone_rough", (5.2, 5.2, .6), (tx, ty, z0 + .3))
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box("limestone", (.45, .45, 2.6), (tx + sx * 2.0, ty + sy * 2.0, z0 + 1.9))
    B.box("limestone", (5.0, 5.0, .35), (tx, ty, z0 + 3.35))
    R.hip_roof(B, "slab_r", tx, ty, z0 + 3.5, 5.0, 5.0, 2.2, over=.45)
    for sx in (-1, 1):
        B.box("plaster_white", (1.0, 2.0, .7), (tx + sx * .8, ty, z0 + .95))
        B.box("cloth_teal", (1.06, 2.06, .1), (tx + sx * .8, ty, z0 + 1.35))
    # stepping wall / path along the bank
    for i in range(14):
        B.box("stone_rough", (3.0, 2.6, 1.4), (x0 + 1.0 + rng.uniform(-.3, .3), y0 - 15 - i * 2.6, gz(x0, y0 - 15 - i * 2.6) - .4))


def build(cfg=None):
    rng = random.Random(11)
    rs = np.random.RandomState(11)
    col = L.collection("BLAGAJ")
    M = C.Mats(wet=False, lit=False)
    R.base_specs(M)
    R.extra_specs(M)
    M.put("cliff_r", R.cliff_material("cliff_r", color="#9d968a", dark="#3d3a35", moss=.3, wet=.2, moss_col="#4d5926", strata=.07, cracks=.65))
    M.put("cave_r", R.cliff_material("cave_r", color="#3a3833", dark="#1a1917", moss=.2, wet=.8, cracks=.2))
    M.put("rock_w", R.cliff_material("rock_w", color="#77736a", dark="#37352f", moss=.85, wet=.75, moss_col="#41581f", cracks=.3))
    M.put("terrain", R.slope_material("terrain", "#4f6028", "#69733a", "#3b4720", rock="#9a9385", rock_dark="#4f4a42", lo=.6, hi=.82))
    M.put("water", R.river_material(deep="#0c3833", shallow="#2a7a68", rough=.035, wave=.4, scale=.9, foam=.35, flow=(0, -1), foam_at=(-4, -4, 9, 14)), cls="water")
    B = C.Batch("bl", M, col)
    lights = []

    L.plane("water", (900, 900), (0, -330, 0), col=col, mat=M("water"))
    cliff(M, col)
    for x0, x1, y0, y1, nx, ny in ((-230, 230, -420, 6, 380, 330),):
        xx, yy = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
        yy = np.minimum(yy, yc(xx) - .5)
        zz = ground(xx, yy)
        R.grid_mesh("terrain", np.stack([xx, yy, zz], -1), M("terrain"), col)
    # plateau above the cliff
    xx, yy = np.meshgrid(np.linspace(-170, 170, 200), np.linspace(0, 700, 180))
    yy = np.maximum(yy, yc(xx) + 1.0)
    R.grid_mesh("terrain", np.stack([xx, yy, top_z(xx, yy) - .3], -1), M("terrain"), col)
    for a in (-1, 1):
        xx, yy = np.meshgrid(np.linspace(160, 900, 160), np.linspace(-420, 700, 200))
        zz = np.maximum(ground(a * xx, np.minimum(yy, -1)), top_z(a * xx, yy) * R.sstep(-60, 20, yy))
        R.grid_mesh("terrain", np.stack([a * xx, yy, zz - .5], -1), M("terrain"), col)

    tekija(B, rng, lights)

    # boulders in and along the water
    rocks = [R.rock_mesh(f"rk{i}", M, i, mat="rock_w") for i in range(6)]
    for i in range(160):
        y = rs.uniform(-150, -8)
        side = rs.choice((-1, 1))
        x = float(rx(y)) + side * (float(hw(y)) + rs.uniform(-3.5, 2.5))
        if 10 < x < 32 and y > -40:
            continue
        R.place(rocks[i % 6], col, (x, y, max(gz(x, y), -.6)), rs.uniform(0, 6), rs.uniform(.4, 1.6))
    for i in range(40):                               # scree at the cave mouth
        x = CAVE[0] + rs.normal() * 9
        y = float(yc(x)) - rs.uniform(1, 6)
        R.place(rocks[i % 6], col, (x, y, rs.uniform(-.4, .4)), rs.uniform(0, 6), rs.uniform(.6, 1.8))

    # vegetation: figs and ivy-bushes on the cliff ledges, trees on the banks, forest above
    tr = [R.broad_tree(f"t{i}", M, 30 + i, h=11, leaf=k, leaves=9000, size=.2, maxl=3) for i, k in enumerate(("leaf_green", "leaf_dark", "leaf_willow", "leaf_gold"))]
    wil = R.willow_tree("wil", M, 5, h=10)
    bu = [R.broad_tree(f"b{i}", M, 60 + i, h=2.4, leaf=k, leaves=2600, size=.1, maxl=2, spread=1.6, cfg=dict(ang=(40, 85))) for i, k in enumerate(("leaf_green", "leaf_dark", "leaf_dark"))]
    gr = [R.grass_clump(f"g{i}", M, i, n=70, h=.55, r=.45) for i in range(3)]
    con = [R.conifer(f"c{i}", M, i, h=14, whorls=18, twigs=8, w=.36) for i in range(2)]
    far = [R.broad_tree(f"f{i}", M, 80 + i, h=10, leaf=k, leaves=2400, size=.42, maxl=3) for i, k in enumerate(("leaf_green", "leaf_dark", "leaf_rust"))]
    for i in range(380):                              # ledge bushes
        x = rs.uniform(-150, 150)
        if abs(x - CAVE[0]) < 11:
            continue
        t = rs.uniform(.12, .97) ** .8
        z = float(top_z(np.array([x]), np.array([float(yc(x)) + 1.5])[0:1])[0]) * t
        y = float(yc(x)) - (-6.0 * t ** 1.6 + 3.0 * t) - rs.uniform(.5, 3.5)
        R.place(bu[i % 3], col, (x, y, z), rs.uniform(0, 6), rs.uniform(.5, 1.6), (rs.uniform(.2, .8), rs.normal() * .2))
    for i in range(500):
        x = rs.uniform(-120, 120)
        t = rs.uniform(.02, .9)
        z = H * t
        y = float(yc(x)) - (-6.0 * t ** 1.6 + 3.0 * t) - rs.uniform(-.2, 2.5)
        R.place(gr[i % 3], col, (x, y, z), rs.uniform(0, 6), rs.uniform(.8, 1.8), (rs.uniform(.3, 1.1), 0))

    def bank_ok(x, y):
        d = np.abs(x - rx(y)) - hw(y)
        return (d > 3.0) & ~((x > 8) & (x < 34) & (y > -30)) & (y < yc(x) - 3) & (np.hypot(x - 13, y + 100) > 14) & (np.hypot(x + 13, y + 52) > 8)
    pts = R.scatter_xy(rs, -180, 180, -420, -4, 2600, 3.8, density=lambda x, y: bank_ok(x, y) * np.clip(.55 + R.nfbm(x, y, .02, 3, 3), 0, 1))
    for x, y in pts:
        d = abs(x - float(rx(y))) - float(hw(y))
        k = wil if (d < 9 and rs.uniform() < .35) else tr[rs.randint(4)]
        R.place(k, col, (x, y, gz(x, y) - .2), rs.uniform(0, 6), rs.uniform(.6, 1.15))
    pts = R.scatter_xy(rs, -170, 170, 6, 700, 6000, 6.5)
    z = top_z(pts[:, 0], pts[:, 1])
    m = R.nfbm(pts[:, 0], pts[:, 1], .01, 3, 51) + rs.normal(size=len(pts)) * .2 > .15
    P = np.column_stack([pts, z - .4])
    R.forest(con, col, rs, P[m], s=(.9, 1.4))
    R.forest(far, col, rs, P[~m], s=(.9, 1.4))
    pts = R.scatter_xy(rs, -900, 900, -420, 700, 5000, 9)
    pts = pts[np.abs(pts[:, 0]) > 165]
    zz = np.maximum(ground(pts[:, 0], np.minimum(pts[:, 1], -1)), top_z(pts[:, 0], pts[:, 1]) * R.sstep(-60, 20, pts[:, 1]))
    R.forest(far + con, col, rs, np.column_stack([pts, zz - .6]), s=(1.0, 1.5))
    # grass on the near banks
    pts = R.scatter_xy(rs, -45, 45, -125, -40, 2400, .5, density=lambda x, y: ((np.abs(x - rx(y)) - hw(y)) > .8) * 1.0)
    for x, y in pts:
        R.place(gr[rs.randint(3)], col, (x, y, gz(x, y)), rs.uniform(0, 6), rs.uniform(.7, 1.5))
    # the fortress ruin on the rim (Stjepan grad)
    for i in range(9):
        a = i / 9 * math.tau
        fx, fy = 40 + 26 * math.cos(a), 70 + 18 * math.sin(a)
        B.box("stone_rough", (15, 2.0, 9 + 3 * math.sin(i * 1.7)), (fx, fy, float(top_z(np.array([fx]), np.array([fy]))[0]) + 3), (0, 0, math.degrees(a) + 90))
    B.flush()

    sun = R.phys_sky(elev=21, rot=112, strength=.13, aerosol=2.4,
                     clouds=dict(cover=.38, lit="#f1ece2", near="#fff3df", dark="#9aa1ac", scale=1.1, seed=5.5, f=.55, rim=1.2, soft=.18, opacity=.95),
                     sun=(3.8, "#ffe9c8", 1.0), light=1.25)
    for p, e in lights:
        L.add_light("POINT", "lamp", p, e, color=L.kelvin_rgb(2700), size=.2, col=col)
    cam = L.add_camera(SHOTS["wide"]["loc"], look_at=SHOTS["wide"]["look"], lens=23)
    cam.data.clip_end = 6000
    return dict(camera=cam, M=M, exposure=0.5, look="base", sun=sun, water_z=0.0, stats=X.scene_stats())
