"""
Ankara · from the castle hill over the city, a windy sunset (procedural, PRO_REAL city film).

Camera stands on the citadel hill (z ~ 60) and looks +Y over the old houses to the modern
city, the big mosque and the tower on the far hill. The low sun is in frame.
"""
import math
import random

import bpy
from mathutils import Vector

import citylib as C
import pro_real_ext as X
import pro_real_lib as L

DEFAULTS = dict(seed=31)
ATAKULE = (60.0, 760.0)
MOSQUE = (120.0, 430.0)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def hill(y):
    """Height of the citadel hill along the lane (x ~ 0)."""
    return 60.0 - 20.0 * smooth((y - 6.0) / 70.0) - 32.0 * smooth((y - 62.0) / 95.0)


def gz(x, y):
    far = 48 * math.exp(-((x - 60) ** 2 / 210 ** 2 + (y - 760) ** 2 / 150 ** 2))
    far += 34 * math.exp(-((x - 330) ** 2 / 260 ** 2 + (y - 900) ** 2 / 220 ** 2))
    far += 26 * math.exp(-((x + 380) ** 2 / 240 ** 2 + (y - 620) ** 2 / 200 ** 2))
    far += 70 * smooth((y - 950) / 500)
    roll = C.fbm(x, y, 0.0, 0.004, 3) * 7
    side = smooth(1 - (abs(x) - 45.0) / 110.0)
    h = (hill(y) - 8.0) * side if y < 170 else 0.0
    k = smooth((y - 110.0) / 60.0)
    return 8.0 + h + (far + roll) * k + C.fbm(x, y, 2.0, 0.05, 3) * 0.5 * smooth(abs(x - 2.0) / 6.0)


SHOTS = {
    # along the citadel wall: flag, old roofs, the whole city below
    "wall": dict(loc=(-15.0, -15.0, hill(-15) + 9.3), look=(25.0, 400.0, 34.0), lens=24, b=(0.25, 0.1, 3.0)),
    # down the lane between the old houses, washing and bunting in the wind
    "lane": dict(loc=(1.3, 35.0, hill(35) + 1.65), look=(1.9, 90.0, hill(90) + 8.0), lens=21, b=(0.2, 0.0, 3.2)),
    # long lens: tower on the hill, the mosque, the sun
    "skyline": dict(loc=(4.0, -4.0, hill(-4) + 14.0), look=(88.0, 700.0, 52.0), lens=48),
}


def old_house(B, rng, x, y, z0, w, d, yaw, lit, floors=2, bay_side="f"):
    """Old Ankara house: stone base, white plaster, projecting timber bay, red tiles."""
    C.house(B, rng, x, y, z0, w, d, floors=floors, fh=2.8, yaw=yaw, wall="plaster_white",
            roof="tile_roof" if abs(yaw) % 180 < 45 else "tile_roof_x", roof_kind="hip", roof_h=1.7,
            lit=lit, shutters="wood_dark", base="stone_rough", bay=2.0, ww=0.8, wh=1.3)
    B.box("stone_rough", (w + 0.3, d + 0.3, 8.0), (x, y, z0 - 4.0), (0, 0, yaw))
    # the bay (cumba) on the upper floor of the front
    bw = w * 0.5
    ox, oy = C.rot2(rng.uniform(-w * 0.15, w * 0.15), -d / 2 - 0.4, yaw)
    zz = z0 + 2.8 * (floors - 1) + 1.45
    B.box("plaster_white", (bw, 0.85, 2.7), (x + ox, y + oy, zz), (0, 0, yaw))
    B.box("wood_dark", (bw + 0.12, 0.95, 0.12), (x + ox, y + oy, zz - 1.36), (0, 0, yaw))
    B.box("tile_roof", (bw + 0.3, 1.15, 0.12), (x + ox, y + oy, zz + 1.42), (0, 0, yaw))
    for k in (-1, 0, 1):
        wx, wy = C.rot2(k * bw * 0.3, -0.44, yaw)
        key = "glass_warm" if rng.random() < lit else "glass_dark"
        B.box(key, (bw * 0.22, 0.05, 1.4), (x + ox + wx, y + oy + wy, zz + 0.1), (0, 0, yaw))
        B.box("wood_dark", (bw * 0.26, 0.06, 0.07), (x + ox + wx, y + oy + wy, zz + 0.84), (0, 0, yaw))
        B.box("wood_dark", (bw * 0.26, 0.06, 0.07), (x + ox + wx, y + oy + wy, zz - 0.62), (0, 0, yaw))
    for k in (-1, 1):       # timber struts under the bay
        ax, ay = C.rot2(k * bw * 0.42, -0.75, yaw)
        bx, by = C.rot2(k * bw * 0.42, 0.05, yaw)
        B.tube("wood_dark", (x + ox + ax, y + oy + ay, zz - 1.4), (x + ox + bx, y + oy + by, zz - 2.3), 0.06)
    # timber bands
    for zb in (z0 + 2.8 * floors - 0.1, z0 + 2.75):
        B.box("wood_dark", (w + 0.06, d + 0.06, 0.14), (x, y, zb), (0, 0, yaw))


