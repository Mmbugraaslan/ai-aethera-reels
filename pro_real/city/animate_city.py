"""
Aethera city films · 2.5D animator.

Turns the stills of `render_city.py` (beauty + aux depth/class + sky plate) into moving
footage: depth-parallax camera, flowing water, drifting clouds and haze, wind in cloth and
leaves, sun shafts, rain / leaves / dust / birds as depth-tested 3D particles.

    python animate_city.py --spec ../specs/c01_mostar.json --out ../bg/c01_mostar
    add --preview (half fps, every frame still correct in time) or --only 0.5,3.2 for stills
"""
import argparse
import json
import math
import os
import subprocess

import cv2
import numpy as np

cv2.setNumThreads(2)
CLS = dict(static=1, water=2, foliage=3, cloth=4, emissive=5, glass=6, ground=7, fall=9)


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def imread16(path):
    a = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    a = cv2.cvtColor(a, cv2.COLOR_BGR2RGB).astype(np.float32)
    return a / (65535.0 if a.dtype != np.uint8 and a.max() > 255 else 255.0)


def tile_noise(n=512, beta=1.8, seed=1):
    """Periodic fractal noise in 0..1 (FFT-filtered white noise)."""
    rs = np.random.RandomState(seed)
    f = np.fft.fft2(rs.randn(n, n))
    fx = np.fft.fftfreq(n)[:, None]
    fy = np.fft.fftfreq(n)[None, :]
    k = np.sqrt(fx * fx + fy * fy)
    k[0, 0] = 1
    a = np.real(np.fft.ifft2(f / k ** beta))
    a = (a - a.min()) / (a.max() - a.min())
    return a.astype(np.float32)


NOISE = [tile_noise(512, 1.9, 3), tile_noise(512, 1.5, 9), tile_noise(512, 2.3, 21)]


