"""
Banja Luka · Kastel fortress on the Vrbas and the Ferhadija mosque, autumn rain at dusk.
Vrbas runs along X (y < 0), fortress wall on the bank at y = 6, Ferhadija behind it.
Second set (cfg-free, far away at x = 600): the Ferhadija courtyard on wet stone.
"""
import math
import random

import numpy as np

import citylib as C
import pro_real_ext as X
import pro_real_lib as L
import real as R

QX = 600.0                       # courtyard set
SHOTS = {
    "wide": dict(loc=(-26.0, -36.0, 2.6), look=(4.0, 6.0, 9.4), lens=25, b=(1.4, 0.4, 7.0)),
    "court": dict(loc=(QX - 4.5, -29.0, 1.7), look=(QX + 1.6, 0.0, 9.6), lens=22, b=(0.9, 0.1, 4.0)),
    "walk": dict(loc=(-50.0, 1.2, 3.25), look=(-12.0, 3.1, 5.0), lens=28, b=(0.2, 0.1, 5.5)),
}


def bank_z(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    e = -3.0 + 1.0 * R.nfbm(x, x * 0, .06, 3, 4)
    d = y - e
    return np.where(d < 0, np.maximum(-2.5, d * .5), 1.5 * R.sstep(0, 3.2, d) + .12 * R.nfbm(x, y, .5, 4, 6) * R.sstep(0, 2, d))


def fort_wall(B, rng, pts, h=7.0, th=2.4):
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        ln = math.hypot(bx - ax, by - ay)
        yaw = math.degrees(math.atan2(by - ay, bx - ax))
        F = list(R.faces_of((ax + bx) / 2, (ay + by) / 2, 0, ln, th, yaw).values())
        ops = [(x, 4.4, .22, .95, 0) for x in np.arange(3, ln - 3, 5.2)]
        R.wall(B, F[0][0], "fort", ln, h, ops, reveal=.7)
        for k in (1, 2, 3):
            G, sp = F[k]
            B.quad("fort", [G.p(0, 0), G.p(sp, 0), G.p(sp, h), G.p(0, h)])
        B.quad("fort_top", [F[0][0].p(0, h), F[0][0].p(ln, h), F[2][0].p(0, h), F[2][0].p(ln, h)])
        F[0][0].box(B, "fort_trim", 0, h - 1.5, ln, .25, -.1, .16)
        # weathered coping stones, some missing
        x = 0.0
        while x < ln - .3:
            w = min(rng.uniform(.7, 1.3), ln - x)
            if rng.random() > .1:
                F[0][0].box(B, "fort_trim", x + .01, h, w - .02, rng.uniform(.26, .36), -.75, .1)
            x += w


def tower(B, rng, x, y, r, h, seg=26, roof=None):
    B.cyl("fort", r * 1.05, h, (x, y, h / 2), seg=seg, r2=r)
    B.cyl("fort_trim", r * 1.06, .3, (x, y, h - 1.4), seg=seg)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        if rng.random() > .08:
            B.box("fort_trim", (2 * math.pi * r / seg - .03, .8, .34), (x + math.cos(a) * (r - .3), y + math.sin(a) * (r - .3), h + .15), (0, 0, math.degrees(a) + 90))
    for k in range(5):
        a = math.radians(200 + k * 35)
        B.box("black", (.22, .3, 1.0), (x + math.cos(a) * r * 1.02, y + math.sin(a) * r * 1.02, h * .62), (0, 0, math.degrees(a) + 90))
    if roof:
        B.cyl(roof, r * 1.18, r * .95, (x, y, h + .3 + r * .47), seg=seg, r2=.05)


def dome8(B, x, y, z, r, drum_h, lit, rng, n=8):
    """octagonal / 12-sided drum with arched windows, ribbed lead dome, alem"""
    R_ = r * 1.06
    side = 2 * R_ * math.tan(math.pi / n)
    for i in range(n):
        a = 2 * math.pi * i / n - math.pi / 2
        c = (x + math.cos(a) * R_, y + math.sin(a) * R_)
        F, _ = R.faces_of(c[0] - math.cos(a) * .5, c[1] - math.sin(a) * .5, z, side, 1.0, math.degrees(a) + 90)["f"]
        ops = [(side / 2 - .42, drum_h * .22, .84, drum_h * .62, .42)] if drum_h > 1.2 else []
        R.wall(B, F, "ashlar", side, drum_h, ops, reveal=.3)
        for o in ops:
            R.window_fill(B, rng, F, *o[:4], reveal=.3, lit=lit, frame="iron", arch=.42, muntins=(1, 2), sill=None)
        F.box(B, "ashlar_trim", -.05, drum_h - .22, side + .1, .26, -.1, .2)
    B.ball("lead_r", r, (x, y, z + drum_h), scale=(1, 1, .86), subdiv=4)
    for i in range(24):                              # standing seams
        a = 2 * math.pi * i / 24
        prev = None
        for k in range(9):
            t = k / 8 * math.pi / 2
            q = (x + math.cos(a) * math.cos(t) * r * 1.004, y + math.sin(a) * math.cos(t) * r * 1.004, z + drum_h + math.sin(t) * r * .864)
            if prev:
                B.tube("lead_r", prev, q, .028, seg=4)
            prev = q
    t = z + drum_h + r * .86
    B.cyl("gold", .05, 1.5, (x, y, t + .7), seg=8)
    for zz, rr in ((.25, .24), (.62, .17), (.92, .12)):
        B.ball("gold", rr, (x, y, t + zz), subdiv=2)


def minaret(B, x, y, z0, h, lit):
    B.box("ashlar", (3.4, 3.4, h * .13), (x, y, z0 + h * .065))
    z = z0 + h * .13
    B.cyl("ashlar", 2.2, 2.6, (x, y, z + 1.3), seg=12, r2=1.32, rot=(0, 0, 15))
    z += 2.6
    s = h * .47
    B.cyl("ashlar", 1.28, s, (x, y, z + s / 2), seg=24, r2=1.18)
    z += s
    for i in range(4):
        B.cyl("ashlar_trim", 1.2 + i * .19, .24, (x, y, z + i * .24), seg=24, r2=1.36 + i * .19)
    zb = z + .95
    B.cyl("ashlar_trim", 2.05, .16, (x, y, zb), seg=24)
    if lit:
        B.cyl("lamp_soft", 1.95, .05, (x, y, zb - .11), seg=24)
    for i in range(24):
        a = 2 * math.pi * i / 24
        B.box("ashlar_trim", (.46, .1, .95), (x + math.cos(a) * 1.96, y + math.sin(a) * 1.96, zb + .55), (0, 0, math.degrees(a) + 90))
    u = h * .13
    B.cyl("ashlar", 1.02, u, (x, y, zb + u / 2), seg=24)
    B.cyl("ashlar_trim", 1.16, .25, (x, y, zb + u), seg=24)
    c = h * .15
    B.cyl("lead_r", 1.2, c, (x, y, zb + u + c / 2 + .1), seg=24, r2=.05)
    B.cyl("gold", .045, 1.6, (x, y, zb + u + c + .7), seg=6)
    for zz, rr in ((.25, .2), (.6, .14)):
        B.ball("gold", rr, (x, y, zb + u + c + zz), subdiv=2)
    return zb


def ferhadija(B, rng, x, y, z0, lights, lit=.95):
    """prayer hall with a 12-sided drum, stepped side wings, five... three-dome porch, minaret on the right"""
    W, D, H = 14.0, 13.0, 9.6
    fy = y + 6.4
    # hall
    for s, (F, span) in R.faces_of(x, fy + D / 2, z0, W, D, 0).items():
        ops = [(xx, 5.6, 1.0, 2.2, .5) for xx in (1.8, span / 2 - .5, span - 2.8)]
        if s == "f":
            ops = [(1.6, 1.1, 1.3, 2.5, 0), (span - 2.9, 1.1, 1.3, 2.5, 0), (span / 2 - 1.05, .1, 2.1, 3.6, .8)] + ops
        else:
            ops += [(xx, 1.2, 1.3, 2.4, 0) for xx in (1.8, span - 3.1)]
        R.wall(B, F, "ashlar", span, H, ops, reveal=.4)
        for o in ops:
            if o[2] > 2:
                F.box(B, "wood_dark", *o[:3], o[3], -.4, -.32)
                R.horseshoe(B, F, o[0], o[1], o[2], o[3] - .8, ("ashlar_trim", "ashlar_red"), 1.1, 1.55) if hasattr(R, "horseshoe") else None
            else:
                R.window_fill(B, rng, F, *o[:4], reveal=.4, lit=lit, frame="iron", arch=o[4], muntins=(2, 3), sill="ashlar_trim")
                F.box(B, "ashlar_trim", o[0] - .22, o[1] - .2, .22, o[3] + .4, 0, .07)
                F.box(B, "ashlar_trim", o[0] + o[2], o[1] - .2, .22, o[3] + .4, 0, .07)
                F.box(B, "ashlar_trim", o[0] - .22, o[1] + o[3], o[2] + .44, .24, 0, .09)
        F.box(B, "ashlar_trim", -.2, H - .3, span + .4, .42, -.2, .3)
    # transition: corner turrets + drum + dome
    for sx in (-1, 1):
        for sy in (0, 1):
            cx, cy = x + sx * (W / 2 - 1.3), fy + 1.3 + sy * (D - 2.6)
            B.cyl("ashlar", 1.15, 1.7, (cx, cy, z0 + H + .85), seg=8)
            B.ball("lead_r", 1.15, (cx, cy, z0 + H + 1.7), scale=(1, 1, .8), subdiv=3)
    dome8(B, x, fy + D / 2, z0 + H + .1, 5.9, 3.4, lit, rng, n=12)
    for sx in (-1, 1):                                  # side wings
        cx = x + sx * (W / 2 + 2.1)
        for s, (F, span) in R.faces_of(cx, fy + D * .55, z0, 4.2, D * .72, 0).items():
            ops = [(span / 2 - .55, 1.3, 1.1, 2.1, .55)]
            R.wall(B, F, "ashlar", span, 5.6, ops, reveal=.35)
            R.window_fill(B, rng, F, *ops[0][:4], reveal=.35, lit=lit, frame="iron", arch=.55, muntins=(1, 3))
            F.box(B, "ashlar_trim", -.12, 5.4, span + .24, .3, -.1, .2)
        B.ball("lead_r", 2.3, (cx, fy + D * .55, z0 + 5.6), scale=(.98, 1.6, .62), subdiv=4)
    # porch: 4 columns, 3 pointed arches, 3 domes
    pw, pd, ph = 15.4, 5.2, 6.7
    F = R.Face((x - pw / 2, fy - pd, z0), (1, 0, 0), (0, -1, 0))
    aw = 4.3
    g = (pw - 3 * aw) / 4
    ops = [(g + i * (aw + g), .35, aw, 5.5, 2.45) for i in range(3)]
    R.wall(B, F, "ashlar", pw, ph, [(o[0], o[1] + 3.0, o[2], o[3] - 3.0, o[4]) for o in ops], reveal=.7, z0=3.35)
    for i in range(4):
        xx = g / 2 + i * (aw + g)
        q = F.p(xx, 1.85, -.35)
        B.cyl("marble", .3, 2.5, q, seg=20, r2=.27)
        B.box("ashlar_trim", (.9, .9, .4), F.p(xx, .5, -.35))
        B.cyl("ashlar_trim", .3, .55, F.p(xx, 3.1, -.35), seg=20, r2=.52)
    for s in (-1, 1):
        cx = x + s * pw / 2
        G = R.Face((cx, fy - pd if s > 0 else fy, z0), (0, s, 0), (s, 0, 0))
        R.wall(B, G, "ashlar", pd, ph, [(.55, 3.35, pd - 1.1, 2.6, 2.0)], reveal=.6, z0=3.35)
    F.box(B, "ashlar_trim", -.2, ph - .1, pw + .4, .4, -.5, .3)
    B.box("ashlar_trim", (pw + .3, pd + .3, .2), (x, fy - pd / 2, z0 + ph + .3))
    for i in (-1, 0, 1):
        z = z0 + ph + .3
        B.cyl("ashlar", 2.35, .8 if i else 1.5, (x + i * 5.05, fy - pd / 2, z + (.4 if i else .75)), seg=12)
        B.ball("lead_r", 2.32, (x + i * 5.05, fy - pd / 2, z + (.8 if i else 1.5)), scale=(1, 1, .72), subdiv=4)
        B.cyl("gold", .035, .8, (x + i * 5.05, fy - pd / 2, z + (.8 if i else 1.5) + 2.0), seg=6)
        lights.append(((x + i * 5.05, fy - pd / 2, z0 + 4.6), 260))
        B.wire("black", (x + i * 5.05, fy - pd / 2, z0 + 6.6), (x + i * 5.05, fy - pd / 2 + .01, z0 + 4.9), sag=0, r=.012, n=2)
        B.ball("lamp_soft", .22, (x + i * 5.05, fy - pd / 2, z0 + 4.75), subdiv=2)
    B.box("paving_w", (pw, pd, .35), (x, fy - pd / 2, z0 + .17))
    B.box("ashlar_trim", (pw + .5, .5, .18), (x, fy - pd - .2, z0 + .08))
    minaret(B, x + W / 2 + 2.6, fy + .6, z0, 43.0, True)


def build(cfg=None):
    rng = random.Random(5)
    rs = np.random.RandomState(5)
    col = L.collection("BANJALUKA")
    M = C.Mats(wet=True, lit=True)
    R.base_specs(M, wet=.8)
    R.extra_specs(M)
    a = M.add
    a("fort", "wall", "#8f8470", rough=.8, panel=(.5, .27), joint_w=.016, joint=(.35, .33, .3, 1), vary=.3, streaks=1.0, blot=.6, bump=.9, wet=.6, rise=2.2)
    a("fort_trim", "wall", "#9a907c", rough=.8, streaks=.5, blot=.5, bump=.6, wet=.6, rise=0, grain=14)
    a("fort_top", "wall", "#5f6240", rough=.95, blot=.6, wet=.3)
    a("ashlar", "wall", "#c3b594", rough=.75, panel=(.7, .34), joint_w=.008, joint=(.55, .52, .48, 1), vary=.12, streaks=.7, blot=.35, bump=.5, wet=.5, rise=0)
    a("ashlar_trim", "wall", "#cdc1a4", rough=.7, streaks=.35, blot=.3, bump=.4, wet=.5, rise=0)
    a("ashlar_red", "wall", "#a4664a", rough=.7, streaks=.2, wet=.5, rise=0)
    a("marble", "wall", "#cfc9bd", rough=.35, streaks=.2, blot=.4, wet=.3, rise=0)
    a("lead_r", "metal", "#59626b", metal=.7, rough=.38, rust=.08, wet=.6)
    a("paving_w", "pavers", "#8d8678", wet=.95, bump=.4, tile=(.8, .5), cls="ground", puddles=True, puddle_world=True, puddle_scale=.22, puddle_amount=.62)
    a("path", "pavers", "#7c766b", wet=.95, bump=.5, tile=(.24, .12), cls="ground", puddles=True, puddle_world=True, puddle_scale=.32, puddle_amount=.58)
    warm = (*L.kelvin_rgb(2900), 1.0)
    a("lamp_soft", "bulb", "#f5e6c2", emission=(warm, 14.0), cls="emissive")
    a("boat_wood", "wall", "#4a3a2a", rough=.6, panel=(.22, 8.0), joint_w=.012, vary=.3, streaks=.4, bump=.6, wet=.6, rise=0)
    M.S["glass_warm"]["emission"] = (M.S["glass_warm"]["emission"][0], 2.6)
    M.S["glass_warm2"]["emission"] = (M.S["glass_warm2"]["emission"][0], 2.0)
    M.put("terrain", R.ground_material("terrain", "#3f4a22", "#5a5a30", "#2c3118", scale=.12, cls_scale=2.2, rough=.8))
    M.put("water", R.river_material(deep="#12201a", shallow="#24392c", rough=.06, wave=.42, scale=1.2, flow=(1, .02), foam=.05), cls="water")
    B = C.Batch("bl", M, col)
    lights = []

    # ---- riverside
    L.plane("water", (700, 260), (0, -128, 0), col=col, mat=M("water"))
    xx, yy = np.meshgrid(np.linspace(-190, 200, 620), np.linspace(-7, 60, 160))
    R.grid_mesh("terrain", np.stack([xx, yy, bank_z(xx, yy)], -1), M("terrain"), col)
    B.box("path", (340, 3.0, .1), (0, 1.6, 1.56))
    for s in (-1, 1):
        B.box("fort_trim", (340, .16, .2), (0, 1.6 + s * 1.58, 1.56))
    pts = [(-120, 12), (-52, 6.6), (-12, 5.4), (-9, 5.4), (34, 7.2), (42, 7.2), (120, 13)]
    fort_wall(B, rng, pts[:3], h=9.0)
    fort_wall(B, rng, pts[3:5], h=9.0)
    fort_wall(B, rng, pts[5:], h=8.2)
    tower(B, rng, -9.5, 5.2, 5.2, 12.5, roof="shingle")
    tower(B, rng, 38.0, 6.6, 4.8, 11.0)
    tower(B, rng, -54.0, 7.8, 4.6, 10.6)
    ferhadija(B, rng, 17.0, 34.0, 2.6, lights)
    # river side trees: willows over the water, big planes inside the walls
    wil = [R.willow_tree(f"wil{i}", M, 30 + i, h=9.5) for i in range(2)]
    big = [R.broad_tree(f"big{i}", M, 10 + i, h=15, leaf=k, leaves=15000, size=.2, maxl=4) for i, k in enumerate(("leaf_autumn", "leaf_green", "leaf_gold"))]
    far = [R.broad_tree(f"far{i}", M, 40 + i, h=12, leaf=k, leaves=3600, size=.36, maxl=3) for i, k in enumerate(("leaf_green", "leaf_dark", "leaf_rust", "leaf_gold"))]
    for x, y, k in ((-23.5, -2.2, .9), (24, -1.8, 1.05), (54, -2.0, 1.1), (-68, -1.6, 1.0), (-38, -1.9, .8), (84, -2, 1.1)):
        R.place(wil[int(abs(x)) % 2], col, (x, y, .5), x, k)
    for x, y, k in ((-30, 17, 1.0), (-44, 21, 1.1), (-17, 24, .95), (2, 18, .72), (40, 20, 1.0), (52, 26, 1.1), (-66, 22, 1.1), (70, 24, 1.1), (30, 58, 1.2), (-4, 60, 1.2)):
        R.place(big[int(abs(x)) % 3], col, (x, y, 2.2), x, k)
    pts = R.scatter_xy(rs, -190, 200, 48, 60, 80, 5)
    for x, y in pts:
        R.place(far[rs.randint(4)], col, (x, y, 1.5), rs.uniform(0, 6), rs.uniform(.8, 1.3))
    # hills behind the town, houses at their foot
    xx, yy = np.meshgrid(np.linspace(-700, 800, 200), np.linspace(58, 1100, 140))
    hz = lambda x, y: 1.5 + R.sstep(150, 800, y) * 120 * (.75 + .6 * R.nfbm(x, y, .004, 5, 14))
    R.grid_mesh("terrain", np.stack([xx, yy, hz(xx, yy)], -1), M("terrain"), col)
    pts = R.scatter_xy(rs, -520, 640, 150, 950, 4200, 9)
    z = hz(pts[:, 0], pts[:, 1])
    R.forest(far, col, rs, np.column_stack([pts, z - .4]), s=(1.0, 1.6))
    for i in range(46):
        x, y = rs.uniform(-190, 220), rs.uniform(66, 140)
        if abs(x - 17) < 16 and y < 80:
            continue
        R.rhouse(B, rng, x, y, 1.4, rs.uniform(9, 14), rs.uniform(8, 11), floors=rng.choice((2, 3, 3)), yaw=rs.uniform(-15, 15), wallk=rng.choice(("plaster_white", "plaster_ochre", "plaster_grey")), roof="tile_red", sides="f", lit=.35, door=False)
    # dajak boats, long and narrow
    def boat(cx, cy, yaw, ln=9.0):
        n = 16
        prev = None
        for i in range(n + 1):
            t = i / n * 2 - 1
            w = .56 * (1 - abs(t) ** 3.2) + .06
            zt = .42 + .34 * abs(t) ** 2.6
            zb = -.12 + .4 * abs(t) ** 3.4
            q = []
            for lx, lz in ((-w, zt), (-w * .72, zb), (w * .72, zb), (w, zt), (w - .05, zt), (w * .68, zb + .07), (-w * .68, zb + .07), (-w + .05, zt)):
                a_, b_ = C.rot2(t * ln / 2, lx, yaw)
                q.append((cx + a_, cy + b_, lz))
            if prev:
                for k in range(8):
                    j = (k + 1) % 8
                    B.quad("boat_wood", [prev[k], q[k], q[j], prev[j]])
            prev = q
        for t in (-.45, .1, .55):
            a_, b_ = C.rot2(t * ln / 2, 0, yaw)
            B.box("boat_wood", (.24, .95, .04), (cx + a_, cy + b_, .34), (0, 0, yaw))
        a_, b_ = C.rot2(-ln * .1, .2, yaw)
        B.tube("wood_mid", (cx + a_, cy + b_, .38), (cx + a_ + math.cos(math.radians(yaw + 3)) * 5.2, cy + b_ + math.sin(math.radians(yaw + 3)) * 5.2, .62), .025)
    boat(-14.5, -16.5, 16)
    boat(-19.0, -23.0, 24)
    boat(-5.5, -7.2, 4)
    boat(8.5, -5.6, -5)
    rocks = [R.rock_mesh(f"rk{i}", M, i) for i in range(5)]
    for i in range(260):
        x = rs.uniform(-100, 110)
        R.place(rocks[i % 5], col, (x, -3 + rs.normal() * .8, rs.uniform(-.15, .25)), rs.uniform(0, 6), rs.uniform(.15, .55))
    gr = [R.grass_clump(f"g{i}", M, i, n=60, h=.4, r=.4) for i in range(3)]
    pts = np.concatenate([R.scatter_xy(rs, -70, 60, -3.0, -.2, 2400, .3), R.scatter_xy(rs, -70, 60, 3.4, 5.6, 1700, .35)])
    z = bank_z(pts[:, 0], pts[:, 1])
    for (x, y), zz in zip(pts, z):
        if zz > .35:
            R.place(gr[rs.randint(3)], col, (x, y, zz), rs.uniform(0, 6), rs.uniform(.5, 1.15))
    posts = []
    for x in np.arange(-86, 90, 13.0):
        posts.append(C.lamp_post(B, float(x), 3.6, 1.5, h=3.9))
    for x in (-46, -33, -20, 6, 20):
        for k in range(4):
            B.box("wood_mid", (1.8, .1, .05), (x, 3.75 + k * .13, 2.05))
        for k in range(3):
            B.box("wood_mid", (1.8, .04, .1), (x, 4.28, 2.2 + k * .14))
        for sx in (-.75, .75):
            B.box("iron", (.06, .5, .55), (x + sx, 3.95, 1.8))

    # ---- courtyard set
    B.box("paving_w", (90, 70, .3), (QX, 0, -.15))
    ferhadija(B, rng, QX, 0.0, .02, lights)
    # sadrvan (fountain) left, stone wall, trees, houses of the old town behind
    sx, sy = QX - 9.5, -7.0
    B.cyl("ashlar", 1.9, .95, (sx, sy, .48), seg=12)
    B.cyl("ashlar_trim", 2.05, .14, (sx, sy, 1.0), seg=12)
    B.cyl("water", 1.7, .04, (sx, sy, 1.02), seg=12)
    for i in range(8):
        a_ = i * math.pi / 4
        B.cyl("wood_dark", .1, 3.0, (sx + math.cos(a_) * 2.8, sy + math.sin(a_) * 2.8, 1.5), seg=8)
    B.cyl("wood_dark", 3.7, .16, (sx, sy, 3.05), seg=8)
    B.cyl("lead_r", 3.9, 1.7, (sx, sy, 3.95), seg=8, r2=.1)
    B.ball("lamp_soft", .16, (sx, sy, 2.6), subdiv=2)
    lights.append(((sx, sy, 2.4), 160))
    for x0, x1, y0, y1 in ((-34, 34, 27, 28), (-34, -33, -30, 27), (33, 34, -30, 27)):
        B.box("fort", (x1 - x0, y1 - y0, 2.8), (QX + (x0 + x1) / 2, (y0 + y1) / 2, 1.4))
        B.box("fort_trim", (x1 - x0 + .2, y1 - y0 + .2, .22), (QX + (x0 + x1) / 2, (y0 + y1) / 2, 2.9))
    for x, y, k in ((-20, 12, 1.0), (22, 16, 1.05), (-26, -4, .9), (27, -2, .95), (-15, 33, 1.1), (12, 36, 1.2)):
        R.place(big[int(abs(x)) % 3], col, (QX + x, y, 0), x, k)
    for i in range(16):
        x = -80 + i * 11
        R.rhouse(B, rng, QX + x, 46 + rs.uniform(-3, 8), 0, rs.uniform(8, 11), 9, floors=rng.choice((2, 3)), wallk=rng.choice(("plaster_white", "plaster_ochre", "plaster_rose")), roof="tile_red", sides="f", lit=.45)
    for x, y in ((-13.5, -14), (13.0, -13), (-13.5, -1), (15.5, -2)):
        posts.append(C.lamp_post(B, QX + x, y, 0, h=3.8))
    B.flush()

    sun = R.phys_sky(elev=5, rot=200, strength=.22, aerosol=3.0,
                     clouds=dict(cover=.93, lit="#8d99aa", near="#a9adb5", dark="#4e5a6b", scale=1.0, seed=6.1, f=.7, rim=1.0, soft=.26, opacity=1.0),
                     fog=("#8793a2", .2, .8), light=1.35)
    warm = L.kelvin_rgb(2700)
    for (x, y, z) in posts:
        L.add_light("POINT", "lamp", (x, y, z - .35), 210, color=warm, size=.18, col=col)
    for p, e in lights:
        L.add_light("POINT", "in", tuple(p), e, color=L.kelvin_rgb(2800), size=.3, col=col)
    from mathutils import Vector
    for bx, by, bz in ((17.0, 34.0, 2.6), (QX, 0.0, 0.0)):
        for dx, dy, tx, tz, e in ((-10, -2, -3, 14, 1500), (10, -2, 3, 14, 1500), (13, 2, 9.6, 30, 2600)):
            ob = L.add_light("SPOT", "flood", (bx + dx, by + dy, bz + .5), e, color=(1.0, .72, .45), spot_deg=60, blend=.9, size=.35, col=col)
            ob.rotation_euler = (Vector((bx + tx, by + 9, bz + tz)) - ob.location).to_track_quat("-Z", "Y").to_euler()
    cam = L.add_camera(SHOTS["wide"]["loc"], look_at=SHOTS["wide"]["look"], lens=25)
    cam.data.clip_end = 5000
    return dict(camera=cam, M=M, exposure=0.35, look="base", sun=(0, 1, .2), water_z=0.0, stats=X.scene_stats())