def washing(B, rng, p0, p1, n=7, sag=0.35):
    a, b = Vector(p0), Vector(p1)
    B.wire("black", a, b, sag=sag, r=0.006, n=10)
    d = (b - a)
    L_ = d.length
    d = d.normalized()
    for i in range(n):
        t = (i + 0.6) / (n + 0.2)
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        w = rng.uniform(0.35, 0.8)
        h = rng.uniform(0.5, 1.0)
        lean = rng.uniform(0.1, 0.35)          # already blown sideways
        nx, ny = -d.y, d.x
        key = rng.choice(("cloth_cream", "cloth_cream", "cloth_red", "cloth_blue", "cloth_teal", "cloth_stripe"))
        B.quad(key, [tuple(p - d * w / 2), tuple(p + d * w / 2),
                     (p.x + d.x * w / 2 + nx * lean, p.y + d.y * w / 2 + ny * lean, p.z - h),
                     (p.x - d.x * w / 2 + nx * lean, p.y - d.y * w / 2 + ny * lean, p.z - h)])


def build_citadel(B, rng):
    """Wall with merlons along the left of the lane and a tower with the flag."""
    pts = [(-15.5, -34.0), (-14.5, -8.0), (-14.0, 10.0), (-14.5, 27.0)]
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 2.1))
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        for i in range(n):
            t = (i + 0.5) / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            zt = hill(y) + 7.5
            seg = math.hypot(x1 - x0, y1 - y0) / n + 0.05
            B.box("stone_rough" if i % 3 else "limestone_dark", (seg, 2.2, 22.0), (x, y, zt - 11.0), (0, 0, yaw))
            B.box("limestone_dark", (seg, 2.5, 0.25), (x, y, zt + 0.1), (0, 0, yaw))
            if i % 2 == 0:
                ox, oy = C.rot2(0, -0.8, yaw)
                B.box("stone_rough", (seg * 0.62, 0.6, 1.25), (x + ox, y + oy, zt + 0.85), (0, 0, yaw))
    tx, ty = -17.5, 33.0
    zt = hill(ty) + 13.5
    B.cyl("stone_rough", 4.6, 30.0, (tx, ty, zt - 15.0), seg=8, rot=(0, 0, 22.5))
    B.cyl("limestone_dark", 4.9, 0.4, (tx, ty, zt + 0.1), seg=8, rot=(0, 0, 22.5))
    for k in range(8):
        a = math.radians(22.5 + k * 45)
        B.box("stone_rough", (1.7, 0.6, 1.3), (tx + math.cos(a) * 4.25, ty + math.sin(a) * 4.25, zt + 0.9),
              (0, 0, math.degrees(a) + 90))
    for zz in (zt - 5.0, zt - 11.0):
        B.box("glass_dark", (0.5, 0.2, 1.4), (tx + 0.6, ty - 4.3, zz))
    C.flag(B, tx, ty, zt + 0.2, h=8.5, w=3.4, fh=2.1, yaw=18, cloth="cloth_red", wave=0.3, n=10)
    return (tx, ty, zt)