def sample_tile(tex, x, y):
    n = tex.shape[0]
    return cv2.remap(tex, np.mod(x, n).astype(np.float32), np.mod(y, n).astype(np.float32),
                     cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


class Shot:
    """One rendered viewpoint of a shot. `second=True` loads the end-of-move viewpoint
    (rendered by render_city for shots with a "b" pose): the animator warps both and
    blends, so whatever one view cannot see behind a near object comes from the other."""

    def __init__(self, base, sd, out_size, fps, second=False):
        self.sd, self.fps = sd, fps
        self.W, self.H = out_size
        self.second = second
        meta = json.load(open(os.path.join(base, f"{sd['tag']}.json")))
        m0 = meta["shots"][sd["shot"]]
        m = m0["b"] if second else m0
        self.off_b = m0.get("b", {}).get("off")
        self.B = imread16(os.path.join(base, m["file"]))[..., :3]
        self.B2 = None
        if sd.get("tag2"):
            m2 = json.load(open(os.path.join(base, f"{sd['tag2']}.json")))["shots"][sd["shot"]]
            m2 = m2["b"] if second else m2
            self.B2 = imread16(os.path.join(base, m2["file"]))[..., :3]
        aux = imread16(os.path.join(base, m["aux"]))
        self.h, self.w = self.B.shape[:2]
        enc = aux[..., 0]
        self.sky = enc < 1e-4
        self.Z = np.where(self.sky, 4000.0, 20.0 * (1.0 / np.maximum(enc, 1e-4) - 1.0)).astype(np.float32)
        self.Z = np.clip(self.Z, 0.3, 4000.0)
        self.cls = np.rint(aux[..., 1] * 16).astype(np.uint8)
        self.cls[self.sky] = 0
        cam = m["cam"]
        self.loc = np.array(cam["loc"], np.float32)
        self.R = np.array(cam["R"], np.float32)
        self.f = cam["lens"] / cam["sensor"] * max(self.w, self.h)
        self.cx, self.cy = self.w / 2.0, self.h / 2.0
        self.sun = np.array(meta.get("sun", (0, 1, 0.3)), np.float32)
        self.sun /= np.linalg.norm(self.sun)
        self.u, self.v = np.meshgrid(np.arange(self.w, dtype=np.float32),
                                     np.arange(self.h, dtype=np.float32))
        # static world position of every source pixel
        x = (self.u - self.cx) / self.f * self.Z
        y = -(self.v - self.cy) / self.f * self.Z
        pc = np.stack([x, y, -self.Z], -1)
        self.P = pc @ self.R.T + self.loc
        self.right = self.R[:, 0]
        self.fwd = -self.R[:, 2]
        # solver depth: silhouettes grown by 2 px so the warp is stable where near objects
        # slide over far ones (otherwise the fixed point flickers between the two depths)
        self.water_z = meta.get("water_z")
        self.Zv = self.Z
        if sd.get("fx", {}).get("water") and (self.cls == CLS["water"]).sum() > 50:
            self._prep_reflect()
        self.Q = np.where(self.sky, 0.0, 1.0 / self.Zv).astype(np.float32)     # inverse depth
        self.Qm = cv2.dilate(self.Q, np.ones((7, 7), np.uint8))                # silhouettes grown 3 px
        self.Qmax = float(self.Q.max())
        qmx = cv2.dilate(self.Q, np.ones((3, 3), np.uint8))
        qmn = cv2.erode(self.Q, np.ones((3, 3), np.uint8))
        self.Edge = cv2.dilate(((qmx - qmn) > 0.18 * qmx + 2e-4).astype(np.float32), np.ones((3, 3), np.uint8))
        sp = os.path.join(base, f"{sd['tag']}_{sd['shot']}_sky.png")
        self.skyplate = imread16(sp)[..., :3] if os.path.exists(sp) else None
        self.sky2 = None
        if sd.get("tag2"):
            sp2 = os.path.join(base, f"{sd['tag2']}_{sd['shot']}_sky.png")
            self.sky2 = imread16(sp2)[..., :3] if os.path.exists(sp2) else None
        m_sky = cv2.erode(self.sky.astype(np.uint8), np.ones((3, 3), np.uint8))
        self.m_sky = cv2.GaussianBlur(m_sky.astype(np.float32), (0, 0), 1.2)[..., None]
        hz = self.B[self.sky]
        self.haze_col = (np.percentile(hz, 60, axis=0) if len(hz) else np.array([.6, .6, .65])).astype(np.float32)
        self.fx = sd.get("fx", {})
        self._prep_water()
        self._prep_sway()
        self._prep_rain()
        self._prep_hfog()
        self._prep_fall()
        self._prep_advect()
        self.parts = {}
        if not second:
            self._prep_particles()
        rs = np.random.RandomState(5)
        self.grain_seed = rs

    # ----------------------------------------------------------- reflections
    def _prep_reflect(self):
        """A flat water surface is a mirror: what it shows moves like the mirrored scene, not
        like paint on the surface. Trace each water pixel's reflected ray through the depth
        map once and store the depth of the VIRTUAL image; the parallax solver then moves
        reflections correctly (and both viewpoints agree on them)."""
        wm = self.cls == CLS["water"]
        idx = np.where(wm)
        Wp = self.P[idx].astype(np.float32)
        vd = Wp - self.loc
        dist = np.linalg.norm(vd, axis=1)
        vd /= dist[:, None]
        r = vd * np.array([1, 1, -1], np.float32)
        hit = np.full(len(dist), 3000.0, np.float32)
        done = np.zeros(len(dist), bool)
        for t in np.geomspace(0.4, 900.0, 140):
            pc = (Wp + r * t - self.loc) @ self.R
            zc = -pc[:, 2]
            u = self.cx + self.f * pc[:, 0] / np.maximum(zc, 1e-3)
            v = self.cy - self.f * pc[:, 1] / np.maximum(zc, 1e-3)
            ins = (zc > 0.1) & (u >= 0) & (u < self.w - 1) & (v >= 0) & (v < self.h - 1)
            ui = np.clip(u.astype(np.int32), 0, self.w - 1)
            vi = np.clip(v.astype(np.int32), 0, self.h - 1)
            zb = self.Z[vi, ui]
            cb = self.cls[vi, ui]
            h = ins & ~done & (cb != CLS["water"]) & (cb != 0) & (zc >= zb) & (zc <= zb * 1.25 + 4.0)
            hit[h] = t
            done |= h | ~ins
        # rays that slip past a thin silhouette report "no hit": open the map so those lines close
        hm = np.full((self.h, self.w), 3000.0, np.float32)
        hm[idx] = hit
        ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 45))
        low = cv2.erode(np.where(wm, hm, 1e5).astype(np.float32), ker)
        op = cv2.dilate(np.where(wm, low, 0).astype(np.float32), ker)
        hit = np.minimum(hit, np.clip(op, 0.4, 3000.0)[idx])
        zv = (dist + hit) * (vd @ self.fwd)
        Zv = self.Z.copy()
        Zv[idx] = zv
        # Jumps between mirrored depths tear the reflection open when the camera moves, and part of
        # what is mirrored lies outside the frame. Smooth the virtual depth inside the water and let
        # it meet the real surface depth at every waterline: reflections bend instead of tearing.
        q = (1.0 / Zv).astype(np.float32)
        k = self.h / 1600.0
        wf = wm.astype(np.float32)
        sg = 34.0 * k
        qb = cv2.GaussianBlur(q * wf, (0, 0), sg) / np.maximum(cv2.GaussianBlur(wf, (0, 0), sg), 1e-3)
        self.Zmir = np.where(wm, 1.0 / np.maximum(qb, 1e-5), self.Z).astype(np.float32)
        dt = cv2.distanceTransform(wm.astype(np.uint8), cv2.DIST_L2, 5)
        w = np.clip(dt / (135.0 * k), 0, 1)
        w = w * w * (3 - 2 * w)
        qs = 1.0 / np.maximum(self.Z, 0.3)
        # log blend, at most 25x the surface depth: gentle enough never to count as a depth edge
        qv = np.clip(qb, qs / 25.0, qs)
        Zv = np.where(wm, 1.0 / np.maximum(np.exp(np.log(qs) * (1 - w) + np.log(np.maximum(qv, 1e-6)) * w), 1e-5), Zv).astype(np.float32)
        self.Zv = np.clip(Zv, 0.3, 4000.0)

    # ---------------------------------------------------------------- water
    def _prep_water(self):
        fx = self.fx.get("water")
        self.water = None
        if not fx:
            return
        mask = self.cls == CLS["water"]
        if mask.sum() < 50:
            return
        flow = np.array(fx.get("flow", (0, -1)), np.float32)
        flow /= np.linalg.norm(flow) + 1e-6
        rs = np.random.RandomState(4)
        lams = np.array(fx.get("lams", (0.45, 0.7, 1.1, 1.8, 2.9, 4.6, 7.5)), np.float32)
        comps = []
        for lam in lams:
            a = math.atan2(flow[1], flow[0]) + rs.uniform(-1, 1) * fx.get("spread", 0.9)
            k = np.array([math.cos(a), math.sin(a)], np.float32)
            c = 0.55 * math.sqrt(lam) + fx.get("speed", 1.0) * float(k @ flow)
            comps.append((k, 2 * math.pi / lam, c, rs.uniform(0, 6.28), (lam / lams.max()) ** 0.25))
        r2 = self.right[:2] / (np.linalg.norm(self.right[:2]) + 1e-6)
        f2 = self.fwd[:2] / (np.linalg.norm(self.fwd[:2]) + 1e-6)
        if self.water_z is None:
            self.water_z = float(np.median(self.P[mask][:, 2]))
        self.water = dict(comps=comps, r2=r2, f2=f2, flow=flow, fx=fx)
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        self.Uo, self.Vo = xx, yy

    def water_post(self, out, cls_o, Zo, T):
        """Ripples, glints and current streaks, computed on the water plane as the CURRENT
        camera sees it (they belong to the surface, unlike the reflections under them)."""
        w = self.water
        fx = w["fx"]
        c = self._cam
        wm = cls_o == CLS["water"]
        if wm.sum() < 20:
            return out
        feather = cv2.GaussianBlur(wm.astype(np.float32), (0, 0), 2.0)
        idx = np.where(wm)
        u = self.Uo[idx] / c["sc"] + c["x0"]
        v = self.Vo[idx] / c["sc"] + c["y0"]
        dc = np.stack([(u - self.cx) / self.f, -(v - self.cy) / self.f, -np.ones_like(u)], 1)
        dw = dc @ self.R.T
        Ct = self.loc + self.R @ np.array([c["tx"], c["ty"], -c["d"]], np.float32)
        tpar = (self.water_z - Ct[2]) / np.minimum(dw[:, 2], -1e-4)
        xy = Ct[:2] + dw[:, :2] * tpar[:, None]
        Zs = tpar
        Zo[idx] = Zs
        sr = np.zeros(len(u), np.float32)
        sf = np.zeros(len(u), np.float32)
        hi = np.zeros(len(u), np.float32)
        for i, (k, kn, cc, ph, wt) in enumerate(w["comps"]):
            arg = (xy @ k) * kn - kn * cc * T + ph
            cs = np.cos(arg) * wt
            sr += cs * float(k @ w["r2"])
            sf += cs * float(k @ w["f2"])
            if i < 3:
                hi += np.sin(arg + i)
        att = np.clip(fx.get("near", 14.0) / Zs, 0.1, 1.0) * feather[idx]
        G = fx.get("gain", 9.0) * self.H / 1600.0
        du = np.zeros((self.H, self.W), np.float32)
        dv = np.zeros((self.H, self.W), np.float32)
        du[idx] = sr * G * att
        dv[idx] = sf * G * 1.7 * att
        out = cv2.remap(out, self.Uo + du, self.Vo + dv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        px = out[idx]
        st = fx.get("streaks", 0.0)
        if st:
            fl = w["flow"]
            along = xy @ fl
            across = xy @ np.array([-fl[1], fl[0]], np.float32)
            n = NOISE[1][np.mod((across * 22).astype(np.int32), 512),
                         np.mod(((along - fx.get("speed", 1.0) * 1.6 * T) * 5).astype(np.int32), 512)]
            px = px * (1 + (n - 0.5) * st * np.clip(20.0 / Zs, 0.2, 1.0))[:, None]
        spark = np.clip(hi / 3.0 * 1.6 - fx.get("spark_thr", 0.72), 0, 1) ** 2 * att * np.clip((Zs - 7.0) / 12.0, 0, 1)
        g = spark * (0.25 + px.mean(1) * 1.6) * fx.get("spark", 0.5)
        px = px + g[:, None] * np.array(fx.get("spark_col", (1.0, 0.92, 0.8)), np.float32)
        out[idx] = px
        return out

    # ------------------------------------------------------------- wind sway
    def _prep_sway(self):
        fx = self.fx.get("wind")
        self.sway = None
        if not fx:
            return
        mask = (self.cls == CLS["foliage"]) | (self.cls == CLS["cloth"])
        if mask.sum() < 30:
            return
        feather = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 2.5)
        sel = feather > 0.03
        idx = np.where(sel)
        P = self.P[idx]
        Z = self.Z[idx]
        cloth = cv2.GaussianBlur((self.cls == CLS["cloth"]).astype(np.float32), (0, 0), 2.5)[idx]
        amp_m = lerp(fx.get("leaf", 0.05), fx.get("cloth", 0.09), np.clip(cloth * 1.5, 0, 1))
        amp = np.clip(amp_m * self.f / Z, 0.35, fx.get("max_px", 9.0) * self.h / 1600.0)
        wd = np.array(fx.get("dir", (1, 0.2)), np.float32)
        wd /= np.linalg.norm(wd)
        self.sway = dict(idx=idx, s=(P[:, :2] @ wd).astype(np.float32), z=P[:, 2].astype(np.float32),
                         amp=(amp * np.clip(feather[idx] * 1.3, 0, 1)).astype(np.float32),
                         cloth=cloth.astype(np.float32), fx=fx,
                         side=float(np.sign(self.right[:2] @ wd) or 1.0))

    def sway_fields(self, t, du, dv):
        s = self.sway
        om = s["fx"].get("speed", 2.4)
        gust = 0.55 + 0.45 * np.sin(0.7 * t - 0.11 * s["s"])
        a = np.sin(om * t - 0.9 * s["s"] + 0.6 * s["z"]) + 0.45 * np.sin(2.7 * om * t - 2.3 * s["s"] + 1.9 * s["z"])
        d = s["amp"] * (0.35 * s["side"] + a) * gust
        du[s["idx"]] += d
        dv[s["idx"]] += d * (0.15 + 0.45 * s["cloth"]) * np.cos(om * 1.3 * t - 1.4 * s["s"])

    # ------------------------------------------------------------------ rain
    def _prep_rain(self):
        fx = self.fx.get("rain")
        self.rip = None
        if not fx:
            return
        rs = np.random.RandomState(8)
        mask = (self.cls == CLS["ground"]) | (self.cls == CLS["water"])
        ys, xs = np.where(mask & (self.Z < fx.get("ripple_far", 45.0)))
        n = min(len(ys), fx.get("ripples", 260))
        if n == 0:
            return
        # nearer pixels cover more ground: weight the pick toward distance so they spread evenly
        wgt = self.Z[ys, xs] ** 1.5
        pick = rs.choice(len(ys), n, replace=False, p=wgt / wgt.sum())
        ys, xs = ys[pick], xs[pick]
        self.rip = dict(P=self.P[ys, xs].astype(np.float32), ph=rs.uniform(0, 1, n),
                        per=rs.uniform(0.5, 1.1, n), r=rs.uniform(0.12, 0.3, n))

    def draw_ripples(self, t, Zo):
        r = self.rip
        H, W = Zo.shape
        layer = np.zeros((H, W), np.uint8)
        c = self._cam
        Ct = self.loc + self.R @ np.array([c["tx"], c["ty"], -c["d"]], np.float32)
        pc = (r["P"] - Ct) @ self.R
        z = -pc[:, 2]
        U, V, zz = self.proj(pc[:, 0], pc[:, 1], z, rel=True)
        squash = np.clip(np.abs(r["P"][:, 2] - Ct[2]) / np.maximum(np.linalg.norm(r["P"] - Ct, axis=1), 1e-3), 0.06, 1.0)
        age = np.mod(t / r["per"] + r["ph"], 1.0)
        rad = (0.04 + age * r["r"]) * self.f * c["sc"] / np.maximum(zz, 0.3)
        ok = (zz > 0.5) & (U > 0) & (U < W) & (V > 0) & (V < H)
        for i in np.where(ok)[0]:
            rx = rad[i]
            if rx < 0.9 or zz[i] > Zo[int(V[i]), int(U[i])] + 0.6:
                continue
            ry = max(0.6, rx * squash[i])
            val = int(255 * (1 - age[i]) ** 1.5 * min(1.0, 14.0 / zz[i] + 0.35))
            cv2.ellipse(layer, (int(U[i]), int(V[i])), (int(round(rx)), int(round(ry))), 0, 0, 360, val, 1, cv2.LINE_AA)
        return cv2.GaussianBlur(layer, (0, 0), 0.8).astype(np.float32) / 255.0

    # ------------------------------------------------ fog bank (exponential height fog)
    def _tau(self, z0, dirz, dist, d0, H, base):
        k = dist * dirz / H
        k = np.where(np.abs(k) < 1e-3, 1e-3, k)
        return d0 * np.exp(-np.clip((z0 - base) / H, -3, 30)) * dist * (1 - np.exp(-np.clip(k, -12, 60))) / k

    def _prep_hfog(self):
        fx = self.fx.get("hfog")
        self.fog = None
        if not fx:
            return
        dc = np.stack([(self.u - self.cx) / self.f, -(self.v - self.cy) / self.f, -np.ones_like(self.u)], -1)
        ln = np.linalg.norm(dc, axis=-1)
        dw = (dc / ln[..., None]) @ self.R.T
        dist = np.where(self.sky, 9000.0, self.Z * ln).astype(np.float32)
        H, d0, base = fx.get("h", 25.0), fx.get("d", 0.004), fx.get("z0", 0.0)
        tau = self._tau(self.loc[2], dw[..., 2], dist, d0, H, base)
        wm = self.cls == CLS["water"]
        if wm.any() and self.water_z is not None:         # the mirrored part of the path
            d2 = np.clip(getattr(self, 'Zmir', self.Zv) * ln - dist, 0, 6000).astype(np.float32)
            d2 = np.where(wm, np.exp(cv2.GaussianBlur(np.log(d2 + 1), (0, 0), 5)) - 1, d2)
            t2 = self._tau(self.water_z, -dw[..., 2], d2, d0, H, base)
            tau = np.where(wm, tau + t2 * fx.get("mirror", 0.9), tau)
        s = np.clip(dw @ self.sun, 0, 1)
        col = np.array(fx.get("color", (0.72, 0.76, 0.8)), np.float32)
        sc = np.array(fx.get("sun_color", col), np.float32)
        k = (s ** fx.get("sun_pow", 6.0))[..., None].astype(np.float32)
        smp = []
        for q, r in enumerate(fx.get("layers", (35.0, 110.0, 320.0))):
            dd = np.minimum(dist, r)
            smp.append(((self.loc[0] + dw[..., 0] * dd).astype(np.float32), (self.loc[1] + dw[..., 1] * dd).astype(np.float32),
                        (self.loc[2] + dw[..., 2] * dd).astype(np.float32), r))
        self.fog = dict(tau=tau.astype(np.float32), col=(col * (1 - k) + sc * k).astype(np.float32), smp=smp, fx=fx)

    def apply_fog(self, src, T):
        g = self.fog
        fx = g["fx"]
        n = 0.0
        for i, (x, y, z, r) in enumerate(g["smp"]):
            sc = fx.get("scale", 420.0) / r
            n = n + sample_tile(NOISE[2 if i else 0], (x * sc + fx.get("vx", 1.5) * sc * T + 91 * i),
                                (y * sc * 0.8 + z * sc * 2.2 + fx.get("vy", 0.4) * sc * T))
        n = np.clip((n / len(g["smp"]) - 0.5) * fx.get("contrast", 2.6) + 0.5, 0, 1)
        p = fx.get("patch", 0.7)
        F = 1 - np.exp(-g["tau"] * (1 - p + 2 * p * n))
        F = np.minimum(F, fx.get("max", 0.985))[..., None]
        return src * (1 - F) + g["col"] * F

    # ------------------------------------------------------------- falling water
    def _prep_fall(self):
        fx = self.fx.get("fall")
        self.fall = None
        m = self.cls == CLS["fall"]
        if not fx or m.sum() < 50:
            return
        P = self.P
        idx = np.where(m)
        a = (P[..., 0] + 0.6 * P[..., 1])[idx]
        th = np.sqrt(2 * np.clip(fx["top"] - P[..., 2][idx] + 0.6, 0.02, None) / 9.81) * fx.get("slow", 1.0)
        fe = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5)[idx]
        self.fall = dict(idx=idx, a=a.astype(np.float32), th=th.astype(np.float32), fe=np.clip(fe * 1.3 - .3, 0, 1), fx=fx,
                         z=P[..., 2][idx].astype(np.float32))

    def apply_fall(self, src, T):
        g, fx = self.fall, self.fall["fx"]
        a, q = g["a"], g["th"] - T

        def tx(tex, fa, fq, o):
            m = len(a)
            w = 4096
            h = (m + w - 1) // w
            mx, my = np.zeros(h * w, np.float32), np.zeros(h * w, np.float32)
            mx[:m], my[:m] = np.mod(a * fa + o, 512), np.mod(q * fq + o * 3, 512)
            return cv2.remap(tex, mx.reshape(h, w), my.reshape(h, w), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).ravel()[:m]
        n = 0.42 * tx(NOISE[1], 16.0, 46.0, 7) + 0.33 * tx(NOISE[1], 44.0, 110.0, 131) + 0.25 * tx(NOISE[0], 5.0, 30.0, 47)
        n = np.clip((n - 0.5) * fx.get("contrast", 4.2) + 0.5, 0, 1)
        px = src[g["idx"]]
        lum = np.array(fx.get("white", (0.95, 0.97, 0.98)), np.float32)
        k = (g["fe"] * fx.get("amount", 0.75))[:, None]
        tgt = px * (0.84 + 0.55 * n)[:, None]
        w = np.clip(n * 1.5 - 0.62, 0, 1)[:, None]
        tgt = tgt * (1 - w * 0.7) + lum * w * 0.7
        src[g["idx"]] = px * (1 - k) + tgt * k
        return src

    # ------------------------------------------------------ flow map: foam and strands really travel
    def _prep_advect(self):
        """fx.advect = [{cls, v: (x, y, z) m/s, period, [near]}]: the surface texture is carried along
        the projected flow in two overlapping phases, so it moves without ever stretching away."""
        self.adv = []
        for e in self.fx.get("advect", []):
            m = self.cls == CLS[e["cls"]]
            if m.sum() < 50:
                continue
            v = np.array(e["v"], np.float32)
            vc = v @ self.R
            Z = np.maximum(self.Z, 0.5)
            x, y = (self.u - self.cx) / self.f, -(self.v - self.cy) / self.f
            du = self.f * (vc[0] + x * vc[2]) / Z
            dv = -self.f * (vc[1] + y * vc[2]) / Z
            cap = e.get("cap", 60.0) * self.h / 1600.0 / e.get("period", 0.8)
            k = np.minimum(1.0, cap / np.maximum(np.hypot(du, dv), 1e-3))
            fe = cv2.GaussianBlur(cv2.erode(m.astype(np.float32), np.ones((3, 3), np.uint8)), (0, 0), 1.5)
            n = sample_tile(NOISE[0], self.P[..., 0] * 9, self.P[..., 1] * 9 + self.P[..., 2] * 5)
            self.adv.append((m, (du * k).astype(np.float32), (dv * k).astype(np.float32), fe[..., None], n, e.get("period", 0.8)))

    def apply_advect(self, src, T):
        for m, du, dv, fe, n, per in self.adv:
            acc, wsum = 0.0, 0.0
            mf = m.astype(np.float32)
            for ph in (0.0, 0.5):
                a = np.mod(T / per + ph + n * 0.9, 1.0)
                s = (a - 0.5) * per
                mu, mvv = self.u - du * s, self.v - dv * s
                c = cv2.remap(src, mu, mvv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                ok = cv2.remap(mf, mu, mvv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
                w = (1 - np.abs(2 * a - 1)) * np.clip(ok * 4 - 3, 0, 1) + 1e-4 * (ph == 0)
                acc = acc + np.where(ok[..., None] > .75, c, src) * w[..., None]
                wsum = wsum + w
            src = src * (1 - fe) + acc / wsum[..., None] * fe
        return src

    # ------------------------------------------------- soft puffs: spray, chimney smoke, breath of fog
    def _prep_puffs(self):
        fx = self.fx.get("puffs")
        if not fx:
            return
        rs = np.random.RandomState(31)
        sprites = []
        for i in range(6):
            yy, xx = np.mgrid[-1:1:96j, -1:1:96j].astype(np.float32)
            r = np.sqrt(xx * xx + yy * yy)
            n = NOISE[0][i * 60:i * 60 + 96, i * 37:i * 37 + 96]
            n = (n - n.min()) / (n.max() - n.min())
            sprites.append((np.clip(1 - r, 0, 1) ** 1.2 * np.clip(n * 1.7 - 0.15, 0, 1.2)).astype(np.float32))
        em = []
        for e in fx:
            n = e.get("n", 14)
            em.append(dict(e=e, ph=(np.arange(n) + rs.uniform(0, 0.9, n)) / n, jit=rs.uniform(-1, 1, (n, 3)).astype(np.float32),
                           k=rs.randint(0, 6, n), sz=rs.uniform(0.7, 1.35, n), rot=rs.uniform(0, 360, n)))
        self.puffs = (sprites, em)

    def draw_puffs(self, out, Zo, T):
        if not getattr(self, "puffs", None):
            return
        q = 4
        H, W = out.shape[0] // q, out.shape[1] // q
        Zs = cv2.resize(Zo, (W, H), interpolation=cv2.INTER_NEAREST)
        c = self._cam
        Ct = self.loc + self.R @ np.array([c["tx"], c["ty"], -c["d"]], np.float32)
        sprites, em = self.puffs
        acc = np.zeros((H, W), np.float32)
        colr = np.zeros((H, W, 3), np.float32)
        for g in em:
            e = g["e"]
            life = e.get("life", 5.0)
            age = np.mod(T / life + g["ph"], 1.0)
            v = np.array(e.get("v", (0.4, 0, 0.8)), np.float32)
            sp = np.array(e.get("spread", (0.3, 0.3, 0.1)), np.float32)
            P = np.array(e["p"], np.float32) + g["jit"] * sp + v * (age * life)[:, None]
            P[:, 0] += 0.25 * np.sin(T * 0.7 + g["ph"] * 20) * age
            pc = (P - Ct) @ self.R
            U, V, zz = self.proj(pc[:, 0], pc[:, 1], -pc[:, 2])
            s0, s1 = e.get("size", (0.4, 2.0))
            rad = (s0 + (s1 - s0) * age ** 0.7) * g["sz"] * self.f * c["sc"] / np.maximum(zz, 0.5) / q
            al = e.get("a", 0.3) * np.clip(age * 6, 0, 1) * (1 - age) ** 1.3
            col = np.array(e.get("color", (0.85, 0.88, 0.9)), np.float32)
            for i in np.argsort(-zz):
                if zz[i] < 0.6 or rad[i] < 1.5 or rad[i] > 900:
                    continue
                r = int(rad[i]) + 1
                x0, y0 = int(U[i] / q) - r, int(V[i] / q) - r
                X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + 2 * r), min(H, y0 + 2 * r)
                if X1 <= X0 or Y1 <= Y0:
                    continue
                M = cv2.getRotationMatrix2D((48, 48), g["rot"][i] + age[i] * 40, r / 48.0)
                M[0, 2] += r - 48 - (X0 - x0)
                M[1, 2] += r - 48 - (Y0 - y0)
                spz = cv2.warpAffine(sprites[g["k"][i]], M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR)
                soft = max(0.4, rad[i] * q * zz[i] / (self.f * c["sc"]) * 0.6)
                a = spz * al[i] * np.clip((Zs[Y0:Y1, X0:X1] - zz[i]) / soft + 0.5, 0, 1)
                acc[Y0:Y1, X0:X1] = acc[Y0:Y1, X0:X1] * (1 - a) + a
                colr[Y0:Y1, X0:X1] = colr[Y0:Y1, X0:X1] * (1 - a[..., None]) + col * a[..., None]
        A = cv2.resize(cv2.GaussianBlur(acc, (0, 0), 0.8), (out.shape[1], out.shape[0]), interpolation=cv2.INTER_LINEAR)
        K = cv2.resize(cv2.GaussianBlur(colr, (0, 0), 0.8), (out.shape[1], out.shape[0]), interpolation=cv2.INTER_LINEAR)
        out[:] = out * (1 - A[..., None]) + K

    # ------------------------------------------------------------- particles
    def _prep_particles(self):
        self._prep_puffs()
        self.parts = {}
        rs = np.random.RandomState(12)
        RT = self.R.T

        def vol(n, zr, spread=1.25):
            z = rs.uniform(zr[0] ** 0.5, zr[1] ** 0.5, n) ** 2
            hw = self.cx / self.f * spread
            hh = self.cy / self.f * spread
            return np.stack([rs.uniform(-hw, hw, n) * z, rs.uniform(-hh, hh, n) * z, z], 1).astype(np.float32)

        fx = self.fx.get("rain")
        if fx:
            n = fx.get("count", 2600)
            wind = np.array(fx.get("wind", (1.2, 0.0)), np.float32)
            vw = np.array([wind[0], wind[1], -fx.get("fall", 9.0)], np.float32)
            self.parts["rain"] = dict(p=vol(n, fx.get("depth", (1.2, 40.0))), v=RT @ vw,
                                      j=rs.uniform(0.75, 1.25, n).astype(np.float32),
                                      shutter=fx.get("shutter", 0.03), a=fx.get("alpha", 0.55))
        fx = self.fx.get("leaves")
        if fx:
            n = fx.get("count", 90)
            wd = np.array(fx.get("dir", (1, 0.2)), np.float32)
            wd /= np.linalg.norm(wd)
            vw = np.array([wd[0] * fx.get("speed", 6.0), wd[1] * fx.get("speed", 6.0), -0.5], np.float32)
            cols = np.array(fx.get("colors", [[168, 110, 40], [196, 138, 52], [120, 72, 30], [150, 60, 30]]), np.float32)
            self.parts["leaves"] = dict(p=vol(n, fx.get("depth", (1.5, 30.0))), v=RT @ vw,
                                        j=rs.uniform(0.6, 1.4, n).astype(np.float32),
                                        ph=rs.uniform(0, 6.28, n), col=cols[rs.randint(0, len(cols), n)],
                                        size=rs.uniform(0.05, 0.11, n) * fx.get("size", 1.0))
        fx = self.fx.get("dust")
        if fx:
            n = fx.get("count", 260)
            vw = np.array(fx.get("v", (0.25, 0.1, 0.06)), np.float32)
            self.parts["dust"] = dict(p=vol(n, fx.get("depth", (1.0, 22.0))), v=RT @ vw,
                                      ph=rs.uniform(0, 6.28, n), a=fx.get("alpha", 0.7),
                                      col=np.array(fx.get("color", (255, 214, 160)), np.float32))
        fx = self.fx.get("birds")
        if fx:
            n = fx.get("count", 9)
            p = vol(n, fx.get("depth", (35.0, 120.0)), spread=1.0)
            p[:, 1] = np.abs(p[:, 1]) * fx.get("high", 0.6) + p[:, 2] * fx.get("lift", 0.12)
            if fx.get("flock"):
                c = np.array(fx["flock"], np.float32)
                p = c[None, :] + rs.normal(0, 1, (n, 3)).astype(np.float32) * np.array(fx.get("flock_r", (6, 2.5, 5)), np.float32)
            sp = fx.get("speed", 7.0)
            self.parts["birds"] = dict(p=p, v=np.stack([rs.uniform(0.7, 1.2, n) * sp * fx.get("dirx", 1.0),
                                                        rs.uniform(-0.3, 0.3, n), rs.uniform(-0.6, 0.6, n)], 1).astype(np.float32),
                                       ph=rs.uniform(0, 6.28, n), span=rs.uniform(0.55, 0.8, n) * fx.get("span", 1.0),
                                       flap=rs.uniform(5.0, 8.0, n) * fx.get("flap", 1.0))
        fx = self.fx.get("snow")
        if fx:
            n = fx.get("count", 900)
            vw = np.array([fx.get("wind", 0.8), 0.0, -fx.get("fall", 1.3)], np.float32)
            self.parts["snow"] = dict(p=vol(n, fx.get("depth", (1.0, 35.0))), v=RT @ vw,
                                      ph=rs.uniform(0, 6.28, n), a=fx.get("alpha", 0.85))

    def _wrap(self, p, v, t, zr, jit=None, spread=1.25):
        """Advance camera-space points, follow the moving camera and wrap them inside
        the view volume. Returns coordinates relative to the CURRENT camera."""
        c = self._cam
        q = p + v[None, :] * (t * (jit[:, None] if jit is not None else 1.0))
        hw = self.cx / self.f * spread
        hh = self.cy / self.f * spread
        z = zr[0] + np.mod(q[:, 2] - c["d"] - zr[0], zr[1] - zr[0])
        x = (q[:, 0] - c["tx"]) / np.maximum(p[:, 2], 1e-3)
        y = (q[:, 1] - c["ty"]) / np.maximum(p[:, 2], 1e-3)
        x = (np.mod(x + hw, 2 * hw) - hw) * z
        y = (np.mod(y + hh, 2 * hh) - hh) * z
        return x, y, z

    def _solve_warp(self, d, tx, ty):
        """Target pixel -> source pixel for a camera moved by (tx, ty, d) along its own axes.

        For a pure translation the source position of a target ray is linear in the inverse
        source depth q:  p(q) = p_target + q * D.  So each ray is marched through the depth
        map from near to far and stops at the first surface (correct occlusion), then the hit
        is refined by bisection. Rays that end on a depth edge see a place this view never
        rendered (disocclusion): reported in `valid` so the other viewpoint can fill them."""
        if abs(d) < 1e-6 and abs(tx) < 1e-6 and abs(ty) < 1e-6:
            return self.u, self.v, np.ones((self.h, self.w), np.float32)
        Du = -(self.u - self.cx) * d + self.f * tx
        Dv = -(self.v - self.cy) * d - self.f * ty
        q_hi = float(min(self.Qmax * 1.03, 1.0 / max(d + 0.25, 1e-3)))
        maxdisp = q_hi * float(max(np.abs(Du).max(), np.abs(Dv).max()))
        N = int(np.clip(math.ceil(maxdisp / 3.0), 6, 200))
        # coarse march on a half-resolution grid (silhouettes in Qm are grown, so nothing thin
        # slips between the samples), then bisection at full resolution
        uh, vh = self.u[::2, ::2], self.v[::2, ::2]
        Duh, Dvh = Du[::2, ::2], Dv[::2, ::2]
        found = np.zeros(uh.shape, bool)
        lo = np.zeros(uh.shape, np.float32)
        hi = np.full(uh.shape, q_hi, np.float32)
        qp = q_hi
        for i in range(1, N + 1):
            q = q_hi * (1.0 - i / N)
            Qs = cv2.remap(self.Qm, uh + q * Duh, vh + q * Dvh, cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            h = (Qs >= q) & ~found
            lo[h] = q
            hi[h] = qp
            found |= h
            qp = q
            if found.all():
                break
        k3 = np.ones((3, 3), np.uint8)
        lo = cv2.resize(cv2.erode(lo, k3), (self.w, self.h), interpolation=cv2.INTER_NEAREST)
        hi = cv2.resize(cv2.dilate(hi, k3), (self.w, self.h), interpolation=cv2.INTER_NEAREST)
        # the widened bracket may hold more than one crossing: take the nearest surface
        for j in (0.75, 0.5, 0.25):
            mid = lo + (hi - lo) * j
            Qs = cv2.remap(self.Qm, self.u + mid * Du, self.v + mid * Dv, cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            lo = np.where(Qs >= mid, np.maximum(lo, mid), lo)
        for _ in range(7):
            mid = (lo + hi) * 0.5
            Qs = cv2.remap(self.Qm, self.u + mid * Du, self.v + mid * Dv, cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            ins = Qs >= mid
            lo = np.where(ins, mid, lo)
            hi = np.where(ins, hi, mid)
        us = self.u + lo * Du
        vs = self.v + lo * Dv
        Qt = cv2.remap(self.Q, us, vs, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=-1)
        Ed = cv2.remap(self.Edge, us, vs, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=1)
        ok = (Qt >= 0) & (np.abs(Qt - lo) < 0.12 * lo + 4e-4) & (Ed < 0.5)
        return us, vs, ok.astype(np.float32)

    # ------------------------------------------------------------- one frame
    def pose(self, t):
        sd = self.sd
        k = smooth(t / max(sd["dur"], 1e-3))
        mv = sd.get("move", {})
        return (lerp(*mv.get("dolly", (0, 0)), k), lerp(*mv.get("truck", (0, 0)), k),
                lerp(*mv.get("pedestal", (0, 0)), k), lerp(*mv.get("zoom", (1.05, 1.05)), k), k)

    def frame(self, t, T, rel=(0.0, 0.0, 0.0)):
        """Returns (image, depth, validity) at output size for the camera pose of time t.
        rel = (tx, ty, d) of THIS view's own camera relative to the shot's first view."""
        sd, fx = self.sd, self.fx
        d, tx, ty, zoom, k = self.pose(t)
        tx, ty, d = tx - rel[0], ty - rel[1], d - rel[2]

        src = self.B
        skyp = self.skyplate
        if self.B2 is not None:
            m0, m1 = sd.get("mix", (0.3, 0.7))
            a = smooth((t / sd["dur"] - m0) / max(m1 - m0, 1e-3))
            src = self.B * (1 - a) + self.B2 * a
            if skyp is not None and self.sky2 is not None:
                skyp = skyp * (1 - a) + self.sky2 * a
        # --- sky drift (clouds move with the wind)
        sk = fx.get("sky")
        if sk and skyp is not None:
            sp = sk.get("speed", 10.0) * self.w / 900.0
            zf = 1.0 / sk.get("zoom", 1.08)
            mx = (self.u - self.cx) * zf + self.cx + sp * (T - sk.get("t0", 0.0)) * zf + sk.get("ox", 0.0)
            my = (self.v - self.cy) * zf + self.cy - self.h * (1 - zf) * 0.45
            drift = cv2.remap(skyp, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            src = src * (1 - self.m_sky) + drift * self.m_sky

        # --- wind in leaves and cloth (attached to real surfaces: done before the warp)
        if self.sway is not None:
            du = np.zeros((self.h, self.w), np.float32)
            dv = np.zeros((self.h, self.w), np.float32)
            self.sway_fields(T, du, dv)
            src = cv2.remap(src, self.u + du, self.v + dv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        else:
            src = src.copy()

        # --- cloud shadows sweeping over the town (sun through moving cloud)
        cs = fx.get("cloud_shadow")
        if cs:
            sc = cs.get("scale", 2.2)
            n = sample_tile(NOISE[0], self.P[..., 0] * sc + cs.get("vx", 9.0) * T + 80,
                            self.P[..., 1] * sc + cs.get("vy", 3.0) * T)
            n = np.clip((n - 0.5) * cs.get("contrast", 3.0), -1, 1)
            gain = 1 + n * cs.get("amount", 0.16)
            gain = np.where(self.sky | (self.cls == CLS["emissive"]), 1.0, gain)
            src *= gain[..., None]
            warm = np.clip(n, 0, 1)[..., None] * cs.get("warm", 0.05)
            src[..., 0] += warm[..., 0] * (~self.sky)
            src[..., 2] -= warm[..., 0] * 0.6 * (~self.sky)

        if self.adv:
            src = self.apply_advect(src, T)
        if self.fall is not None:
            src = self.apply_fall(src, T)
        # --- haze / mist drifting through the depth
        hz = fx.get("haze")
        if hz:
            F = 1 - np.exp(-self.Z / hz.get("vis", 400.0))
            F = np.where(self.sky, 0.0, F)
            n = sample_tile(NOISE[2], self.P[..., 0] * 1.4 + hz.get("vx", 6.0) * T,
                            self.P[..., 2] * 3.0 + self.P[..., 1] * 0.8 + 2.0 * T)
            F = np.clip(F * (hz.get("base", 0.75) + hz.get("patch", 0.6) * n), 0, 0.92) * hz.get("amount", 1.0)
            # low mist hugging the water / street
            lm = hz.get("low")
            if lm:
                hgt = np.clip(1 - (self.P[..., 2] - lm.get("z0", 0.0)) / lm.get("h", 4.0), 0, 1)
                F = np.clip(F + hgt * n * lm.get("amount", 0.35) * np.clip(self.Z / lm.get("from", 25.0), 0, 1) * (~self.sky), 0, 0.92)
            col = np.array(hz.get("color", self.haze_col), np.float32)
            src = src * (1 - F[..., None]) + col * F[..., None]

        if self.fog is not None:
            src = self.apply_fog(src, T)

        # --- the sun itself (in frame): disc, glow that bleeds over the skyline, moving rays
        sn = fx.get("sun")
        if sn:
            sc = self.R.T @ self.sun
            if sc[2] < -0.05:
                su = self.cx + self.f * sc[0] / -sc[2]
                sv = self.cy - self.f * sc[1] / -sc[2]
                rr = np.sqrt((self.u - su) ** 2 + (self.v - sv) ** 2) / self.h
                skyv = cv2.GaussianBlur(self.sky.astype(np.float32), (0, 0), 6)
                col = np.array(sn.get("color", (1.0, 0.72, 0.42)), np.float32)
                br = 1 + 0.05 * math.sin(T * 1.7)
                disc = np.exp(-(rr / sn.get("size", 0.012)) ** 2) * 1.3 * skyv
                glow = (np.exp(-(rr / 0.06) ** 2) * 0.42 + 0.12 / (1 + (rr / 0.14) ** 2)) * (0.3 + 0.7 * skyv)
                # rays: light that gets past the skyline, smeared away from the sun
                q = 4
                hs, ws = self.h // q, self.w // q
                n = sample_tile(NOISE[0], self.u[::q, ::q] * 0.35 + 30 * T, self.v[::q, ::q] * 0.35 + 6 * T)
                src0 = cv2.resize(skyv, (ws, hs)) * np.exp(-(cv2.resize(rr, (ws, hs)) / 0.3) ** 2) * (0.35 + 1.3 * n[:hs, :ws])
                acc = np.zeros_like(src0)
                steps = 18
                for i in range(steps):
                    sc_ = 1.0 + 0.75 * i / steps
                    Mx = np.float32([[sc_, 0, su / q * (1 - sc_)], [0, sc_, sv / q * (1 - sc_)]])
                    acc += cv2.warpAffine(src0, Mx, (ws, hs), flags=cv2.INTER_LINEAR) * (1 - i / steps)
                rays = cv2.resize(acc / steps * 0.7, (self.w, self.h), interpolation=cv2.INTER_LINEAR)
                add = (disc + glow * sn.get("glow", 1.0) + rays * sn.get("rays", 0.9)) * br
                src = src + add[..., None] * col

        # --- light shafts from the sun side
        sh = fx.get("shafts")
        if sh:
            Lc = self.R.T @ (-self.sun)
            dx, dy = float(Lc[0]), float(-Lc[1])
            nrm = math.hypot(dx, dy) or 1.0
            dx, dy = dx / nrm, dy / nrm
            along = ((self.u - self.cx) * dx + (self.v - self.cy) * dy) / self.h
            across = (-(self.u - self.cx) * dy + (self.v - self.cy) * dx) / self.h
            n = sample_tile(NOISE[1], across * 300 + 8 * T, np.full_like(across, 40.0) + 3 * T)
            beams = np.clip((n - 0.45) * 3.0, 0, 1)
            fade = np.clip(0.75 - along * sh.get("reach", 1.1), 0, 1) ** 1.5
            depth = np.clip(self.Z / sh.get("from", 30.0), 0.15, 1.0) * np.where(self.sky, sh.get("sky", 0.45), 1.0)
            br = 0.8 + 0.2 * math.sin(T * 0.9)
            add = (beams * fade * depth * sh.get("amount", 0.14) * br)[..., None]
            src += add * np.array(sh.get("color", (1.0, 0.78, 0.5)), np.float32)

        # --- parallax camera: solve target pixel -> source pixel by continuation from the
        # previous frame (a plain fixed point diverges once the dolly passes the near ground)
        us, vs, valid_src = self._solve_warp(d, tx, ty)
        # crop + handheld drift, straight to output size
        shk = sd.get("shake", 1.0) * self.h / 1600.0
        ox = (math.sin(T * 1.13) * 2.2 + math.sin(T * 2.71 + 1) * 1.1) * shk
        oy = (math.sin(T * 0.97 + 2) * 1.8 + math.sin(T * 2.33) * 0.9) * shk
        sx = np.linspace(-0.5, 0.5, self.W, dtype=np.float32) * (self.w / zoom) + self.cx + ox
        sy = np.linspace(-0.5, 0.5, self.H, dtype=np.float32) * (self.h / zoom) + self.cy + oy
        gx, gy = np.meshgrid(sx, sy)
        mu = cv2.remap(us, gx, gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        mvv = cv2.remap(vs, gx, gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out = cv2.remap(src, mu, mvv, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        Zo = cv2.remap(self.Zv, mu, mvv, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE) - d
        valid = cv2.remap(valid_src, gx, gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        valid = cv2.GaussianBlur(cv2.erode(valid, np.ones((3, 3), np.uint8)), (0, 0), 1.2)
        sc = self.W / (self.w / zoom)          # source px -> output px
        self._cam = dict(d=d, tx=tx, ty=ty, sc=sc, x0=self.cx + ox - self.w / zoom / 2,
                         y0=self.cy + oy - self.h / zoom / 2)

        cls_o = cv2.remap(self.cls, mu, mvv, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
        return out, Zo, valid, cls_o

    def post(self, out, Zo, cls_o, T):
        fx = self.fx
        if self.water is not None:
            out = self.water_post(out, cls_o, Zo, T)
        if self.rip is not None:
            rl = self.draw_ripples(T, Zo)
            out += rl[..., None] * (0.1 + 0.9 * out) * fx["rain"].get("ripple_gain", 0.9)
        bl = fx.get("bloom", 0.35)
        if bl:
            small = cv2.resize(out, (self.W // 4, self.H // 4), interpolation=cv2.INTER_AREA)
            hi = np.clip(small - 0.72, 0, 1)
            g = cv2.GaussianBlur(hi, (0, 0), 7) + 0.5 * cv2.GaussianBlur(hi, (0, 0), 22)
            out += cv2.resize(g, (self.W, self.H), interpolation=cv2.INTER_LINEAR) * bl * (1 + 0.06 * math.sin(T * 5.1))
        self.particles(out, Zo, T)
        return out

    def proj(self, x, y, z, rel=True):
        """Camera-space point -> output pixel. rel=True: already relative to the moved camera."""
        c = self._cam
        zz = z if rel else z - c["d"]
        u = self.cx + self.f * (x - (0 if rel else c["tx"])) / np.maximum(zz, 1e-3)
        v = self.cy - self.f * (y - (0 if rel else c["ty"])) / np.maximum(zz, 1e-3)
        return (u - c["x0"]) * c["sc"], (v - c["y0"]) * c["sc"], zz

    def particles(self, out, Zo, T):
        H, W = out.shape[:2]
        self.draw_puffs(out, Zo, T)

        def visible(U, V, zz, pad=0):
            ok = (zz > 0.4) & (U >= pad) & (U < W - pad) & (V >= pad) & (V < H - pad)
            ui = np.clip(U.astype(np.int32), 0, W - 1)
            vi = np.clip(V.astype(np.int32), 0, H - 1)
            return ok & (zz < Zo[vi, ui] + 0.3), ui, vi

        P = self.parts.get("rain")
        if P is not None:
            zr = self.fx["rain"].get("depth", (1.2, 40.0))
            x, y, z = self._wrap(P["p"], P["v"], T, zr, P["j"])
            U, V, zz = self.proj(x, y, z)
            vel = P["v"] * P["shutter"]
            U2, V2, _ = self.proj(x - vel[0] * P["j"], y - vel[1] * P["j"], z - vel[2] * P["j"])
            ok, ui, vi = visible(U, V, zz)
            small = cv2.resize(out, (W // 8, H // 8), interpolation=cv2.INTER_AREA).mean(2)
            lum = cv2.GaussianBlur(small, (0, 0), 3)
            lv = lum[np.clip(vi // 8, 0, H // 8 - 1), np.clip(ui // 8, 0, W // 8 - 1)]
            layer = np.zeros((H, W), np.uint8)
            inten = np.clip((0.22 + 1.5 * lv) * np.clip(7.0 / zz, 0.25, 1.0), 0, 1) * P["a"]
            thick = np.where(zz < 2.2, 2, 1)
            for b in range(4):
                for th in (1, 2):
                    sel = ok & (thick == th) & (inten >= b * 0.25) & (inten < (b + 1) * 0.25 + (b == 3))
                    if not sel.any():
                        continue
                    pts = np.stack([np.stack([U[sel], V[sel]], 1), np.stack([U2[sel], V2[sel]], 1)], 1)
                    cv2.polylines(layer, list(np.rint(pts * 4).astype(np.int32)), False,
                                  int(255 * (b + 0.6) / 4), th, cv2.LINE_AA, 2)
            lay = cv2.GaussianBlur(layer, (0, 0), 0.6).astype(np.float32) / 255.0
            out += lay[..., None] * np.array(self.fx["rain"].get("color", (0.78, 0.84, 0.95)), np.float32)

        P = self.parts.get("snow")
        if P is not None:
            zr = self.fx["snow"].get("depth", (1.0, 35.0))
            x, y, z = self._wrap(P["p"], P["v"], T, zr)
            x = x + 0.25 * np.sin(T * 1.3 + P["ph"])
            U, V, zz = self.proj(x, y, z)
            ok, ui, vi = visible(U, V, zz)
            fxs = self.fx["snow"]
            focus = fxs.get("focus", 9.0)
            size = fxs.get("size", 0.011) * (0.6 + 0.8 * ((P["ph"] * 7.3) % 1.0))
            core = size * self.f * self._cam["sc"] / zz
            coc = np.clip(np.abs(1 / zz - 1 / focus) * fxs.get("aperture", 16.0) * H / 1920.0, 0, 22)
            vel = P["v"] * fxs.get("shutter", 0.02)
            U2, V2, _ = self.proj(x - vel[0], y - vel[1], z - vel[2])
            lum = cv2.GaussianBlur(cv2.resize(out, (W // 16, H // 16), interpolation=cv2.INTER_AREA), (0, 0), 6)
            lum = cv2.resize(lum, (W, H), interpolation=cv2.INTER_LINEAR)
            fl = np.array(fxs.get("color", (0.55, 0.6, 0.68)), np.float32) + lum * fxs.get("pickup", 0.8)
            for lo_, hi_, sg in ((0, 1.6, 0.7), (1.6, 5, 2.0), (5, 99, 5.0)):
                sel = ok & (coc >= lo_) & (coc < hi_)
                if not sel.any():
                    continue
                layer = np.zeros((H, W), np.uint8)
                for i in np.where(sel)[0]:
                    R = max(0.7, core[i] + coc[i] * 0.55)
                    al = min(1.0, (core[i] / R) ** 2 * 1.5 + 0.05) * min(1.0, core[i] / 0.7 + 0.25)
                    p0, p1 = (int(U[i] * 8), int(V[i] * 8)), (int(U2[i] * 8), int(V2[i] * 8))
                    if R < 1.6:
                        cv2.line(layer, p0, p1, int(255 * al), max(1, int(round(R * 1.6))), cv2.LINE_AA, 3)
                    else:
                        cv2.circle(layer, p0, int(R * 8), int(255 * al), -1, cv2.LINE_AA, 3)
                lay = (cv2.GaussianBlur(layer, (0, 0), sg).astype(np.float32) / 255.0 * P["a"])[..., None]
                out[:] = out * (1 - lay) + np.clip(fl, 0, 1) * lay

        P = self.parts.get("dust")
        if P is not None:
            zr = self.fx["dust"].get("depth", (1.0, 22.0))
            x, y, z = self._wrap(P["p"], P["v"], T, zr)
            x = x + 0.12 * np.sin(T * 0.8 + P["ph"])
            y = y + 0.1 * np.sin(T * 0.6 + P["ph"] * 1.7)
            U, V, zz = self.proj(x, y, z)
            ok, ui, vi = visible(U, V, zz)
            layer = np.zeros((H, W), np.uint8)
            tw = 0.5 + 0.5 * np.sin(T * 2.2 + P["ph"] * 3)
            rad = np.clip(0.006 * self.f * self._cam["sc"] / zz, 0.6, 3.2)
            for i in np.where(ok)[0]:
                cv2.circle(layer, (int(U[i] * 4), int(V[i] * 4)), int(rad[i] * 4), int(255 * tw[i] * min(1.0, 0.25 + 1.6 / zz[i])), -1, cv2.LINE_AA, 2)
            lay = cv2.GaussianBlur(layer, (0, 0), 1.4).astype(np.float32) / 255.0 * P["a"]
            out += lay[..., None] * P["col"] / 255.0

        P = self.parts.get("leaves")
        if P is not None:
            zr = self.fx["leaves"].get("depth", (1.5, 30.0))
            x, y, z = self._wrap(P["p"], P["v"], T, zr, P["j"])
            y = y + 0.5 * np.sin(T * 1.7 * P["j"] + P["ph"])
            x = x + 0.3 * np.sin(T * 2.3 + P["ph"] * 2)
            U, V, zz = self.proj(x, y, z)
            ok, ui, vi = visible(U, V, zz, pad=-40)
            col = np.zeros((H, W, 3), np.uint8)
            al = np.zeros((H, W), np.uint8)
            for i in np.where(ok)[0]:
                s = P["size"][i] * self.f * self._cam["sc"] / zz[i]
                if s < 0.8:
                    continue
                ang = T * 4.0 * P["j"][i] + P["ph"][i]
                ax = (max(1, int(s * 4)), max(1, int(s * 4 * (0.25 + 0.7 * abs(math.sin(ang * 0.7))))))
                c = tuple(int(v) for v in P["col"][i])
                cv2.ellipse(col, (int(U[i] * 4), int(V[i] * 4)), ax, math.degrees(ang), 0, 360, c, -1, cv2.LINE_AA, 2)
                cv2.ellipse(al, (int(U[i] * 4), int(V[i] * 4)), ax, math.degrees(ang), 0, 360, 255, -1, cv2.LINE_AA, 2)
            a = (cv2.GaussianBlur(al, (0, 0), 0.8).astype(np.float32) / 255.0)[..., None]
            shade = 0.35 + 0.9 * cv2.resize(cv2.resize(out, (W // 8, H // 8)).mean(2), (W, H))[..., None]
            out[:] = out * (1 - a) + (col.astype(np.float32) / 255.0) ** 2.2 * shade * a

        P = self.parts.get("birds")
        if P is not None:
            fxb = self.fx["birds"]
            q = P["p"] + P["v"] * (T - fxb.get("t0", 0.0))
            x, y, z = q[:, 0], q[:, 1] + 0.6 * np.sin(T * 0.9 + P["ph"]), q[:, 2]
            U, V, zz = self.proj(x, y, z, rel=False)
            ok, ui, vi = visible(U, V, zz, pad=-60)
            layer = np.zeros((H, W), np.uint8)
            for i in np.where(ok)[0]:
                s = P["span"][i] * self.f * self._cam["sc"] / zz[i]
                if s < 1.5:
                    continue
                fl = math.sin(T * P["flap"][i] + P["ph"][i])
                up = s * (0.15 + 0.5 * fl)
                dirx = 1 if P["v"][i, 0] >= 0 else -1
                c = np.array([U[i], V[i]])
                pts = np.array([c + (-s, -up), c + (-s * 0.45, -up * 0.75 - s * 0.08), c + (0, 0),
                                c + (s * 0.45, -up * 0.75 - s * 0.08), c + (s, -up)])
                th = max(1, int(round(s * 0.16)))
                cv2.polylines(layer, [np.rint(pts * 4).astype(np.int32)], False, 255, th, cv2.LINE_AA, 2)
                cv2.ellipse(layer, (int(c[0] * 4), int(c[1] * 4)), (max(1, int(s * 0.34 * 4)), max(1, int(s * 0.11 * 4))),
                            0, 0, 360, 255, -1, cv2.LINE_AA, 2)
                cv2.circle(layer, (int((c[0] + dirx * s * 0.32) * 4), int((c[1] - s * 0.03) * 4)), max(1, int(s * 0.1 * 4)), 255, -1, cv2.LINE_AA, 2)
            a = (layer.astype(np.float32) / 255.0)[..., None] * fxb.get("alpha", 0.9)
            out[:] = out * (1 - a) + np.array(fxb.get("color", (0.05, 0.05, 0.07)), np.float32) * a


def finish(img, T, vign, rs, grade=None, grain=0.028):
    if grade:
        img = img * np.array(grade.get("gain", (1, 1, 1)), np.float32)
        c = grade.get("contrast", 1.0)
        if c != 1.0:
            img = (img - 0.5) * c + 0.5
        s = grade.get("sat", 1.0)
        if s != 1.0:
            l = img.mean(2, keepdims=True)
            img = l + (img - l) * s
    img = img * vign
    g = rs.randn(img.shape[0] // 2, img.shape[1] // 2).astype(np.float32)
    g = cv2.resize(g, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    img = img + g[..., None] * grain * (0.35 + 0.65 * (1 - np.clip(img.mean(2, keepdims=True), 0, 1)))
    return np.clip(img, 0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--mp4", default="")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--resume", action="store_true", help="skip frames that already exist")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    base = os.path.join(os.path.dirname(os.path.abspath(a.spec)), spec["renders"])
    fps = spec.get("fps", 30)
    W, H = [int(v * a.scale) for v in spec.get("size", (1080, 1920))]
    os.makedirs(a.out, exist_ok=True)
    shots, t0 = [], 0.0
    for sd in spec["shots"]:
        shots.append((t0, sd))
        t0 += sd["dur"]
    total = t0
    xf = spec.get("xfade", 0.3)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.72)) ** 2)
    vign = (1 - np.clip(r - 0.45, 0, 1) ** 2 * spec.get("vignette", 0.9))[..., None]
    rs = np.random.RandomState(1)
    cache = {}

    class Pair:
        def __init__(self, sd):
            self.a = Shot(base, sd, (W, H), fps)
            self.b = Shot(base, sd, (W, H), fps, second=True) if self.a.off_b and not sd.get('single') else None

        def frame(self, t, T):
            img, Zo, va, cl = self.a.frame(t, T)
            if self.b is not None:
                # blend by where the camera is between the two rendered viewpoints
                d_, tx_, ty_ = self.a.pose(t)[:3]
                ob = np.array(self.a.off_b, np.float32)
                k = float(np.clip((tx_ * ob[0] + ty_ * ob[1] + d_ * ob[2]) / max(float(ob @ ob), 1e-6), 0, 1))
                ib, Zb, vb, clb = self.b.frame(t, T, rel=self.a.off_b)
                wa = (1 - k) * va + 1e-3
                wb = k * vb + 1e-3 * (1 - va)
                # each view fills what the other cannot see
                wa = np.where(va < 0.5, wa * 0.02, wa)
                wb = np.where(vb < 0.5, wb * 0.02, wb)
                w = wb / (wa + wb)
                img = img * (1 - w[..., None]) + ib * w[..., None]
                Zo = np.where(w > 0.5, Zb, Zo)
                cl = np.where(w > 0.5, clb, cl)
            return self.a.post(img, Zo, cl, T)

    def get(i):
        if i not in cache:
            for k in list(cache):
                if abs(k - i) > 1:
                    del cache[k]
            cache[i] = Pair(shots[i][1])
        return cache[i]

    times = ([float(x) for x in a.only.split(",")] if a.only
             else [i / fps for i in range(0, int(round(total * fps)), 2 if a.preview else 1)])
    for n, T in enumerate(times):
        if a.resume and not a.only and os.path.exists(os.path.join(a.out, f"f_{int(round(T * fps)):05d}.jpg")):
            continue
        i = max(j for j, (s, _) in enumerate(shots) if s <= T + 1e-6)
        s0, sd = shots[i]
        img = get(i).frame(T - s0, T)
        # dissolve into the next shot (its clock starts before its cut)
        end = s0 + sd["dur"]
        x = sd.get("xfade", xf)
        if i + 1 < len(shots) and x > 0 and T > end - x:
            nxt = get(i + 1).frame(T - end, T)
            k = smooth((T - (end - x)) / x)
            img = img * (1 - k) + nxt * k
        img = finish(img, T, vign, rs, spec.get("grade"), spec.get("grain", 0.028))
        name = f"t_{T:06.2f}.jpg" if a.only else f"f_{int(round(T * fps)):05d}.jpg"
        cv2.imwrite(os.path.join(a.out, name), cv2.cvtColor((img * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR),
                    [cv2.IMWRITE_JPEG_QUALITY, 93])
        if n % 30 == 0:
            print(f"frame {n + 1}/{len(times)} t={T:.2f}", flush=True)
    if a.mp4 and not a.only:
        step = 2 if a.preview else 1
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps / step), "-pattern_type", "glob",
                        "-i", os.path.join(a.out, "f_*.jpg"), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                        "-pix_fmt", "yuv420p", a.mp4], check=True)
    json.dump(dict(total=total, fps=fps, frames=int(round(total * fps))), open(os.path.join(a.out, "bg.json"), "w"))
    print("done", total)


if __name__ == "__main__":
    main()
