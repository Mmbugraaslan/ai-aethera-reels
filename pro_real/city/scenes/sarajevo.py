"""
Sarajevo · Vijecnica on the Miljacka, heavy snow at blue hour.
River along X between y = -20 and y = 0, city hall front at y = 14 facing the river (-Y).
"""
import math
import random

import numpy as np

import citylib as C
import pro_real_ext as X
import pro_real_lib as L
import real as R

SHOTS = {
    "wide": dict(loc=(-31.0, -27.5, 5.6), look=(5.0, 12.0, 9.8), lens=25, b=(1.5, 0.4, 6.5)),
    "front": dict(loc=(-8.5, 1.6, 1.75), look=(3.2, 16.0, 9.6), lens=22, b=(1.6, 0.2, 1.6)),
    "quay": dict(loc=(-72.5, 3.4, 1.9), look=(-16.0, 7.9, 5.8), lens=30, b=(0.3, 0.1, 7.0)),
}
FY = 14.0
W = 46.0


def crest(B, F, z, span, k="vstone", step=1.15, h=1.25):
    """Moorish stepped merlons with rounded heads"""
    n = max(1, int(span / step))
    w = span / n
    for i in range(n):
        x = i * w
        F.box(B, k, x + w * .08, z, w * .84, h * .42, -.38, .02)
        F.box(B, k, x + w * .22, z + h * .42, w * .56, h * .32, -.36, .0)
        F.box(B, k, x + w * .37, z + h * .74, w * .26, h * .26, -.34, -.02)
        F.box(B, "snow", x + w * .06, z + h * .42, w * .88, .09, -.42, .05)
        F.box(B, "snow", x + w * .34, z + h, w * .32, .1, -.38, .02)


def horseshoe(B, F, x, z, w, h, key, r0, r1, dep=.12, n=14):
    """proud voussoir band around an arch springing at z + h"""
    c = x + w / 2
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        P = [(c - r * math.cos(a), z + h + r * math.sin(a)) for r, a in ((r0, a0), (r0, a1), (r1, a1), (r1, a0))]
        k = key[i % 2]
        B.hexa(k, [F.p(*q, 0) for q in P], [F.p(*q, dep) for q in P])


def twin(B, rng, F, x, z, w, h, lit, ops, fills):
    """biforate window group under one arch frame"""
    g = .28
    hw = (w - g) / 2
    for i in range(2):
        ops.append((x + i * (hw + g), z, hw, h, hw / 2))
        fills.append((x + i * (hw + g), z, hw, h, hw / 2, lit))