def build_old_town(B, rng, lit):
    """Houses stepping down both sides of the lane + the things the wind plays with."""
    posts = []
    rows = [(8.2, 3.0, 9.0, 7.0), (8.8, 14.5, 9.5, 7.5), (8.0, 27.0, 8.5, 7.0), (9.0, 39.5, 10.0, 8.0),
            (8.4, 53.0, 9.0, 7.5), (9.2, 67.0, 10.0, 8.0), (8.6, 81.0, 9.0, 7.5), (9.5, 96.0, 10.0, 8.5)]
    for i, (x, y, w, d) in enumerate(rows):
        z0 = hill(y + w / 2) - 0.2
        old_house(B, rng, x, y, z0, w, d, 90, lit, floors=2 if i % 3 else 3)
        posts.append((x - d / 2 - 0.5, y, z0 + 5.2))
    for i, (y, w) in enumerate(((44.0, 9.0), (57.0, 8.5), (71.0, 9.5), (86.0, 9.0), (101.0, 10.0))):
        z0 = hill(y + w / 2) - 0.2
        old_house(B, rng, -5.4, y, z0, w, 7.0, -90, lit, floors=2)
        posts.append((-5.4 + 4.0, y, z0 + 5.0))
    # second rows behind, lower on the slope
    for side in (-1, 1):
        for row in range(2):
            y = 6.0 if side > 0 else 40.0
            while y < 125:
                w = rng.uniform(8, 11)
                x = side * (20.0 + row * 12.0 + rng.uniform(-1, 1)) + (0 if side > 0 else -4)
                z0 = gz(x, y + w / 2) - 0.3
                old_house(B, rng, x, y, z0, w, rng.uniform(7, 9), 90 * side + rng.uniform(-12, 12), lit,
                          floors=rng.choice((2, 2, 3)))
                if rng.random() < 0.6:
                    C.poplar(B, rng, x + side * 7.0, y + rng.uniform(-3, 3), gz(x + side * 7, y) - 0.3,
                             h=rng.uniform(11, 16), leaf="foliage_autumn" if rng.random() < 0.5 else "foliage")
                y += w + rng.uniform(2.5, 6)
    # the lane itself
    for i in range(60):
        y = -32.0 + i * 2.5
        B.box("cobble", (9.0, 2.6, 0.5), (1.4, y, hill(y) - 0.25), (math.degrees(math.atan2(hill(y + 1.25) - hill(y - 1.25), 2.5)), 0, 0))
    # washing lines, bunting, lanterns across the lane
    rr = random.Random(5)
    for y, kind in ((20.0, "wash"), (30.0, "bunt"), (42.0, "wash"), (50.0, "bunt"), (61.0, "wash"),
                    (73.0, "bunt"), (88.0, "wash")):
        za = hill(y) + rr.uniform(5.0, 6.3)
        p0, p1 = (-1.9, y, za), (5.3, y + rr.uniform(-1.5, 1.5), za + rr.uniform(-0.4, 0.4))
        if kind == "wash":
            washing(B, rr, p0, p1, n=rr.randint(5, 8))
        else:
            C.bunting(B, rr, p0, p1, n=15, sag=0.55, cloths=("cloth_red", "cloth_cream", "cloth_teal"))
    lamps = []
    for y in (9.0, 34.0, 58.0, 84.0):
        lamps.append(C.lamp_post(B, 4.9, y, hill(y), h=3.6, arm=-0.7))
    # poplars and a plane tree by the wall
    for (x, y, h) in ((-9.5, 17.0, 13.0), (-9.0, 36.0, 12.0), (14.5, 21.0, 16.0), (15.0, 47.0, 14.0),
                      (-11.0, 52.0, 15.0)):
        C.poplar(B, rng, x, y, hill(y) - 0.3, h=h, leaf="foliage_autumn" if int(y) % 2 else "foliage")
    # a shop with a loose awning and a sign on the first house
    C.awning(B, 8.2 - 3.52, 3.0, hill(7.5) + 2.75, 5.0, 1.7, yaw=90, cloth="cloth_stripe", drop=0.5)
    return lamps


def build_city(B, rng, lit):
    walls = ["concrete", "plaster_grey", "plaster_white", "plaster_ochre", "plaster_rose", "plaster_blue"]
    n = 0
    for iy in range(46):
        y = 150.0 + iy * 16.0 * (1 + iy * 0.012)
        if y > 1050:
            break
        step = 24.0 + iy * 0.9
        x = -520.0 - (iy % 2) * step / 2
        while x < 540:
            x += step * rng.uniform(0.75, 1.3)
            if abs(x) < 38 and y < 190:
                continue
            if math.hypot(x - MOSQUE[0], y - MOSQUE[1]) < 55 or math.hypot(x - ATAKULE[0], y - ATAKULE[1]) < 34:
                continue
            if rng.random() < 0.13:
                if rng.random() < 0.6 and y < 600:
                    C.poplar(B, rng, x, y, gz(x, y) - 0.5, h=rng.uniform(12, 19),
                             leaf="foliage_autumn" if rng.random() < 0.4 else "foliage_dark")
                continue
            w, d = rng.uniform(11, 21), rng.uniform(10, 16)
            h = rng.choice((9, 12, 15, 15, 18, 21, 24)) * (1.0 + 0.5 * smooth((y - 500) / 300) * rng.random())
            if rng.random() < 0.035 and y > 420:
                h = rng.uniform(55, 105)        # office towers
                w, d = rng.uniform(16, 24), rng.uniform(16, 22)
            z0 = gz(x, y) - 1.5
            wall = rng.choice(walls)
            if y < 520:
                C.skyline_block(B, rng, x, y, z0, w, d, h + 1.5, wall=wall, lit=lit,
                                cell=(2.6, 3.0) if h < 40 else (3.2, 3.4))
            else:
                B.box(wall, (w, d, h + 1.5), (x, y, z0 + (h + 1.5) / 2))
                for k in range(int(h / 6)):          # a few lit bands read as windows far away
                    if rng.random() < lit * 1.4:
                        B.box("glass_warm", (w * rng.uniform(0.2, 0.7), 0.1, 1.2),
                              (x + rng.uniform(-w * 0.15, w * 0.15), y - d / 2 - 0.05, z0 + 4 + k * 6))
            if h < 30 and rng.random() < 0.4:
                C.roof_hip(B, "tile_roof", x, y, z0 + h + 1.5, w, d, 2.2, over=0.3)
            n += 1
    return n


