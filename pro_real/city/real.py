"""
Aethera city films · realism layer (procedural, no downloaded assets).

On top of citylib: branching trees with real leaves / needles, facades with recessed windows,
oriented roof tiles, physically based sky, snow that settles on whatever faces up, rock cliffs,
rivers with real wave shapes, forests by instancing.
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import citylib as C
import pro_real_ext as X
import pro_real_lib as L

hex_lin = L.hex_lin
C.CLS["fall"] = 9


# ------------------------------------------------------------------ mesh from arrays
def mesh_np(name, V, F, mats, midx=None, smooth=False):
    """V (n,3), F list of int arrays (k,3)/(k,4)."""
    me = bpy.data.meshes.new(name)
    V = np.asarray(V, np.float32)
    F = [np.asarray(f, np.int32) for f in F if len(f)]
    loops = np.concatenate([f.ravel() for f in F])
    tot = np.concatenate([np.full(len(f), f.shape[1], np.int32) for f in F])
    start = np.concatenate([[0], np.cumsum(tot)[:-1]]).astype(np.int32)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(tot))
    me.polygons.foreach_set("loop_start", start)
    for m in mats:
        me.materials.append(m)
    if midx is not None:
        me.polygons.foreach_set("material_index", np.asarray(midx, np.int32))
    if smooth is not False:
        s = np.ones(len(tot), bool) if smooth is True else np.asarray(smooth, bool)
        me.polygons.foreach_set("use_smooth", s)
    me.update(calc_edges=True)
    return me


def grid_mesh(name, P, mat, col, smooth=True):
    """P (ny, nx, 3) -> smooth surface object."""
    ny, nx = P.shape[:2]
    i = np.arange((ny - 1) * nx).reshape(ny - 1, nx)[:, :-1].ravel()
    F = np.stack([i, i + 1, i + nx + 1, i + nx], 1)
    ob = bpy.data.objects.new(name, mesh_np(name, P.reshape(-1, 3), [F], [mat], smooth=smooth))
    L.link(ob, col)
    X.STATS["parts"] += 1
    return ob


def place(me, col, loc, rot=0.0, s=1.0, tilt=(0, 0)):
    ob = bpy.data.objects.new(me.name, me)
    ob.location = loc
    ob.rotation_euler = (tilt[0], tilt[1], rot)
    ob.scale = (s, s, s) if isinstance(s, (int, float)) else s
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


# ------------------------------------------------------------------ numpy value noise
def vnoise(x, y, seed=0):
    x, y = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(y, np.float64))
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)

    def h(a, b):
        n = (a * 374761393 + b * 668265263 + seed * 974711) & 0x7fffffff
        n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff
        return ((n ^ (n >> 16)) & 0xffff) / 65535.0
    a, b, c, d = h(xi, yi), h(xi + 1, yi), h(xi, yi + 1), h(xi + 1, yi + 1)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def nfbm(x, y, scale=1.0, octaves=5, seed=0, gain=0.5, ridged=False):
    x, y = np.asarray(x, np.float64) * scale, np.asarray(y, np.float64) * scale
    s, a, tot = 0.0, 1.0, 0.0
    ca, sa = math.cos(0.6), math.sin(0.6)
    for o in range(octaves):
        n = vnoise(x, y, seed + o * 17)
        s = s + a * ((1 - np.abs(2 * n - 1)) if ridged else (2 * n - 1))
        tot += a
        a *= gain
        x, y = (x * ca - y * sa) * 2.03 + 11.3, (x * sa + y * ca) * 2.03 + 5.7
    return s / tot


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ trees
class _Buf:
    def __init__(self):
        self.V, self.F, self.M, self.S, self.n = [], [], [], [], 0

    def add(self, V, F, m, smooth):
        self.V.append(V)
        self.F.append(F + self.n)
        self.M.append(np.full(len(F), m, np.int32))
        self.S.append(np.full(len(F), smooth, bool))
        self.n += len(V)

    def mesh(self, name, mats):
        # keep quads only (all parts are quads)
        return mesh_np(name, np.concatenate(self.V), [np.concatenate(self.F)], mats,
                       np.concatenate(self.M), np.concatenate(self.S))


def _tubes(buf, segs, k, m):
    """segs: list of (p0, p1, r0, r1)."""
    if not segs:
        return
    p0 = np.array([s[0] for s in segs], np.float64)
    p1 = np.array([s[1] for s in segs], np.float64)
    r0 = np.array([s[2] for s in segs])[:, None, None]
    r1 = np.array([s[3] for s in segs])[:, None, None]
    d = p1 - p0
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    ref = np.where(np.abs(d[:, 2:3]) > 0.9, np.array([[1.0, 0, 0]]), np.array([[0, 0, 1.0]]))
    u = np.cross(d, ref)
    u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9
    v = np.cross(d, u)
    a = np.arange(k) * 2 * np.pi / k
    ring = u[:, None] * np.cos(a)[None, :, None] + v[:, None] * np.sin(a)[None, :, None]
    V = np.concatenate([p0[:, None] + ring * r0, p1[:, None] + ring * r1], 1).reshape(-1, 3)
    base = (np.arange(len(segs)) * 2 * k)[:, None]
    i = np.arange(k)[None]
    j = (i + 1) % k
    F = np.stack([base + i, base + j, base + j + k, base + i + k], -1).reshape(-1, 4)
    buf.add(V, F, m, True)


def _leaves(buf, P, size, rs, m, up=0.3, aspect=0.55, N=None):
    n = len(P)
    nrm = rs.normal(size=(n, 3)) if N is None else N + rs.normal(size=(n, 3)) * 0.5
    nrm[:, 2] = np.abs(nrm[:, 2]) + up
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    t = np.cross(nrm, rs.normal(size=(n, 3)))
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    b = np.cross(nrm, t)
    s = (size * rs.uniform(0.65, 1.3, n))[:, None]
    fold = nrm * s * 0.12
    V = np.stack([P - t * s, P + b * s * aspect - fold, P + t * s, P - b * s * aspect - fold], 1)
    F = np.arange(n * 4).reshape(-1, 4)
    buf.add(V.reshape(-1, 3), F, m, False)


def _grow(rng, segs, tips, p, d, length, r, lvl, maxl, cfg):
    n = cfg["segs"][min(lvl, len(cfg["segs"]) - 1)]
    sl = length / n
    pts = [(p, r)]
    for i in range(n):
        j = cfg["jit"] * (1 + 0.4 * lvl)
        d = (d + Vector((rng.gauss(0, j), rng.gauss(0, j), rng.gauss(0, j) + cfg["up"][min(lvl, len(cfg["up"]) - 1)]))).normalized()
        q = p + d * sl
        r1 = r * (1 - (0.55 if lvl else 0.42) / n)
        segs[min(lvl, 2)].append((tuple(p), tuple(q), r, r1))
        p, r = q, r1
        pts.append((p, r))
        if lvl >= maxl - 1:
            tips.append((tuple(p), tuple(d)))
    if lvl >= maxl:
        return
    nc = cfg["kids"][min(lvl, len(cfg["kids"]) - 1)]
    for c in range(nc):
        t = cfg["start"][min(lvl, len(cfg["start"]) - 1)]
        t = t + (1 - t) * (c + rng.random()) / nc
        i = min(n - 1, int(t * n))
        q, rr = pts[i][0].lerp(pts[i + 1][0], t * n - i), pts[i + 1][1]
        ax = d.orthogonal().normalized()
        ax.rotate(Matrix.Rotation(c * 2.4 + rng.uniform(-0.5, 0.5), 3, d))
        ang = math.radians(rng.uniform(*cfg["ang"]))
        nd = (d * math.cos(ang) + ax * math.sin(ang)).normalized()
        _grow(rng, segs, tips, q, nd, length * rng.uniform(*cfg["ratio"]) * (1.15 - 0.45 * t),
              max(rr * 0.62, 0.006), lvl + 1, maxl, cfg)


BROAD = dict(segs=(7, 5, 4, 3, 2), jit=0.09, up=(0.03, 0.05, 0.03, 0.0), kids=(9, 6, 5, 4),
             start=(0.32, 0.25, 0.2, 0.15), ang=(32, 62), ratio=(0.42, 0.62))


def broad_tree(name, M, seed, h=9.0, leaf="leaf_green", bark="bark_r", leaves=22000, size=0.11, bare=False,
               maxl=4, spread=1.0, cfg=None):
    rng = random.Random(seed)
    rs = np.random.RandomState(seed)
    segs, tips = [[], [], []], []
    cf = dict(BROAD, **(cfg or {}))
    _grow(rng, segs, tips, Vector((0, 0, -0.2)), Vector((rng.uniform(-.06, .06), rng.uniform(-.06, .06), 1)).normalized(),
          h * 0.72, h * 0.022, 0, maxl, cf)
    buf = _Buf()
    _tubes(buf, segs[0], 9, 0)
    _tubes(buf, segs[1], 6, 0)
    _tubes(buf, segs[2], 3, 0)
    if not bare:
        T = np.array([t[0] for t in tips])
        P = T[rs.randint(0, len(T), leaves)] + rs.normal(size=(leaves, 3)) * h * 0.028 * spread
        c = T.mean(0)
        _leaves(buf, P, size, rs, 1, N=(P - c) / (np.linalg.norm(P - c, axis=1, keepdims=True) + 1e-6) * 0.7)
    return buf.mesh(name, [M(bark)] + ([] if bare else [M(leaf)]))


def willow_tree(name, M, seed, h=9.0, leaf="leaf_willow", strands=420, per=46):
    rng = random.Random(seed)
    rs = np.random.RandomState(seed)
    segs, tips = [[], [], []], []
    cf = dict(BROAD, up=(0.05, 0.06, 0.0), kids=(8, 6), ang=(30, 58), ratio=(0.5, 0.7))
    _grow(rng, segs, tips, Vector((0, 0, -0.2)), Vector((0.08, 0, 1)).normalized(), h * 0.66, h * 0.03, 0, 2, cf)
    buf = _Buf()
    T = np.array([t[0] for t in tips])
    st, P = [], []
    for i in range(strands):
        p = Vector(T[rs.randint(len(T))]) + Vector(rs.normal(size=3) * 0.25)
        d = Vector((p.x * 0.12 + rs.normal() * 0.35, p.y * 0.12 + rs.normal() * 0.35, 0.25)).normalized()
        ln = min(p.z - 0.6, rs.uniform(0.35, 0.85) * h * 0.75)
        n = 9
        for k in range(n):
            d = (d + Vector((rs.normal() * 0.04, rs.normal() * 0.04, -0.42))).normalized()
            q = p + d * max(ln, 0.4) / n
            st.append((tuple(p), tuple(q), 0.008, 0.007))
            for _ in range(per // n):
                P.append(p.lerp(q, rs.uniform()) + Vector(rs.normal(size=3) * 0.05))
            p = q
    _tubes(buf, segs[0], 9, 0)
    _tubes(buf, segs[1] + segs[2], 5, 0)
    _tubes(buf, st, 3, 0)
    P = np.array([tuple(p) for p in P])
    n = len(P)
    t = np.stack([rs.normal(0, 0.35, n), rs.normal(0, 0.35, n), -np.ones(n)], 1)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    b = np.cross(t, rs.normal(size=(n, 3)))
    b /= np.linalg.norm(b, axis=1, keepdims=True)
    s = rs.uniform(0.05, 0.1, n)[:, None]
    V = np.stack([P, P + t * s + b * s * 0.2, P + t * s * 2, P + t * s - b * s * 0.2], 1).reshape(-1, 3)
    buf.add(V, np.arange(n * 4).reshape(-1, 4), 1, False)
    return buf.mesh(name, [M("bark_r"), M(leaf)])


def conifer(name, M, seed, h=14.0, needles="needle", whorls=26, twigs=16, w=0.2):
    """Spruce: whorls of drooping boughs, each bough a comb of needle strips."""
    rng = random.Random(seed)
    rs = np.random.RandomState(seed)
    buf = _Buf()
    segs = [((0, 0, -0.5 + (h + 0.5) * i / 8), (0, 0, -0.5 + (h + 0.5) * (i + 1) / 8),
             h * 0.016 * (1 - i / 8) + 0.02, h * 0.016 * (1 - (i + 1) / 8) + 0.02) for i in range(8)]
    _tubes(buf, segs, 7, 0)
    bs, Q = [], []
    for k in range(whorls):
        t = (k + rng.random() * 0.6) / whorls
        z = h * (0.1 + 0.88 * t)
        R = h * 0.21 * (1 - t) ** 0.85 * rng.uniform(0.85, 1.12) + 0.12
        nb = max(4, int(8 - 3 * t))
        for b in range(nb):
            a = 2 * math.pi * (b + rng.random() * 0.7) / nb + k * 1.3
            r = R * rng.uniform(0.72, 1.12)
            droop = 0.18 + 0.42 * (1 - t)
            n = 4
            pts = []
            for i in range(n + 1):
                s = i / n
                pts.append(np.array([math.cos(a) * r * s, math.sin(a) * r * s,
                                     z - droop * r * s + 0.32 * r * s * s]))
            for i in range(n):
                bs.append((tuple(pts[i]), tuple(pts[i + 1]), 0.02 * (1 - i / n) + 0.006, 0.02 * (1 - (i + 1) / n) + 0.005))
            m = max(5, int(twigs * (0.35 + 0.65 * r / (h * 0.21))))
            side = np.array([-math.sin(a), math.cos(a), 0])
            fw = np.array([math.cos(a), math.sin(a), 0])
            for i in range(m):
                s = 0.12 + 0.88 * (i + rng.random()) / m
                x = s * n
                j = min(n - 1, int(x))
                p = pts[j] * (1 - x + j) + pts[j + 1] * (x - j)
                ln = r * 0.36 * (1.12 - s * 0.85) * rng.uniform(0.7, 1.2) + 0.08
                for sg in (-1, 1):
                    dr = side * sg * 0.8 + fw * 0.55 + np.array([0, 0, -0.18 + rng.uniform(-.2, .12)])
                    dr /= np.linalg.norm(dr)
                    e = p + dr * ln
                    wv = np.cross(dr, np.array([rng.uniform(-.5, .5), rng.uniform(-.5, .5), 1.0]))
                    wv = wv / np.linalg.norm(wv) * w * 0.5 * (0.6 + 0.6 * r / (h * 0.21))
                    mid = p + dr * ln * 0.45
                    Q.append([p, mid + wv, e, mid - wv])
            tip = pts[-1]
            Q.append([pts[-2], tip * 0.5 + pts[-2] * 0.5 + side * 0.09, tip + fw * 0.12, tip * 0.5 + pts[-2] * 0.5 - side * 0.09])
    _tubes(buf, bs, 3, 0)
    V = np.array(Q).reshape(-1, 3)
    buf.add(V, np.arange(len(V)).reshape(-1, 4), 1, False)
    return buf.mesh(name, [M("bark_r"), M(needles)])


def grass_clump(name, M, seed, n=70, h=0.4, r=0.35, mat="grass_blade"):
    rs = np.random.RandomState(seed)
    a = rs.uniform(0, 6.283, n)
    q = r * np.sqrt(rs.uniform(0, 1, n))
    P = np.stack([np.cos(a) * q, np.sin(a) * q, np.full(n, -0.03)], 1)
    b = rs.uniform(0, 6.283, n)
    s = np.stack([np.cos(b), np.sin(b), np.zeros(n)], 1) * 0.008 * (0.6 + h)
    ln = rs.normal(size=(n, 3)) * np.array([0.35, 0.35, 0]) + np.array([0, 0, 1.0])
    H = (h * rs.uniform(0.5, 1.2, n))[:, None]
    mid = P + ln * H * 0.55
    tip = P + ln * np.array([1.8, 1.8, 1.0]) * H
    V = np.stack([P - s, P + s, mid + s * 0.8, mid - s * 0.8, mid - s * 0.8, mid + s * 0.8, tip + s * 0.1, tip - s * 0.1], 1).reshape(-1, 3)
    buf = _Buf()
    buf.add(V, np.arange(len(V)).reshape(-1, 4), 0, False)
    return buf.mesh(name, [M(mat)])


def rock_mesh(name, M, seed, mat="rock_r"):
    rs = np.random.RandomState(seed)
    cos, faces = C._ico(4)
    V = np.array([tuple(c) for c in cos])
    o = rs.uniform(-50, 50, 3)
    for _ in range(9):               # chop flat facets, then roughen
        n = rs.normal(size=3)
        n /= np.linalg.norm(n)
        d = rs.uniform(0.55, 0.85)
        k = np.maximum(V @ n - d, 0)
        V -= n[None] * k[:, None] * 0.92
    ds = nfbm(V[:, 0] * 2 + o[0] + V[:, 2], V[:, 1] * 2 + o[1] - V[:, 2] * 0.7, 1.3, 5, seed)
    V *= (1 + ds * 0.16)[:, None]
    V *= np.array([rs.uniform(0.9, 1.5), rs.uniform(0.8, 1.2), rs.uniform(0.5, 0.85)])
    return mesh_np(name, V, [np.array(faces)], [M(mat)], smooth=True)


# ------------------------------------------------------------------ materials
def leaf_material(name, c1, c2, c3=None, trans=0.4, rough=0.5):
    mat, nb = L.new_material(name + "__r")
    g = nb.geometry()
    oi = nb.object_info()
    rnd = g.outputs["Random Per Island"]
    col = nb.mix(rnd, hex_lin(c1), hex_lin(c2))
    if c3:
        col = nb.mix(nb.map_range(oi.outputs["Random"], 0.35, 0.9, 0.0, 0.85), col, hex_lin(c3))
    v = nb.map_range(oi.outputs["Random"], 0.0, 1.0, 0.75, 1.2)
    col = nb.hsv(col, v=v)
    p = nb.principled(col, rough=rough, spec=0.35)
    t = nb.new("ShaderNodeBsdfTranslucent")
    nb._feed(t.inputs["Color"], nb.hsv(col, v=1.35, s=1.15))
    nb.output(surface=nb.mix_shader(trans, p, t.outputs[0]))
    return mat


def bark_material(name="bark_r", c="#4d4238", d="#1d1814"):
    mat, nb = L.new_material(name + "__r")
    tc = nb.texcoord().outputs["Object"]
    S = X.sep_xyz(nb, tc)
    n = nb.noise(X.comb_xyz(nb, nb.math("MULTIPLY", S["X"], 9), nb.math("MULTIPLY", S["Y"], 9), S["Z"]), scale=2.2, detail=5, roughness=0.65)
    col = nb.mix(nb.map_range(n.outputs["Fac"], 0.35, 0.68, 0, 1), hex_lin(d), hex_lin(c))
    nb.output(surface=nb.principled(col, rough=0.92, normal=nb.bump(n.outputs["Fac"], 0.8, 0.05)))
    return mat


def tile_material(name, c1="#9a4527", c2="#6e2f1e", moss=0.25, pitch=0.22, row=0.34, flat=False, rough=0.75, wet=0.0):
    """Roof tiles that follow the slope of whatever face they are on."""
    mat, nb = L.new_material(name + "__r")
    g = nb.geometry()
    P, N = g.outputs["Position"], g.outputs["True Normal"]
    t = X.vmath(nb, "NORMALIZE", X.vmath(nb, "CROSS_PRODUCT", N, (0, 0, 1)))
    dn = X.vmath(nb, "CROSS_PRODUCT", t, N)
    u = X.vmath(nb, "DOT_PRODUCT", P, t)
    v = X.vmath(nb, "DOT_PRODUCT", P, dn)
    wob = nb.noise(P, scale=0.35, detail=2).outputs["Fac"]
    v = nb.math("ADD", v, nb.math("MULTIPLY", wob, 0.12))
    vr = nb.math("DIVIDE", v, row)
    iv = nb.math("FLOOR", vr)
    if flat:
        u = nb.math("ADD", u, nb.math("MULTIPLY", nb.math("FRACT", nb.math("MULTIPLY", iv, 0.5)), pitch))
    ur = nb.math("DIVIDE", u, pitch)
    r1, r2 = X.cell_random(nb, nb.math("FLOOR", ur), iv)
    fu, fv = nb.math("FRACT", ur), nb.math("FRACT", vr)
    if flat:
        wave = nb.map_range(nb.math("ABSOLUTE", nb.math("SUBTRACT", fu, 0.5)), 0.42, 0.5, 1.0, 0.0)
    else:
        wave = nb.math("ABSOLUTE", nb.math("SINE", nb.math("MULTIPLY", ur, math.pi)))
    col = nb.mix(r1, hex_lin(c1), hex_lin(c2))
    col = nb.hsv(col, v=nb.map_range(r1, 0, 1, 0.75, 1.25))
    col = nb.mix(nb.map_range(wave, 0.0, 0.45, 0.8, 0.0), col, (0.01, 0.008, 0.007, 1))
    edge = nb.map_range(fv, 0.0, 0.14, 0.75, 0.0)
    col = nb.mix(edge, col, (0.012, 0.01, 0.009, 1))
    dirt = nb.noise(P, scale=0.9, detail=6, roughness=0.65).outputs["Fac"]
    col = nb.mix(nb.map_range(dirt, 0.45, 0.72, 0, 0.6), col, hex_lin("#2b2622"))
    if moss:
        mn = nb.noise(P, scale=2.6, detail=5, roughness=0.7).outputs["Fac"]
        col = nb.mix(nb.map_range(mn, 0.56, 0.68, 0, moss * 2.4), col, hex_lin("#4a5228"))
    hh = nb.math("ADD", nb.math("MULTIPLY", wave, 0.6), nb.math("ADD", nb.math("MULTIPLY", fv, 0.55), nb.math("MULTIPLY", r1, 0.18)))
    nb.output(surface=nb.principled(col, rough=max(0.12, rough - wet * 0.5), normal=nb.bump(hh, 0.9, 0.06), spec=0.4 + 0.3 * wet))
    return mat


def cliff_material(name="rock_r", color="#a59b88", dark="#5c5348", moss=0.5, wet=0.0, moss_col="#3f4a22", strata=1.6, cracks=0.5):
    mat, nb = L.new_material(name + "__r")
    g = nb.geometry()
    P = g.outputs["Position"]
    N = X.sep_xyz(nb, g.outputs["Normal"])
    S = X.sep_xyz(nb, P)
    st = X.comb_xyz(nb, nb.math("MULTIPLY", S["X"], 0.35), nb.math("MULTIPLY", S["Y"], 0.35), nb.math("MULTIPLY", S["Z"], strata))
    n1 = nb.noise(st, scale=0.6, detail=9, roughness=0.65, distortion=0.6).outputs["Fac"]
    n2 = nb.noise(P, scale=3.5, detail=8, roughness=0.65).outputs["Fac"]
    warp = X.vmath(nb, "ADD", st, X.vmath(nb, "SCALE", nb.noise(P, scale=0.8, detail=5).outputs["Color"], scale=1.6))
    vor = nb.voronoi(warp, scale=0.8, feature="DISTANCE_TO_EDGE").outputs["Distance"]
    col = nb.mix(nb.map_range(n1, 0.32, 0.68, 0, 1), hex_lin(dark), hex_lin(color))
    col = nb.hsv(col, v=nb.map_range(n2, 0.3, 0.7, 0.65, 1.25))
    col = nb.mix(nb.map_range(vor, 0.0, 0.03, cracks, 0.0), col, hex_lin("#1c1916"))
    mm = nb.math("MULTIPLY", nb.map_range(N["Z"], 0.25, 0.8, 0.0, 1.0), nb.map_range(n2, 0.4, 0.58, 0.0, 1.0))
    col = nb.mix(nb.math("MULTIPLY", mm, moss), col, hex_lin(moss_col))
    h = nb.math("ADD", n1, nb.math("ADD", nb.math("MULTIPLY", n2, 0.5), nb.map_range(vor, 0, 0.05, -0.35 * cracks, 0)))
    nb.output(surface=nb.principled(col, rough=0.9 - 0.55 * wet, normal=nb.bump(h, 0.85, 0.3), spec=0.35 + 0.4 * wet))
    return mat


def ground_material(name, c1, c2, c3, scale=0.25, rough=0.95, cls_scale=8.0):
    """Meadow / forest floor / gravel: three tones, two noise sizes."""
    mat, nb = L.new_material(name + "__r")
    P = nb.position()
    a = nb.noise(P, scale=scale, detail=7, roughness=0.65).outputs["Fac"]
    b = nb.noise(P, scale=cls_scale, detail=5, roughness=0.7).outputs["Fac"]
    col = nb.mix(nb.map_range(a, 0.35, 0.65, 0, 1), hex_lin(c1), hex_lin(c2))
    col = nb.mix(nb.map_range(b, 0.5, 0.68, 0, 0.8), col, hex_lin(c3))
    nb.output(surface=nb.principled(col, rough=rough, normal=nb.bump(b, 0.7, 0.08), spec=0.2))
    return mat


def stripe_wall(name, c1, c2, period=0.9, wet=0.0, seed=0.0):
    """Banded plaster (Vijecnica)."""
    mat, nb = L.new_material(name + "__r")
    P = nb.position()
    S = X.sep_xyz(nb, P)
    f = nb.math("FRACT", nb.math("DIVIDE", S["Z"], period))
    m = nb.math("MULTIPLY", nb.map_range(f, 0.48, 0.505, 0, 1), nb.map_range(f, 0.975, 1.0, 1, 0))
    col = nb.mix(m, hex_lin(c1), hex_lin(c2))
    n = nb.noise(P, scale=1.4, detail=7, roughness=0.65).outputs["Fac"]
    col = nb.hsv(col, v=nb.map_range(n, 0.3, 0.7, 0.78, 1.12))
    _, u, v = X.wall_uv(nb)
    sv = X.comb_xyz(nb, nb.math("MULTIPLY", u, 5.0), nb.math("MULTIPLY", v, 0.25), 0.0)
    st = nb.noise(sv, scale=1.0, detail=4).outputs["Fac"]
    col = nb.mix(nb.map_range(st, 0.55, 0.78, 0, 0.45), col, hex_lin("#4a3626"))
    fine = nb.noise(P, scale=30, detail=4).outputs["Fac"]
    nb.output(surface=nb.principled(col, rough=0.85 - 0.4 * wet, normal=nb.bump(nb.math("ADD", nb.math("MULTIPLY", fine, 0.3), nb.math("MULTIPLY", m, 0.25)), 0.5, 0.02)))
    return mat


def river_material(name="water", deep="#16302b", shallow="#3d6a58", rough=0.04, wave=0.35, scale=0.9, foam=0.0, flow=(0, 1), ior=1.33, foam_at=None):
    mat, nb = L.new_material(name + "__city")
    P = nb.position()
    S = X.sep_xyz(nb, P)
    fx, fy = flow
    u = nb.math("ADD", nb.math("MULTIPLY", S["X"], fy), nb.math("MULTIPLY", S["Y"], -fx))
    v = nb.math("ADD", nb.math("MULTIPLY", S["X"], fx), nb.math("MULTIPLY", S["Y"], fy))
    uv = X.comb_xyz(nb, u, nb.math("MULTIPLY", v, 0.45), 0.0)
    big = nb.noise(uv, scale=scale * 0.12, detail=3).outputs["Fac"]
    n1 = nb.noise(uv, scale=scale, detail=4, roughness=0.55, distortion=0.5).outputs["Fac"]
    n2 = nb.noise(uv, scale=scale * 5, detail=3, roughness=0.6).outputs["Fac"]
    col = nb.mix(nb.map_range(big, 0.35, 0.65, 0, 1), hex_lin(deep), hex_lin(shallow))
    h = nb.math("ADD", n1, nb.math("MULTIPLY", n2, 0.22))
    calm = nb.map_range(big, 0.35, 0.7, 0.35, 1.0)
    n = nb.bump(nb.math("MULTIPLY", h, calm), wave, 0.12)
    s = nb.principled(col, rough=rough, normal=n, spec=0.5, ior=ior)
    if foam:
        f1 = nb.noise(uv, scale=scale * 1.6, detail=9, roughness=0.72, distortion=1.2).outputs["Fac"]
        fm = nb.map_range(f1, 0.62 - 0.12 * foam, 0.74, 0.0, 0.9)
        if foam_at:                       # (x, y, r_full, r_none): white water around a plunge pool
            dd = X.vmath(nb, "DISTANCE", X.comb_xyz(nb, S["X"], S["Y"], 0.0), (foam_at[0], foam_at[1], 0.0))
            k = nb.map_range(dd, foam_at[2], foam_at[3], 0.16, -0.14, "SMOOTHSTEP")
            fm = nb.map_range(nb.math("ADD", f1, k), 0.56, 0.72, 0.0, 0.95)
        s = nb.mix_shader(fm, s, nb.principled((0.82, 0.87, 0.88, 1), rough=0.6))
    nb.output(surface=s)
    return mat


def fall_material(name="fall", dens=0.0, seed=0.0):
    """Falling water: fine strands and mist. Lit like a cloud (no surface folds), torn more and
    more on the way down, rock visible between the strands."""
    mat, nb = L.new_material(name + "__city")
    P = nb.position()
    S = X.sep_xyz(nb, P)
    a = nb.math("ADD", nb.math("ADD", S["X"], nb.math("MULTIPLY", S["Y"], 0.6)), seed)
    wob = nb.noise(P, scale=0.35, detail=3).outputs["Fac"]
    a = nb.math("ADD", a, nb.math("MULTIPLY", wob, 0.9))

    def st(fx, fz, det, off):
        return nb.noise(X.comb_xyz(nb, nb.math("MULTIPLY", a, fx), off, nb.math("MULTIPLY", S["Z"], fz)), scale=1.0, detail=det, roughness=0.72).outputs["Fac"]
    n1, n2, n3 = st(0.55, 0.05, 4, 1.0), st(3.2, 0.16, 6, 4.0), st(17.0, 0.75, 5, 9.0)
    d = nb.math("ADD", nb.math("MULTIPLY", n1, 0.40), nb.math("ADD", nb.math("MULTIPLY", n2, 0.36), nb.math("MULTIPLY", n3, 0.24)))
    al = nb.map_range(d, 0.43 - dens, 0.60 - dens, 0.02, 0.97, "SMOOTHSTEP")
    col = nb.mix(nb.map_range(d, 0.42, 0.62, 0, 1), (0.62, 0.70, 0.71, 1), (0.96, 0.97, 0.98, 1))
    df = nb.new("ShaderNodeBsdfDiffuse")
    nb._feed(df.inputs["Color"], col)
    n = X.vmath(nb, "NORMALIZE", X.vmath(nb, "ADD", X.vmath(nb, "SCALE", nb.geometry().outputs["Normal"], scale=0.25), (0.0, -0.62, 0.62)))
    nb._feed(df.inputs["Normal"], n)
    t = nb.new("ShaderNodeBsdfTranslucent")
    nb._feed(t.inputs["Color"], col)
    s = nb.mix_shader(0.3, df.outputs[0], t.outputs[0])
    tr = nb.new("ShaderNodeBsdfTransparent")
    nb.output(surface=nb.mix_shader(al, tr.outputs[0], s))
    return mat


def snow_specs(M):
    mat, nb = L.new_material("snow__r")
    P = nb.position()
    a = nb.noise(P, scale=1.3, detail=7, roughness=0.6).outputs["Fac"]
    b = nb.noise(P, scale=60, detail=3).outputs["Fac"]
    col = nb.mix(nb.map_range(a, 0.35, 0.65, 0, 1), (0.72, 0.77, 0.85, 1), (0.86, 0.89, 0.93, 1))
    nb.output(surface=nb.principled(col, rough=0.6, normal=nb.bump(nb.math("ADD", a, nb.math("MULTIPLY", b, 0.06)), 0.6, 0.12), spec=0.3))
    M.put("snow", mat, cls="ground")


def snowify(skip=("water", "glass", "lamp", "bulb", "snow", "ink", "neon", "AUX", "tram", "cobwet", "iceroad"), lo=0.35, hi=0.72, amount=1.0):
    """Snow settles on every upward facing surface of every material in the scene."""
    for mat in bpy.data.materials:
        if any(mat.name.startswith(s) for s in skip) or not mat.node_tree:
            continue
        t = mat.node_tree
        out = next((n for n in t.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not out or not out.inputs["Surface"].links:
            continue
        old = out.inputs["Surface"].links[0].from_socket
        nb = L.NB(t, clear=False)
        g = nb.geometry()
        nz = nb.math("ABSOLUTE", X.sep_xyz(nb, g.outputs["Normal"])["Z"]) if mat.name.startswith(("leaf", "needle", "bark", "twig", "grass")) \
            else X.sep_xyz(nb, g.outputs["Normal"])["Z"]
        P = g.outputs["Position"]
        n = nb.noise(P, scale=2.2, detail=6, roughness=0.65).outputs["Fac"]
        z = nb.math("ADD", nz, nb.math("MULTIPLY", nb.math("SUBTRACT", n, 0.5), 0.9))
        m = nb.map_range(z, lo, hi, 0.0, amount, "SMOOTHSTEP")
        # wind-blown dusting on walls
        n3 = nb.noise(P, scale=9.0, detail=6, roughness=0.75).outputs["Fac"]
        m = nb.math("MAXIMUM", m, nb.map_range(n3, 0.62, 0.8, 0.0, 0.5 * amount))
        s = nb.principled((0.8, 0.84, 0.9, 1), rough=0.65, normal=nb.bump(n, 0.5, 0.06), spec=0.3)
        nb.l.new(nb.mix_shader(m, old, s), out.inputs["Surface"])


def base_specs(M, wet=0.0):
    C.base_specs(M)
    p = M.put
    p("bark_r", bark_material(), cls="static")
    p("twig_r", bark_material("twig_r", "#3a322b", "#191512"), cls="foliage")
    p("leaf_green", leaf_material("leaf_green", "#3f5c1e", "#6b8430", "#4a6a24"), cls="foliage")
    p("leaf_dark", leaf_material("leaf_dark", "#22381a", "#3c5424", "#2c4520"), cls="foliage")
    p("leaf_autumn", leaf_material("leaf_autumn", "#b5651d", "#d99a2b", "#8c3d1a"), cls="foliage")
    p("leaf_gold", leaf_material("leaf_gold", "#c98f1f", "#e3bd49", "#a8a03a"), cls="foliage")
    p("leaf_rust", leaf_material("leaf_rust", "#7c3a1a", "#a85a24", "#5e4a22"), cls="foliage")
    p("leaf_willow", leaf_material("leaf_willow", "#7d8c3a", "#a9ad52", "#6b7a34"), cls="foliage")
    p("needle", leaf_material("needle", "#1f3a22", "#3f6236", "#2a4a2a", trans=0.25, rough=0.6), cls="foliage")
    p("grass_blade", leaf_material("grass_blade", "#5a7028", "#8a9440", "#6f7a30"), cls="foliage")
    p("rock_r", cliff_material(wet=wet), cls="static")
    p("tile_red", tile_material("tile_red", wet=wet), cls="static")
    p("tile_old", tile_material("tile_old", "#7d4a35", "#4c3228", moss=0.4, wet=wet), cls="static")
    p("shingle", tile_material("shingle", "#5d5349", "#3a332d", moss=0.35, pitch=0.2, row=0.24, flat=True, wet=wet), cls="static")
    p("slab_r", tile_material("slab_r", "#7a766c", "#55524b", moss=0.3, pitch=0.5, row=0.42, flat=True, wet=wet), cls="static")
    p("meadow", ground_material("meadow", "#4c5a26", "#6d6f33", "#3a4420"), cls="static")
    p("forest_floor", ground_material("forest_floor", "#3b3a20", "#54502c", "#2a2a18"), cls="static")
    p("gravel", ground_material("gravel", "#8c8577", "#6d675b", "#a59e8f", scale=0.6, cls_scale=14), cls="ground")


# ------------------------------------------------------------------ sky
def phys_sky(elev, rot, strength=0.12, sun_disc=False, aerosol=1.5, air=1.0, clouds=None, fog=None, sun=None, alt=300.0, light=1.0):
    """Nishita sky (multiple scattering) + optional cloud deck + horizon fog.
    clouds = dict(cover, lit, dark, scale, seed, opacity); fog = (color_hex, height, amount)."""
    w, nb = X._new_world("World_phys")
    s = nb.new("ShaderNodeTexSky", sky_type="MULTIPLE_SCATTERING")
    s.sun_disc = sun_disc
    s.sun_elevation = math.radians(elev)
    s.sun_rotation = math.radians(rot)
    s.altitude, s.air_density, s.aerosol_density = alt, air, aerosol
    k = nb.vscale(s.outputs[0], strength) if hasattr(nb, "vscale") else X.vmath(nb, "SCALE", s.outputs[0], scale=strength)
    D = X.vmath(nb, "NORMALIZE", nb.texcoord().outputs["Generated"])
    S = X.sep_xyz(nb, D)
    z = S["Z"]
    col = k
    if clouds:
        inv = nb.math("DIVIDE", clouds.get("scale", 1.0), nb.math("ADD", nb.math("MAXIMUM", z, 0.0), clouds.get("persp", 0.12)))
        uv = X.comb_xyz(nb, nb.math("MULTIPLY", S["X"], inv), nb.math("MULTIPLY", S["Y"], inv), clouds.get("seed", 3.0))
        n1 = nb.noise(uv, scale=clouds.get("f", 0.6), detail=10, roughness=0.58, distortion=0.25).outputs["Fac"]
        n2 = nb.noise(uv, scale=3.2, detail=7, roughness=0.62).outputs["Fac"]
        f = nb.math("ADD", n1, nb.math("MULTIPLY", nb.math("SUBTRACT", n2, 0.5), 0.22))
        th = 1 - clouds.get("cover", 0.5)
        soft = clouds.get("soft", 0.16)
        cov = nb.map_range(f, th - soft * 0.4, th + soft, 0, 1, "SMOOTHSTEP")
        core = nb.map_range(f, th + soft * 0.3, th + soft * 2.4, 0, 1, "SMOOTHSTEP")
        a = math.radians(rot)
        sd = Vector((math.sin(a) * math.cos(math.radians(elev)), math.cos(a) * math.cos(math.radians(elev)), math.sin(math.radians(elev))))
        prox = nb.map_range(X.vmath(nb, "DOT_PRODUCT", D, tuple(sd)), -0.2, 1.0, 0.0, 1.0, "SMOOTHSTEP")
        lit = clouds["lit"] if not isinstance(clouds["lit"], str) else hex_lin(clouds["lit"])
        dark = hex_lin(clouds["dark"])
        near = hex_lin(clouds.get("near", clouds["lit"]))
        lc = nb.mix(prox, lit, X.lighten(near, clouds.get("rim", 1.5)))
        cc = nb.mix(core, lc, dark)
        fade = nb.map_range(z, 0.0, 0.08, 0.0, 1.0, "SMOOTHSTEP")
        col = nb.mix(nb.math("MULTIPLY", nb.math("MULTIPLY", cov, fade), clouds.get("opacity", 0.96)), col, cc)
    if fog:
        m = nb.map_range(z, -0.02, fog[1], fog[2], 0.0, "SMOOTHSTEP")
        col = nb.mix(m, col, fog[0] if not isinstance(fog[0], str) else hex_lin(fog[0]))
    bg = nb.new("ShaderNodeBackground")
    nb.l.new(col, bg.inputs["Color"])
    if light != 1.0:
        lp = nb.new("ShaderNodeLightPath")
        nb.l.new(nb.mixf(lp.outputs["Is Camera Ray"], light, 1.0), bg.inputs["Strength"])
    out = nb.new("ShaderNodeOutputWorld")
    nb.l.new(bg.outputs[0], out.inputs["Surface"])
    bpy.context.scene.world = w
    a, e = math.radians(rot), math.radians(elev)
    sd = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    if sun:
        ob = L.add_light("SUN", "sun", tuple(sd * 100), sun[0], color=hex_lin(sun[1])[:3])
        ob.rotation_euler = (-sd).to_track_quat("-Z", "Y").to_euler()
        ob.data.angle = math.radians(sun[2] if len(sun) > 2 else 0.6)
    return tuple(sd)


# ------------------------------------------------------------------ facades
class Face:
    """Local frame of a wall: origin at its lower left corner seen from outside,
    u to the right, z up, n pointing out."""

    def __init__(self, o, u, n):
        self.o, self.u, self.n = Vector(o), Vector(u).normalized(), Vector(n).normalized()

    def p(self, x, z, d=0.0):
        q = self.o + self.u * x + self.n * d
        return (q.x, q.y, q.z + z)

    def box(self, B, key, x, z, w, h, d0, d1):
        """box spanning x..x+w, z..z+h and depth d0..d1 (out positive)."""
        a, b = self.p, (x, x + w)
        B.hexa(key, [a(b[0], z, d1), a(b[1], z, d1), a(b[1], z, d0), a(b[0], z, d0)],
               [a(b[0], z + h, d1), a(b[1], z + h, d1), a(b[1], z + h, d0), a(b[0], z + h, d0)])


def wall(B, F, key, W, H, ops, reveal=0.22, z0=0.0, rkey=None):
    """Wall W x H with real holes. ops: (x, z, w, h, arch) with arch = rise of the arched head
    (0 = flat). Reveals are built; what fills the hole is up to the caller."""
    rkey = rkey or key
    xs = sorted({0.0, W, *[round(o[0], 4) for o in ops], *[round(o[0] + o[2], 4) for o in ops]})
    zs = sorted({z0, H, *[round(o[1], 4) for o in ops], *[round(o[1] + o[3], 4) for o in ops]})
    for i in range(len(xs) - 1):
        run = None
        for j in range(len(zs) - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            hole = any(o[0] < cx < o[0] + o[2] and o[1] < cz < o[1] + o[3] for o in ops)
            if not hole:
                run = (run[0], zs[j + 1]) if run else (zs[j], zs[j + 1])
            if (hole or j == len(zs) - 2) and run:
                B.quad(key, [F.p(xs[i], run[0]), F.p(xs[i + 1], run[0]), F.p(xs[i + 1], run[1]), F.p(xs[i], run[1])])
                run = None
    for x, z, w, h, arch in ops:
        r = -reveal
        B.quad(rkey, [F.p(x, z), F.p(x, z + h), F.p(x, z + h, r), F.p(x, z, r)])
        B.quad(rkey, [F.p(x + w, z), F.p(x + w, z, r), F.p(x + w, z + h, r), F.p(x + w, z + h)])
        B.quad(rkey, [F.p(x, z), F.p(x, z, r), F.p(x + w, z, r), F.p(x + w, z)])
        if not arch:
            B.quad(rkey, [F.p(x, z + h), F.p(x + w, z + h), F.p(x + w, z + h, r), F.p(x, z + h, r)])
        else:
            n = 10
            pts = arch_pts(x, z + h - arch, w, arch, n)
            for a, b in zip(pts, pts[1:]):
                B.quad(key, [F.p(*a), F.p(*b), F.p(b[0], z + h), F.p(a[0], z + h)])
                B.quad(rkey, [F.p(*a), F.p(*a, r), F.p(*b, r), F.p(*b)])


def arch_pts(x, z, w, rise, n=10, horseshoe=0.0):
    c = x + w / 2
    return [(c - w / 2 * math.cos(math.pi * i / n), z + rise * math.sin(math.pi * i / n)) for i in range(n + 1)]


def window_fill(B, rng, F, x, z, w, h, reveal=0.22, lit=0.0, frame="white_paint", arch=0.0, muntins=(1, 1), curtain=True, sill="limestone", deep=0.05):
    r = -reveal + deep
    key = "glass_dark"
    if rng.random() < lit:
        key = "glass_warm" if rng.random() < 0.7 else "glass_warm2"
    if arch:
        pts = [(x, z), (x + w, z)] + arch_pts(x, z + h - arch, w, arch)[::-1]
        B.quad(key, [F.p(a, b, r - 0.03) for a, b in pts])
        ap = arch_pts(x, z + h - arch, w, arch)
        for a, b in zip(ap, ap[1:]):
            B.tube(frame, F.p(*a, r), F.p(*b, r), 0.035, seg=4)
    else:
        B.quad(key, [F.p(x, z, r - 0.03), F.p(x + w, z, r - 0.03), F.p(x + w, z + h, r - 0.03), F.p(x, z + h, r - 0.03)])
        F.box(B, frame, x, z + h - 0.07, w, 0.07, r - 0.03, r + 0.04)
    F.box(B, frame, x, z, w, 0.07, r - 0.03, r + 0.04)
    hs = h - arch
    for s in (0, w - 0.06):
        F.box(B, frame, x + s, z, 0.06, hs, r - 0.03, r + 0.04)
    for i in range(muntins[0]):
        F.box(B, frame, x + w * (i + 1) / (muntins[0] + 1) - 0.03, z, 0.06, h - (0.05 if arch else 0), r - 0.02, r + 0.03)
    for i in range(muntins[1]):
        F.box(B, frame, x, z + hs * (0.66 if muntins[1] == 1 else (i + 1) / (muntins[1] + 1)) - 0.02, w, 0.045, r - 0.02, r + 0.025)
    if sill:
        F.box(B, sill, x - 0.08, z - 0.07, w + 0.16, 0.07, -reveal, 0.09)
    return key


def faces_of(cx, cy, z0, w, d, yaw):
    """front(-Y), right(+X), back(+Y), left(-X) Faces of a rotated w x d footprint."""
    a = math.radians(yaw)
    ux, uy = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    c = Vector((cx, cy, z0))
    return dict(f=(Face(c - ux * w / 2 - uy * d / 2, ux, -uy), w), r=(Face(c + ux * w / 2 - uy * d / 2, uy, ux), d),
                b=(Face(c + ux * w / 2 + uy * d / 2, -ux, uy), w), l=(Face(c - ux * w / 2 + uy * d / 2, -uy, -ux), d))


def hip_roof(B, key, cx, cy, z, w, d, h, yaw=0.0, over=0.5, ridge=None, thick=0.14, fascia="wood_dark", snow=0.0, flare=0.0):
    """Hipped roof with real thickness, soffit, ridge caps; `snow` = depth of a rounded snow slab."""
    if d > w:
        w, d, yaw = d, w, yaw + 90
    r = (w - d) / 2 if ridge is None else ridge / 2
    r = max(r, 0.02)
    hw, hd = w / 2 + over, d / 2 + over

    def P(x, y, zz):
        a, b = C.rot2(x, y, yaw)
        return (cx + a, cy + b, zz)

    def shell(k, o, z0, z1, hh, mid=0.0):
        a, b, c, e = P(-hw - o, -hd - o, z0), P(hw + o, -hd - o, z0), P(hw + o, hd + o, z0), P(-hw - o, hd + o, z0)
        r0, r1 = P(-r - o * .3, 0, z0 + hh), P(r + o * .3, 0, z0 + hh)
        B.quad(k, [a, b, r1, r0]); B.quad(k, [c, e, r0, r1]); B.quad(k, [b, c, r1]); B.quad(k, [e, a, r0])
        return (a, b, c, e), (r0, r1)
    drop = over * h / (d / 2)
    (a, b, c, e), (r0, r1) = shell(key, 0, z - drop + thick, 0, h + drop)
    lo = [P(-hw, -hd, z - drop), P(hw, -hd, z - drop), P(hw, hd, z - drop), P(-hw, hd, z - drop)]
    top = [a, b, c, e]
    for i in range(4):
        j = (i + 1) % 4
        B.quad(fascia, [lo[i], lo[j], top[j], top[i]])
    B.quad(fascia, lo[::-1])
    if snow <= 0:
        for p, q in ((r0, r1), (a, r0), (b, r1), (c, r1), (e, r0)):
            B.tube(key, p, q, 0.1, seg=6)
    else:
        s = snow
        zb = z - drop + thick
        rng = random.Random(int(cx * 13 + cy * 7))
        # slab: rounded lip, slightly pulled back from the eave
        def ringp(o, zz):
            return [P(-hw - o, -hd - o, zz), P(hw + o, -hd - o, zz), P(hw + o, hd + o, zz), P(-hw - o, hd + o, zz)]
        k = (h + drop) / hd
        r_a, r_b, r_c = ringp(0.03, zb + 0.02), ringp(0.06, zb + s * 0.55), ringp(-0.12, zb + s + 0.12 * k)
        for A, Bq in ((r_a, r_b), (r_b, r_c)):
            for i in range(4):
                j = (i + 1) % 4
                B.quad("snow", [A[i], A[j], Bq[j], Bq[i]])
        t0, t1 = P(-r, 0, zb + h + drop + s * 0.9), P(r, 0, zb + h + drop + s * 0.9)
        B.quad("snow", [r_c[0], r_c[1], t1, t0]); B.quad("snow", [r_c[2], r_c[3], t0, t1])
        B.quad("snow", [r_c[1], r_c[2], t1]); B.quad("snow", [r_c[3], r_c[0], t0])
        B.tube("snow", t0, t1, 0.13, seg=8)
        if rng.random() < 0.8:                      # icicles on the front eave
            for _ in range(int(w * 1.6)):
                x = rng.uniform(-hw, hw)
                l = rng.uniform(0.1, 0.45)
                q = P(x, -hd, z - drop)
                B.cyl("ice", 0.02, l, (q[0], q[1], q[2] - l / 2), seg=5, r2=0.002, rot=(180, 0, 0))


def rhouse(B, rng, cx, cy, z0, w, d, floors=2, fh=2.8, yaw=0.0, wallk="plaster_white", roof="tile_red", roof_h=None, over=0.5, lit=0.0,
           sides="frl", base=None, base_h=0.7, frame=None, bay=2.1, ww=0.95, wh=1.35, jetty=0.0, snow=0.0, timber=False, door=True, chim=1, shutters=None, gable=False):
    """House with recessed windows, plinth, cornice, door and chimneys."""
    frame = frame or rng.choice(("white_paint", "white_paint", "wood_dark", "wood_mid"))
    H = floors * fh
    levels = [(z0, w, d, H)] if not jetty else [(z0, w, d, fh), (z0 + fh, w + jetty * 2, d + jetty * 2, H - fh)]
    for li, (zb, ww_, dd_, hh) in enumerate(levels):
        wk = wallk if li or not base or not jetty else base
        fl = int(round(hh / fh))
        for s, (F, span) in faces_of(cx, cy, zb, ww_, dd_, yaw).items():
            if s not in sides:
                B.quad(wk, [F.p(0, 0), F.p(span, 0), F.p(span, hh), F.p(0, hh)])
                continue
            n = max(1, int(span / bay))
            ops, fills = [], []
            dr = rng.randrange(n) if (door and s == "f" and li == 0) else -1
            for f in range(fl):
                for i in range(n):
                    x = (i + 0.5) * span / n - ww / 2
                    if f == 0 and i == dr:
                        ops.append((x - 0.05, 0.02, 1.1, 2.15, 0))
                        fills.append(("door", x - 0.05, 0.02, 1.1, 2.15))
                        continue
                    if rng.random() < (0.12 if li or f else 0.25):
                        continue
                    ops.append((x, f * fh + fh * 0.32, ww, wh, 0))
                    fills.append(("win", x, f * fh + fh * 0.32, ww, wh))
            wall(B, F, wk, span, hh, ops)
            for kind, x, z, a, b in fills:
                if kind == "door":
                    F.box(B, "wood_dark", x, z, a, b, -0.2, -0.14)
                    F.box(B, "wood_mid", x + 0.12, z + 0.15, a - 0.24, 0.8, -0.14, -0.12)
                    F.box(B, "wood_mid", x + 0.12, z + 1.1, a - 0.24, 0.85, -0.14, -0.12)
                    F.box(B, "limestone", x - 0.15, -0.02, a + 0.3, 0.12, -0.1, 0.35)
                else:
                    window_fill(B, rng, F, x, z, a, b, lit=lit, frame=frame)
                    if shutters and rng.random() < 0.6:
                        for sx in (x - a * 0.5 - 0.02, x + a + 0.02):
                            F.box(B, shutters, sx, z, a * 0.5, b, 0.0, 0.04)
            if base and li == 0 and not jetty:
                F.box(B, base, -0.05, -1.5, span + 0.1, base_h + 1.5, -0.05, 0.05)
            if timber and li:
                for x in np.linspace(0, span - 0.14, n + 1):
                    F.box(B, "wood_dark", x, 0, 0.14, hh, 0, 0.03)
                for f in range(fl + 1):
                    F.box(B, "wood_dark", 0, min(f * fh, hh - 0.14), span, 0.14, 0, 0.035)
        if li:
            for x in np.linspace(-ww_ / 2 + 0.3, ww_ / 2 - 0.3, max(3, int(ww_ / 1.2))):
                a, b = C.rot2(x, 0, yaw)
                B.box("wood_dark", (0.14, dd_ + 0.05, 0.16), (cx + a, cy + b, zb - 0.1), (0, 0, yaw))
            B.box("wood_dark", (ww_, dd_, 0.06), (cx, cy, zb - 0.01), (0, 0, yaw))
    zt, wt, dt = z0 + H, levels[-1][1], levels[-1][2]
    rh = roof_h if roof_h is not None else min(wt, dt) * 0.42
    B.box("white_paint" if rng.random() < 0.4 else wallk, (wt + 0.16, dt + 0.16, 0.16), (cx, cy, zt - 0.08), (0, 0, yaw))
    hip_roof(B, roof, cx, cy, zt, wt, dt, rh, yaw, over=over, snow=snow, ridge=None)
    for _ in range(chim):
        a, b = C.rot2(rng.uniform(-wt, wt) * 0.22, rng.uniform(-dt, dt) * 0.15, yaw)
        ct = zt + rh + 0.55
        B.box("chim", (0.55, 0.55, rh + 0.5), (cx + a, cy + b, zt + (rh + 0.5) / 2 + 0.05), (0, 0, yaw))
        B.box("concrete", (0.7, 0.7, 0.09), (cx + a, cy + b, ct + 0.04), (0, 0, yaw))
        if snow > 0:
            B.ball("snow", 0.4, (cx + a, cy + b, ct + 0.1), scale=(1, 1, 0.45), subdiv=2)
        chimneys.append((cx + a, cy + b, ct + 0.2))
    return zt + rh


chimneys = []


def extra_specs(M):
    M.add("chim", "wall", "#8a5a45", rough=0.9, panel=(0.24, 0.08), joint_w=0.008, joint=(0.35, 0.33, 0.3, 1), vary=0.25, streaks=0.5, bump=0.5)
    M.add("ice", "glass", "#cfe3ee", rough=0.1)


# ------------------------------------------------------------------ forests
def forest(protos, col, rs, pts, s=(0.75, 1.3), tilt=0.04):
    for (x, y, z) in pts:
        me = protos[rs.randint(len(protos))]
        k = rs.uniform(*s)
        place(me, col, (x, y, z), rs.uniform(0, 6.28), (k * rs.uniform(.9, 1.1), k * rs.uniform(.9, 1.1), k), (rs.normal() * tilt, rs.normal() * tilt))


def scatter_xy(rs, x0, x1, y0, y1, n, mind, keep=None, density=None):
    """Dart throwing with a grid; density(x, y) in 0..1 (vectorised)."""
    X_ = rs.uniform(x0, x1, n * 3)
    Y_ = rs.uniform(y0, y1, n * 3)
    if density is not None:
        ok = rs.uniform(0, 1, len(X_)) < density(X_, Y_)
        X_, Y_ = X_[ok], Y_[ok]
    out, g = [], {}
    for x, y in zip(X_, Y_):
        k = (int(x // mind), int(y // mind))
        if any((x - q[0]) ** 2 + (y - q[1]) ** 2 < mind * mind for a in (-1, 0, 1) for b in (-1, 0, 1) for q in g.get((k[0] + a, k[1] + b), ())):
            continue
        g.setdefault(k, []).append((x, y))
        out.append((x, y))
        if len(out) >= n:
            break
    return np.array(out).reshape(-1, 2)


def horseshoe(B, F, x, z, w, h, key, r0, r1, dep=.12, n=14):
    """proud voussoir band around an arch springing at z + h"""
    c = x + w / 2
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        P = [(c - r * math.cos(a), z + h + r * math.sin(a)) for r, a in ((r0, a0), (r0, a1), (r1, a1), (r1, a0))]
        k = key[i % 2]
        B.hexa(k, [F.p(*q, 0) for q in P], [F.p(*q, dep) for q in P])


def slope_material(name, g1, g2, g3, rock="#9c917c", rock_dark="#544c40", lo=0.55, hi=0.8, scale=0.06):
    """Grass on gentle ground, bare rock where it gets steep."""
    mat, nb = L.new_material(name + "__r")
    g = nb.geometry()
    P = g.outputs["Position"]
    S = X.sep_xyz(nb, P)
    nz = X.sep_xyz(nb, g.outputs["Normal"])["Z"]
    a = nb.noise(P, scale=scale, detail=8, roughness=0.65).outputs["Fac"]
    b = nb.noise(P, scale=1.8, detail=7, roughness=0.7).outputs["Fac"]
    c = nb.noise(X.comb_xyz(nb, nb.math("MULTIPLY", S["X"], .4), nb.math("MULTIPLY", S["Y"], .4), nb.math("MULTIPLY", S["Z"], 1.5)), scale=.7, detail=9, roughness=.68, distortion=.5).outputs["Fac"]
    gr = nb.mix(nb.map_range(a, .35, .65, 0, 1), hex_lin(g1), hex_lin(g2))
    gr = nb.mix(nb.map_range(b, .45, .65, 0, .85), gr, hex_lin(g3))
    rk = nb.mix(nb.map_range(c, .33, .66, 0, 1), hex_lin(rock_dark), hex_lin(rock))
    m = nb.map_range(nb.math("ADD", nz, nb.math("MULTIPLY", nb.math("SUBTRACT", b, .5), .55)), lo, hi, 0, 1, "SMOOTHSTEP")
    col = nb.mix(m, rk, gr)
    h = nb.math("ADD", nb.math("MULTIPLY", c, 1.0), nb.math("MULTIPLY", b, .5))
    nb.output(surface=nb.principled(col, rough=.93, normal=nb.bump(h, .8, .3), spec=.2))
    return mat