def vijecnica(B, rng, lights):
    H = 17.2
    y0 = FY
    z0 = .9
    vol = [  # cx, y front, width, depth, height, kind
        (0.0, y0, W, 32.0, H, "body"),
        (-W / 2 + 4.6, y0 - 1.3, 9.6, 34.0, H + 2.6, "corner"),
        (W / 2 - 4.6, y0 - 1.3, 9.6, 34.0, H + 2.6, "corner"),
        (0.0, y0 - 3.4, 17.6, 14.0, H + 4.4, "center")]
    for cx, yf, w, d, h, kind in vol:
        faces = R.faces_of(cx, yf + d / 2, z0, w, d, 0)
        for s, (F, span) in faces.items():
            if s == "b":
                B.quad("vwall", [F.p(0, 0), F.p(span, 0), F.p(span, h), F.p(0, h)])
                continue
            ops, fills = [], []
            if kind == "center" and s == "f":
                m = 5
                pw = 2.35
                gap = (span - 2.2 - m * pw) / (m - 1)
                for i in range(m):
                    x = 1.1 + i * (pw + gap)
                    ops.append((x, .05, pw, 4.4, pw / 2))
                    ops.append((x, 6.6, pw, 7.0, pw / 2))
                    horseshoe(B, F, x, .05, pw, 4.4 - pw / 2, ("vstone", "vred"), pw / 2, pw / 2 + .42)
                    horseshoe(B, F, x, 6.6, pw, 7.0 - pw / 2, ("vstone", "vred"), pw / 2, pw / 2 + .5, n=18)
                R.wall(B, F, "vwall", span, h, ops, reveal=.75, rkey="vstone")
                # deep loggia behind the arches, lit from inside
                for z, hh in ((.05, 5.2), (6.55, 8.2)):
                    B.quad("vinner", [F.p(.4, z, -3.25), F.p(span - .4, z, -3.25), F.p(span - .4, z + hh, -3.25), F.p(.4, z + hh, -3.25)])
                    B.quad("vinner", [F.p(.4, z, -.7), F.p(span - .4, z, -.7), F.p(span - .4, z, -3.25), F.p(.4, z, -3.25)])
                    B.quad("vinner", [F.p(.4, z + hh, -.7), F.p(span - .4, z + hh, -.7), F.p(span - .4, z + hh, -3.25), F.p(.4, z + hh, -3.25)])
                    for i in range(m):
                        x = 1.1 + i * (pw + gap)
                        G = R.Face(F.p(0, 0, -3.2), F.u, F.n)
                        R.window_fill(B, rng, G, x + .25, z + .1, pw - .5, hh * .62, reveal=.05, lit=.96, frame="wood_dark", arch=(pw - .5) / 2, muntins=(1, 3), sill=None)
                    for x in (span * .2, span * .5, span * .8):
                        q = F.p(x, z + hh * .72, -1.9)
                        lights.append((q, 150 if z < 1 else 230))
                        B.ball("lamp_glass", .2, q, subdiv=2)
                # slender double columns with capitals in front of the first floor piers
                for i in range(m + 1):
                    xc = 1.1 + i * (pw + gap) - gap / 2 if 0 < i < m else (1.1 - .45 if i == 0 else span - 1.1 + .45)
                    for z, hh in ((6.6, 7.0 - pw / 2), (.05, 4.4 - pw / 2)):
                        for dx in (-.2, .2):
                            q = F.p(xc + dx, z + hh / 2, .16)
                            B.cyl("vstone", .13, hh - .5, q, seg=12)
                        F.box(B, "vstone", xc - .42, z, .84, .3, -.05, .36)
                        F.box(B, "vstone", xc - .44, z + hh - .35, .88, .38, -.05, .38)
                        F.box(B, "snow", xc - .42, z + .3, .84, .06, .02, .36)
                # balcony balustrade
                F.box(B, "vstone", 0, 6.1, span, .32, -.1, .55)
                F.box(B, "snow", 0, 6.42, span, .08, .02, .55)
                for i in range(int(span / .42)):
                    F.box(B, "vstone", .1 + i * .42, 6.55, .2, .85, .28, .44)
                F.box(B, "vstone", 0, 7.4, span, .16, .22, .5)
                F.box(B, "snow", 0, 7.56, span, .11, .2, .52)
            else:
                n = max(1, int(round((span - .8) / 3.8)))
                for i in range(n):
                    xx = (i + .5) * span / n
                    if kind == "body" and s == "f" and (abs(xx - span / 2) < 9.2 or xx < 10.3 or xx > span - 10.3):
                        continue
                    big = kind == "corner" and s == "f"
                    wv = 2.6 if not big else 3.0
                    twin(B, rng, F, xx - wv / 2, 1.3, wv, 2.9, .75, ops, fills)
                    twin(B, rng, F, xx - wv / 2, 6.9, wv, 4.6, .85, ops, fills)
                    horseshoe(B, F, xx - wv / 2, 6.9, wv, 4.6 - .55, ("vstone", "vred"), wv / 2 + .08, wv / 2 + .5, dep=.1, n=17)
                    horseshoe(B, F, xx - wv / 2, 1.3, wv, 2.9 - .75, ("vstone", "vred"), wv / 2 + .08, wv / 2 + .36, dep=.08, n=13)
                    F.box(B, "vstone", xx - wv / 2 - .55, 6.35, wv + 1.1, .22, -.05, .28)
                    F.box(B, "snow", xx - wv / 2 - .55, 6.57, wv + 1.1, .08, 0, .28)
                    F.box(B, "vstone", xx - .1, 6.9, .2, 4.0, -.02, .14)
                    for k in range(3):
                        x3 = xx - 1.35 + k * .95
                        ops.append((x3, 13.6, .72, 1.9, .36))
                        fills.append((x3, 13.6, .72, 1.9, .36, .6))
                R.wall(B, F, "vwall", span, h, ops, reveal=.35, rkey="vstone")
                for x, z, a, b, ar, lit in fills:
                    R.window_fill(B, rng, F, x, z, a, b, reveal=.35, lit=lit, frame="wood_dark", arch=ar, muntins=(0, 2), sill=None)
            F.box(B, "vstone", -.12, 5.35, span + .24, .28, -.1, .2)
            F.box(B, "snow", -.12, 5.63, span + .24, .07, 0, .2)
            F.box(B, "vstone", -.15, 12.9, span + .3, .3, -.1, .22)
            F.box(B, "snow", -.15, 13.2, span + .3, .07, 0, .22)
            for i in range(int(span / .55)):                    # corbel table
                F.box(B, "vstone", i * span / int(span / .55) + .1, h - .95, .24, .5, -.02, .26)
            F.box(B, "vstone", -.35, h - .45, span + .7, .45, -.2, .42)
            F.box(B, "snow", -.35, h, span + .7, .1, -.4, .43)
            crest(B, F, h + .02, span)
            F.box(B, "vbase", -.1, -1.2, span + .2, 2.0, -.1, .14)
        B.box("snow", (w - .8, d - .8, .35), (cx, yf + d / 2, z0 + h + .15))
    # octagonal glass lantern over the hall
    z = z0 + H + 4
    B.cyl("vwall", 7.5, 5.0, (0, y0 + 19, z), seg=8)
    B.cyl("glass_warm", 7.0, 3.4, (0, y0 + 19, z + 4.0), seg=8, r2=3.4)
    B.cyl("snow", 3.6, 1.4, (0, y0 + 19, z + 6.2), seg=8, r2=.5)
    for i in range(8):
        a = math.pi / 8 + i * math.pi / 4
        B.tube("iron", (math.cos(a) * 7, y0 + 19 + math.sin(a) * 7, z + 2.4), (math.cos(a) * 3.5, y0 + 19 + math.sin(a) * 3.5, z + 5.8), .09)
    # entrance steps
    for i in range(6):
        B.box("vbase", (15.5 + i * .7, 1.9 + .36 * i, .16), (0, y0 - 3.4 - .95 - .18 * i, z0 - .02 - .16 * i))
        B.box("snow", (15.3 + i * .7, .3, .05), (0, y0 - 3.4 - 1.76 - .36 * i, z0 + .08 - .16 * i))