def build_mosque(B, lit):
    x, y = MOSQUE
    z0 = gz(x, y) - 1.0
    B.box("limestone", (46.0, 46.0, 20.0), (x, y, z0 + 10.0))
    C.dome(B, "lead", x, y, z0 + 24.0, 15.0, drum="limestone", drum_h=4.0, sub=3)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        C.dome(B, "lead", x + dx * 17.0, y + dy * 17.0, z0 + 20.0, 8.5, finial=None, squash=0.7)
    for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        C.dome(B, "lead", x + dx * 18.0, y + dy * 18.0, z0 + 20.0, 4.5, finial=None)
        C.minaret(B, x + dx * 27.0, y + dy * 27.0, z0, h=78.0, r=2.4, balconies=3, seg=12, lit=lit)
    for k in range(-3, 4):
        B.box("glass_warm" if lit else "glass_dark", (2.2, 0.2, 7.0), (x + k * 5.6, y - 23.05, z0 + 9.0))


def build_atakule(B):
    x, y = ATAKULE
    z0 = gz(x, y) - 1.0
    B.cyl("concrete", 5.2, 96.0, (x, y, z0 + 48.0), seg=16, r2=4.2)
    B.cyl("concrete", 9.0, 5.0, (x, y, z0 + 2.5), seg=16, r2=6.0)
    zp = z0 + 96.0
    B.cyl("concrete", 4.6, 5.0, (x, y, zp + 2.5), seg=20, r2=16.5)
    B.cyl("glass_warm2", 17.2, 4.2, (x, y, zp + 7.1), seg=28)
    B.cyl("concrete", 17.8, 0.7, (x, y, zp + 5.0), seg=28)
    B.cyl("concrete", 18.2, 0.8, (x, y, zp + 9.5), seg=28)
    B.cyl("glass_warm", 14.5, 3.6, (x, y, zp + 11.7), seg=28)
    B.cyl("lead", 15.0, 4.5, (x, y, zp + 15.7), seg=28, r2=4.0)
    B.cyl("concrete", 1.4, 18.0, (x, y, zp + 27.0), seg=8, r2=0.4)
    B.ball("neon_pink", 0.9, (x, y, zp + 36.4), subdiv=1)
    return zp


def build(cfg=None):
    cfg = {**DEFAULTS, **(cfg or {})}
    rng = random.Random(cfg["seed"])
    col = L.collection("ANKARA")
    M = C.Mats(wet=False, lit=True)
    C.base_specs(M, warm_k=2800, gain=0.6)
    M.add("steppe", "foliage", "#8a7a52", rough=0.95, leaf_scale=0.6, bump=0.2, cls="ground")
    B = C.Batch("ankara", M, col)

    C.terrain_patch("ground", M, "steppe", -640.0, 640.0, -60.0, 1500.0, gz, nx=128, ny=156, col=col)
    build_citadel(B, rng)
    lamps = build_old_town(B, rng, 0.35)
    build_city(B, rng, 0.22)
    build_mosque(B, True)
    build_atakule(B)
    B.flush()
    C.sign_text("sign_shop", "ÇAY · KAHVE", 0.34, (8.2 - 3.56, 3.0, hill(7.5) + 3.3), face="-x",
                mat=M("ink_dark"), col=col)

    sun = (0.245, 0.965, 0.1)
    C.sky("windy", sun, seed=9.0, cloud_scale=0.75, coverage=0.56, fill=(0.9, "#a8bce0"))
    warm = L.kelvin_rgb(2700)
    for (lx, ly, lz) in lamps:
        L.add_light("POINT", "lamp", (lx, ly, lz), 220, color=warm, size=0.2, col=col)
    cam = L.add_camera(SHOTS["wall"]["loc"], look_at=SHOTS["wall"]["look"], lens=SHOTS["wall"]["lens"])
    cam.data.clip_end = 5000
    return dict(camera=cam, M=M, exposure=0.35, look="punchy", sun=sun, stats=X.scene_stats())