def tram(B, x, y):
    L_, W_, H_ = 14.0, 2.4, 3.1
    B.box("tram_red", (L_, W_, 1.15), (x, y, .95))
    B.box("tram_cream", (L_, W_, .3), (x, y, 1.6))
    B.box("tram_cream", (L_, W_ - .04, .42), (x, y, 2.98))
    B.box("tram_dark", (L_ - .4, W_ - .5, .5), (x, y, .35))
    for s in (-1, 1):
        for i in range(9):
            B.box("glass_tram", (1.32, .04, 1.05), (x - L_ / 2 + 1.0 + i * 1.5, y + s * W_ / 2, 2.25))
        for i in range(10):
            B.box("tram_cream", (.17, .07, 1.1), (x - L_ / 2 + .25 + i * 1.5, y + s * W_ / 2, 2.25))
    for s in (-1, 1):
        B.box("glass_tram", (.05, 1.9, 1.15), (x + s * L_ / 2, y, 2.2))
        for yy in (-.8, .8):
            B.cyl("lamp_glass", .12, .06, (x + s * (L_ / 2 + .02), y + yy, 1.05), rot=(0, 90, 0), seg=12)
    B.box("tram_cream", (L_ - .3, W_ - .3, .16), (x, y, 3.22))
    B.box("snow", (L_ - .4, W_ - .35, .16), (x, y, 3.36))
    B.box("iron", (1.6, 1.1, .2), (x, y, 3.5))
    for a, b in (((-.7, 3.5), (.5, 4.5)), ((.5, 4.5), (-.4, 5.6))):
        for yy in (-.4, .4):
            B.tube("iron", (x + a[0], y + yy, a[1]), (x + b[0], y + yy, b[1]), .025)
    B.box("iron", (.08, 1.5, .06), (x - .4, y, 5.62))


def hill_z(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    d = np.maximum(y - 58, 0)
    return .56 * d + 34 * R.sstep(60, 420, d) * (1 + .7 * R.nfbm(x, y, .006, 4, 3)) + 14 * R.nfbm(x, y, .013, 4, 5) * R.sstep(10, 120, d)


def build(cfg=None):
    rng = random.Random(9)
    rs = np.random.RandomState(9)
    col = L.collection("SARAJEVO")
    M = C.Mats(wet=False, lit=True)
    R.base_specs(M)
    R.extra_specs(M)
    R.snow_specs(M)
    M.put("vwall", R.stripe_wall("vwall", "#d2a45c", "#a8592f", period=.96))
    M.add("vstone", "wall", "#cfc0a0", rough=.85, streaks=.5, blot=.35, bump=.5, rise=0)
    M.add("vred", "wall", "#9a4a2c", rough=.85, streaks=.3, bump=.5, rise=0)
    M.add("vbase", "wall", "#8f887a", rough=.88, panel=(1.1, .5), joint_w=.014, vary=.15, streaks=.6, bump=.6, rise=0)
    M.add("vinner", "wall", "#c98f55", rough=.9, streaks=.1, blot=.2, rise=0)
    M.add("quaywall", "wall", "#7d776b", rough=.9, panel=(.8, .38), joint_w=.018, joint=(.35, .34, .32, 1), vary=.3, streaks=.9, blot=.5, bump=.9, rise=0)
    M.add("bridge_s", "wall", "#9d9482", rough=.9, panel=(.6, .3), joint_w=.014, joint=(.35, .33, .3, 1), vary=.2, streaks=.8, bump=.8, rise=0)
    M.add("tram_red", "paint", "#8e1f1c", rough=.35)
    M.add("tram_cream", "paint", "#d9cfb4", rough=.4)
    M.add("tram_dark", "paint", "#15161a", rough=.5)
    warm = (*L.kelvin_rgb(3600), 1.0)
    M.add("glass_tram", "glass", "#2a2a2a", rough=.08, emission=(warm, 3.2), day_curtain=L.hex_lin("#e8dcc0"), cls="emissive")
    # packed snow and slush with wet asphalt showing in the wheel tracks
    mat, nb = L.new_material("iceroad__r")
    P = nb.position()
    S = X.sep_xyz(nb, P)
    n = nb.noise(P, scale=.8, detail=8, roughness=.68).outputs["Fac"]
    st = nb.noise(X.comb_xyz(nb, nb.math("MULTIPLY", S["X"], .06), nb.math("MULTIPLY", S["Y"], 1.6), 0.0), scale=1.0, detail=5).outputs["Fac"]
    k = nb.map_range(nb.math("ADD", nb.math("MULTIPLY", n, .55), nb.math("MULTIPLY", st, .45)), .47, .56, 0, 1, "SMOOTHSTEP")
    a = nb.principled((.02, .022, .026, 1), rough=.12, spec=.6, normal=nb.bump(n, .15, .02))
    b = nb.principled((.62, .66, .73, 1), rough=.6, normal=nb.bump(n, .8, .08))
    nb.output(surface=nb.mix_shader(k, a, b))
    M.put("iceroad", mat, cls="ground")
    M.put("water", R.river_material(deep="#0c1414", shallow="#1c2826", rough=.05, wave=.5, scale=1.3, flow=(1, .02), foam=.25), cls="water")
    M.S['glass_warm']['emission'] = (M.S['glass_warm']['emission'][0], 2.3)
    M.S['glass_warm2']['emission'] = (M.S['glass_warm2']['emission'][0], 1.7)
    B = C.Batch("sa", M, col)
    lights = []

    # river, quays
    L.plane("water", (900, 24), (0, -10, -4.4), col=col, mat=M("water"))
    for y, s in ((0.0, 1), (-20.0, -1)):
        B.box("quaywall", (900, 1.2, 6.0), (0, y + s * .5, -2.6))
        B.box("quaywall", (900, .5, .95), (0, y + s * .35, .5))
        # snow roll on the parapet and a drift along the foot of the wall
        for x in np.arange(-170, 170, 1.7):
            B.ball("snow", 1.0, (x + rs.uniform(-.1, .1), y + s * .35, 1.0), scale=(1.05, .33 + rs.uniform(-.02, .03), .17 + rs.uniform(-.02, .04)), subdiv=2)
        xx, vv = np.meshgrid(np.linspace(-170, 170, 700), np.linspace(0, 1, 16))
        w = 2.0 + 1.3 * R.nfbm(xx, xx * 0, .25, 4, 5 + s)
        yy = y - s * (.2 + vv * w)
        zz = -4.42 + (1 - vv) ** 1.7 * (.85 + .4 * R.nfbm(xx, xx * 0, .3, 3, 9)) + .1 * R.nfbm(xx, yy, 1.4, 4, 4) - vv * .1
        R.grid_mesh("snow", np.stack([xx, yy, zz], -1), M("snow"), col)
    # ground: road, tram bed, pavements
    L.plane("iceroad", (900, 9.0), (0, 5.4, .02), col=col, mat=M("iceroad"))
    for a, b, h in ((.8, 2.6, .14), (8.6, 14.5, .16), (14, 60, .12), (-60, -20.6, .12)):
        xx, yy = np.meshgrid(np.linspace(-170, 170, 560), np.linspace(a, b, max(8, int((b - a) * 4))))
        zz = h + .11 * R.nfbm(xx, yy, .5, 5, 8) + .02
        R.grid_mesh("snow", np.stack([xx, yy, zz], -1), M("snow"), col)
    for yy in (3.9, 5.35, 6.7, 8.15):
        B.box("iron", (340, .07, .05), (0, yy, .035))
    vijecnica(B, rng, lights)
    tram(B, 34.0, 7.4)

    # Seher-Cehaja bridge upstream (right side of the city hall)
    bx = 40.0
    for i in range(4):
        yc_ = -17.4 + i * 4.95
        for k in range(12):
            a0, a1 = math.pi * k / 12, math.pi * (k + 1) / 12
            r = 1.95
            p, q = yc_ - r * math.cos(a0), yc_ - r * math.cos(a1)
            zp, zq = -3.9 + r * 1.15 * math.sin(a0), -3.9 + r * 1.15 * math.sin(a1)
            B.hexa("bridge_s", [(bx - 2.6, p, zp), (bx + 2.6, p, zp), (bx + 2.6, q, zq), (bx - 2.6, q, zq)],
                   [(bx - 2.6, p, .1), (bx + 2.6, p, .1), (bx + 2.6, q, .1), (bx - 2.6, q, .1)])
        B.box("bridge_s", (5.2, 1.05, 5.4), (bx, yc_ - 2.475, -2.6))
        B.cyl("bridge_s", .55, 3.6, (bx - 2.9, yc_ - 2.475, -3.4), seg=8)
    for sx in (-2.45, 2.45):
        B.box("bridge_s", (.35, 21, .9), (bx + sx, -10, .5))
        for yy in np.arange(-20, 0.5, 1.5):
            B.ball("snow", 1.0, (bx + sx, yy, .97), scale=(.27, .95, .16), subdiv=2)
    B.box("snow", (4.6, 21, .14), (bx, -10, .14))

    # neighbours along the quay: Austro-Hungarian blocks
    for x0, sgn in ((-37, -1), (52, 1)):
        x = x0
        while abs(x) < 165:
            w = rs.uniform(13, 19)
            cx = x + sgn * w / 2
            fl = rng.choice((3, 3, 4))
            R.rhouse(B, rng, cx, FY + 7.5 + rs.uniform(0, .5), .15, w - .3, 13, floors=fl, fh=3.7, wallk=rng.choice(("plaster_ochre", "plaster_rose", "plaster_grey", "plaster_white", "plaster_blue")),
                     roof="tile_old", roof_h=3.6, sides="f" + ("r" if sgn < 0 else "l"), lit=.5, bay=2.7, ww=1.15, wh=2.1, over=.45, snow=.26, base="vbase", base_h=1.0, frame="white_paint", chim=2)
            x += sgn * w
    for i in range(24):                                  # near bank roofs, right behind camera height
        pass
    # mahala on the hill
    xx, yy = np.meshgrid(np.linspace(-420, 460, 260), np.linspace(50, 720, 200))
    R.grid_mesh("hillsnow", np.stack([xx, yy, hill_z(xx, yy)], -1), M("snow"), col)
    placed = []
    n = 0
    for _ in range(5200):
        y = 62 + 400 * rs.uniform() ** 1.5
        x = rs.uniform(-60 - y * .55, 90 + y * .7)
        if n > 330 or any((x - a) ** 2 + (y - b) ** 2 < 11.5 ** 2 for a, b in placed):
            continue
        placed.append((x, y))
        n += 1
        w, d = rs.uniform(8, 11.5), rs.uniform(7.5, 9.5)
        R.rhouse(B, rng, x, y, float(hill_z(x, y - d / 2)) - .5, w, d, floors=rng.choice((2, 2, 3)), yaw=rs.uniform(-25, 25), wallk=rng.choice(("plaster_white", "plaster_white", "plaster_ochre", "plaster_grey")),
                 roof="tile_old", sides="f", lit=.42, snow=.24, over=.6, base="stone_rough", door=False, chim=1)
    for mx, my, h in ((-48, 118, 24), (74, 150, 25), (-120, 210, 24), (20, 236, 26), (128, 98, 23)):
        z = float(hill_z(mx, my)) - .5
        C.minaret(B, mx, my, z, h=h, r=.85, seg=16, wall="plaster_white", lit=True)
        B.box("plaster_white", (8, 8, 6), (mx + 6.5, my, z + 3))
        R.hip_roof(B, "tile_old", mx + 6.5, my, z + 6, 8, 8, 3.4, snow=.25)
        lights.append(((mx, my - 3.0, z + h * .72), 420))

    # trees: bare limes on both quays, dark conifers on the hill
    bare = [R.broad_tree(f"bare{i}", M, 70 + i, h=8.5, bare=True, bark="bark_r", maxl=5, cfg=dict(kids=(8, 6, 5, 4, 3), segs=(6, 5, 4, 3, 3, 2))) for i in range(3)]
    for i, x in enumerate(np.arange(-150, 160, 10.5)):
        if -24 < x < 24:
            continue
        R.place(bare[i % 3], col, (x + rs.uniform(-.6, .6), 1.75, .1), rs.uniform(0, 6), rs.uniform(.85, 1.1))
    for i, x in enumerate(np.arange(-150, 160, 11.0)):
        if -40 < x < -20:
            continue
        R.place(bare[(i + 1) % 3], col, (x, -23.6, .1), rs.uniform(0, 6), rs.uniform(.85, 1.1))
    con = [R.conifer(f"con{i}", M, i, h=14, whorls=20, twigs=9, w=.32) for i in range(2)]
    pts = R.scatter_xy(rs, -400, 440, 64, 700, 4200, 6.0, density=lambda x, y: np.clip(.25 + 1.4 * R.nfbm(x, y, .012, 3, 60) + R.sstep(260, 460, y), 0, 1))
    for x, y in pts:
        if y < 460 and any((x - a) ** 2 + (y - b) ** 2 < 60 for a, b in placed):
            continue
        q = con if rs.uniform() < .55 or y > 330 else bare
        R.place(q[rs.randint(len(q))], col, (x, y, float(hill_z(x, y)) - .3), rs.uniform(0, 6), rs.uniform(.7, 1.25))
    # quay furniture
    posts = []
    for x in np.arange(-144, 150, 16.0):
        posts.append(C.lamp_post(B, float(x) + 3.2, 2.35, .1, h=4.6))
        posts.append(C.lamp_post(B, float(x) - 4.5, -22.3, .1, h=4.6))
    for (x, y, z) in posts:
        B.ball("snow", .27, (x, y, z + .5), scale=(1, 1, .5), subdiv=2)
    for x in (-14.0, -7.5, 9.0, 15.0):
        posts.append(C.lamp_post(B, x, 8.9, .15, h=4.2))
        B.ball("snow", .27, (x, 8.9, 4.85), scale=(1, 1, .5), subdiv=2)
    for x in (-66, -45, -30, -13, 12, 33):
        for k in range(4):
            B.box("wood_mid", (1.9, .1, .05), (x, 9.6 + k * .13, .62))
        for k in range(3):
            B.box("wood_mid", (1.9, .04, .1), (x, 10.12, .78 + k * .14))
        B.box("snow", (1.86, .5, .12), (x, 9.8, .7))
        for sx in (-.8, .8):
            B.box("iron", (.06, .5, .6), (x + sx, 9.85, .4))
    for y in (4.6, 7.4):
        B.wire("black", (-160, y, 6.0), (160, y, 6.0), sag=.2, r=.011, n=20)
    for x in np.arange(-150, 151, 25.0):
        B.cyl("iron", .09, 7.0, (float(x), 9.2, 3.5), seg=8)
        B.tube("iron", (float(x), 9.2, 6.7), (float(x), 4.4, 6.35), .03)
    B.flush()
    R.snowify(amount=.96)

    # light
    sun = R.phys_sky(elev=-1.5, rot=250, strength=.5, aerosol=2.0,
                     clouds=dict(cover=.98, lit="#44587c", near="#6c7391", dark="#33435f", scale=1.0, seed=4.0, f=.5, rim=1.0, soft=.3, opacity=1.0),
                     fog=("#54688c", .22, .85), light=1.25)
    warm = L.kelvin_rgb(2650)
    for (x, y, z) in posts:
        if abs(x) < 110:
            L.add_light("POINT", "lamp", (x, y, z - .35), 190, color=warm, size=.18, col=col)
    for (p, e) in lights:
        L.add_light("POINT", "hall", tuple(p), e, color=L.kelvin_rgb(2750), size=.3, col=col)
    from mathutils import Vector
    for x in (-20, -10, 0, 10, 20):                     # architectural floods on the facade
        ob = L.add_light("SPOT", "flood", (x, 8.4, .7), 1500, color=(1.0, .66, .36), spot_deg=95, blend=.9, size=.35, col=col)
        ob.rotation_euler = (Vector((x * .9, FY - .5, 14.0)) - ob.location).to_track_quat("-Z", "Y").to_euler()
    cam = L.add_camera(SHOTS["wide"]["loc"], look_at=SHOTS["wide"]["look"], lens=25)
    cam.data.clip_end = 5000
    return dict(camera=cam, M=M, exposure=0.7, look="base", sun=(0, 1, .2), water_z=-4.4, stats=X.scene_stats())
