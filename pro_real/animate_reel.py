"""
Aethera AI · animated PRO_REAL reel (2.5D, every frame moves).

All 8 PRO_REAL features live in motion:
  1 model · 2 base colour · 3 texture · 4 shading   -> layers build up with scan wipes
                                                       while the camera keeps dollying
  5 lighting  -> night falls, neon sign flickers on, street lamp breathes
  6 fog       -> drifting volumetric fog lit by the practicals
  7 rain      -> falling streaks (glow near lights), splashes, puddle ripples
  8 post      -> bloom, grade, vignette, chromatic fringe, live film grain
Camera: depth-based parallax dolly + lateral glide from the Blender depth pass.

    python3 pro_real/animate_reel.py r11_kafic_3d
needs pro_real/renders/<key>/stage_0..6 + aux.png (scripts/aux_pass.py)
"""
import argparse
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "scripts"))
import make_reel as MR  # noqa: E402  (text / pill / progress helpers, fonts)

W, H, FPS = 1080, 1920, 30
F_SRC = 640.0            # focal length in source pixels (18 mm lens, 36 mm sensor, 1280 px)
STEP_NAMES = None


def dur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                          "format=duration", "-of", "csv=p=0", path]))


def smoothstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def load_stage(d, k):
    f = next(x for x in os.listdir(d) if x.startswith(f"stage_{k}_") and x.endswith(".png"))
    a = cv2.imread(os.path.join(d, f), cv2.IMREAD_UNCHANGED)
    a = cv2.cvtColor(a, cv2.COLOR_BGR2RGB).astype(np.float32)
    return a / (65535.0 if a.max() > 255 else 255.0)


# ---------------------------------------------------------------------------
# camera: 2.5D dolly from the depth pass
# ---------------------------------------------------------------------------

class Camera:
    def __init__(self, aux, total, crop=1.045):
        sh, sw = aux.shape[:2]
        self.sw, self.sh = sw, sh
        depth = aux[..., 2] * 60.0
        depth[depth <= 0.01] = 1000.0
        depth = cv2.erode(depth, np.ones((5, 5), np.uint8))      # nearer wins at edges
        self.depth = depth
        self.total = total
        s = sw / W / crop
        xs = (np.arange(W, dtype=np.float32) - W / 2 + 0.5) * s
        ys = (np.arange(H, dtype=np.float32) - H / 2 + 0.5) * s
        self.un, self.vn = np.meshgrid(xs, ys)
        self.cx, self.cy = sw / 2, sh / 2
        self.Z0 = cv2.remap(depth, self.un + self.cx, self.vn + self.cy, cv2.INTER_NEAREST)

    def pose(self, t):
        k = t / self.total
        d = 0.6 * (0.1 + 0.9 * smoothstep(k * 1.05))
        tx = -0.28 + 0.56 * smoothstep(k)
        ty = 0.10 * math.sin(2 * math.pi * k) + 0.012 * math.sin(t * 2.3)
        tx += 0.01 * math.sin(t * 1.7)
        return d, tx, ty

    def maps(self, t):
        d, tx, ty = self.pose(t)
        Z = np.maximum(self.Z0, d + 0.9)
        xo = (self.un * (Z - d) + F_SRC * tx) / Z
        yo = (self.vn * (Z - d) - F_SRC * ty) / Z
        # one refinement with the depth found at the first guess
        Z1 = cv2.remap(self.depth, xo + self.cx, yo + self.cy, cv2.INTER_NEAREST)
        Z1 = np.maximum(np.minimum(Z1, Z * 1.6), d + 0.9)
        xo = (self.un * (Z1 - d) + F_SRC * tx) / Z1
        yo = (self.vn * (Z1 - d) - F_SRC * ty) / Z1
        return (xo + self.cx).astype(np.float32), (yo + self.cy).astype(np.float32)


def warp(img, mx, my, interp=cv2.INTER_LINEAR):
    return cv2.remap(img, mx, my, interp, borderMode=cv2.BORDER_REFLECT)


# ---------------------------------------------------------------------------
# effects
# ---------------------------------------------------------------------------

def light_map(img):
    small = cv2.resize(img, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
    lum = small @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    lum = cv2.GaussianBlur(lum, (0, 0), 6)
    lm = np.clip((lum - 0.08) * 2.2, 0, 1) ** 1.3
    return cv2.resize(lm, (W, H), interpolation=cv2.INTER_LINEAR)


class Fog:
    def __init__(self, seed):
        rs = np.random.RandomState(seed)
        self.n1 = cv2.GaussianBlur(rs.rand(96, 160).astype(np.float32), (0, 0), 3)
        self.n2 = cv2.GaussianBlur(rs.rand(160, 240).astype(np.float32), (0, 0), 2.5)
        for n in (self.n1, self.n2):
            n -= n.min()
            n /= n.max()

    def layer(self, t):
        def scroll(n, vx, vy, scale):
            h, w = n.shape
            ox, oy = (t * vx) % w, (t * vy) % h
            m = np.float32([[1, 0, -ox], [0, 1, -oy]])
            s = cv2.warpAffine(n, m, (w, h), borderMode=cv2.BORDER_WRAP)
            return cv2.resize(s, (int(W * scale), int(H * scale)))[:H, :W]
        a = scroll(self.n1, 6.0, 0.8, 1.0)
        b = scroll(self.n2, -9.0, 1.5, 1.0)
        return np.clip(0.6 * a + 0.4 * b, 0, 1)


class Rain:
    def __init__(self, seed, n=1500):
        rs = np.random.RandomState(seed)
        self.rs = rs
        self.n = n
        self.z = rs.uniform(1.4, 11.0, n).astype(np.float32)
        self.x = rs.uniform(-80, W + 80, n).astype(np.float32)
        self.y0 = rs.uniform(0, H, n).astype(np.float32)
        self.speed = (5200.0 / self.z) * rs.uniform(0.85, 1.15, n)
        self.length = np.clip(self.speed / 30.0 * 0.9, 18, 260)
        self.width = np.clip(4.0 / self.z, 1, 3).astype(int)
        self.bright = np.clip(1.6 / np.sqrt(self.z), 0.25, 1.0)
        self.wind = 0.10
        self.splash = []
        self.ripples = []

    def streaks(self, t):
        lay = np.zeros((H, W), np.float32)
        y = (self.y0 + self.speed * t) % (H + 300) - 150
        for i in range(self.n):
            x0, y0_ = self.x[i] + self.wind * y[i], y[i]
            L = self.length[i]
            cv2.line(lay, (int(x0), int(y0_)), (int(x0 - self.wind * L), int(y0_ - L)),
                     float(self.bright[i]), int(self.width[i]), cv2.LINE_AA)
        return cv2.GaussianBlur(lay, (0, 0), 0.8)

    def ground_fx(self, t, dt, ground, refl):
        """splashes + ripple rings, positions picked on the visible ground."""
        rs = self.rs
        lay = np.zeros((H, W), np.float32)
        for _ in range(9):                       # new splashes per frame
            x, y = rs.randint(0, W), rs.randint(int(H * 0.55), H)
            if ground[y, x]:
                self.splash.append([x, y, t])
        for _ in range(2):                       # new ripples per frame
            x, y = rs.randint(0, W), rs.randint(int(H * 0.55), H)
            if ground[y, x] and refl[y, x] > 0.18:
                self.ripples.append([x, y, t])
        self.splash = [s for s in self.splash if t - s[2] < 0.16]
        self.ripples = [r for r in self.ripples if t - r[2] < 0.9]
        for x, y, t0 in self.splash:
            a = 1.0 - (t - t0) / 0.16
            sc = 0.6 + 0.8 * (y - H * 0.55) / (H * 0.45)
            cv2.ellipse(lay, (x, y), (int(7 * sc), int(3 * sc)), 0, 180, 360, 0.9 * a, 1,
                        cv2.LINE_AA)
            cv2.line(lay, (x, y - 1), (x - 2, y - int(9 * sc * a)), 0.8 * a, 1, cv2.LINE_AA)
            cv2.line(lay, (x + 3, y - 1), (x + 5, y - int(7 * sc * a)), 0.7 * a, 1, cv2.LINE_AA)
        for x, y, t0 in self.ripples:
            k = (t - t0) / 0.9
            sc = 0.5 + 1.2 * (y - H * 0.55) / (H * 0.45)
            rx = int(4 + 40 * sc * k)
            cv2.ellipse(lay, (x, y), (rx, max(1, int(rx * 0.32))), 0, 0, 360,
                        0.55 * (1 - k), 1, cv2.LINE_AA)
            if k > 0.25:
                r2 = int(rx * 0.6)
                cv2.ellipse(lay, (x, y), (r2, max(1, int(r2 * 0.32))), 0, 0, 360,
                            0.35 * (1 - k), 1, cv2.LINE_AA)
        return lay


def neon_level(t, t_on):
    """Flicker-on sequence starting at t_on, then a steady neon with faint buzz."""
    if t < t_on:
        return 0.0
    s = t - t_on
    seq = [(0.0, 0.0), (0.08, 1.0), (0.14, 0.05), (0.22, 0.9), (0.27, 0.1), (0.36, 1.0),
           (0.5, 0.35), (0.56, 1.0)]
    lv = 1.0
    for st, v in seq:
        if s >= st:
            lv = v
    if s > 0.6:
        lv = 0.96 + 0.04 * math.sin(t * 90) * math.sin(t * 7.3)
    return lv


def post(img, strength, t, seed_rs):
    if strength <= 0:
        return img
    # bloom from highlights
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    hi = np.clip(small - 0.72, 0, None)
    bloom = cv2.GaussianBlur(hi, (0, 0), 8) * 0.9 + cv2.GaussianBlur(hi, (0, 0), 24) * 0.6
    img = img + cv2.resize(bloom, (W, H)) * strength
    # grade: gentle S-curve, cool shadows, warm highlights
    x = np.clip(img, 0, 1.4)
    curve = x + 0.18 * strength * (x - x * x) * (x - 0.35) * 2.2
    lum = curve @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    sh = np.clip(1 - lum * 2.2, 0, 1)[..., None]
    curve = curve + strength * sh * np.array([-0.006, 0.004, 0.022], np.float32)
    # chromatic fringe toward the edges
    if strength > 0.3:
        k = 1.0025
        mxr = ((np.arange(W) - W / 2) / k + W / 2).astype(np.float32)
        myr = ((np.arange(H) - H / 2) / k + H / 2).astype(np.float32)
        r = cv2.remap(curve[..., 0], *np.meshgrid(mxr, myr), cv2.INTER_LINEAR,
                      borderMode=cv2.BORDER_REFLECT)
        curve[..., 0] = curve[..., 0] * (1 - strength) + r * strength
    # vignette
    yy, xx = np.ogrid[:H, :W]
    v = 1 - 0.38 * strength * (((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2)
    curve *= np.clip(v, 0, 1)[..., None]
    # live grain
    g = seed_rs.standard_normal((H // 2, W // 2)).astype(np.float32)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    curve += (0.014 * strength) * g[..., None]
    return curve


# ---------------------------------------------------------------------------
# overlays (Pillow, reusing the breakdown reel helpers)
# ---------------------------------------------------------------------------

def overlay(seg, lt, t, F, lab, cfg, step_k, sd):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    u = W / 720.0
    if seg == "hook":
        pop = MR.ease_out_back(lt / 0.45)
        bf = F(26 * u)
        bb = d.textbbox((0, 0), lab["badge"], font=bf, anchor="lt")
        bw, bh = bb[2] - bb[0] + 50 * u, 50 * u
        cx, cy = W / 2, H * 0.06
        d.rounded_rectangle((cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2), 14 * u,
                            fill=(255, 255, 255, 240))
        d.text((cx, cy + 2 * u), lab["badge"], font=MR.fit(bf, lab["badge"]), fill=MR.INK,
               anchor="mm")
        for i, line in enumerate(cfg["hook"]):
            a = int(255 * MR.smooth((lt - 0.15 - i * 0.25) / 0.3))
            if a > 0:
                MR.text(d, (W / 2, H * (0.20 + i * 0.055)), line, F(int(58 * u * (0.85 + 0.15 * pop))),
                        fill=(255, 255, 255, a) if i == 0 else (*MR.YELLOW, a),
                        stroke=int(5 * u), stroke_fill=(0, 0, 0, a))
    elif seg == "rewind":
        MR.text(d, (W / 2, H * 0.2), lab["how"], F(70 * u), fill=MR.YELLOW, stroke=int(5 * u))
        MR.text(d, (W / 2, H * 0.255), lab["n_steps"], F(40 * u), stroke=int(4 * u))
    elif seg == "build" and step_k >= 1:
        title, sub = lab["steps"][step_k - 1]
        lt_k = lt - (step_k - 1) * sd
        pop = MR.ease_out_back((lt_k - 0.15) / 0.35)
        MR.progress(d, W, H, step_k)
        if pop > 0:
            MR.text(d, (W / 2, H * 0.19), str(step_k), F(78 * u * max(pop, 0.05)), fill=MR.YELLOW,
                    stroke=int(6 * u))
            MR.pill(d, (W / 2, H * 0.80), title, F(38 * u), scale=max(pop, 0.05))
            a = int(255 * MR.smooth((lt_k - 0.4) / 0.3))
            if a > 0:
                MR.text(d, (W / 2, H * 0.852), sub, F(26 * u), fill=(255, 255, 255, a),
                        stroke=int(3 * u), stroke_fill=(0, 0, 0, a))
    elif seg == "claim":
        for i, line in enumerate(lab["claim"]):
            a = int(255 * MR.smooth((lt - i * 0.25) / 0.3))
            if a > 0:
                col = (255, 255, 255, a) if i == 0 else (*MR.YELLOW, a)
                MR.text(d, (W / 2, H * (0.18 + i * 0.05)), line, F(40 * u), fill=col,
                        stroke=int(4 * u), stroke_fill=(0, 0, 0, a))
    elif seg == "cta":
        for i, line in enumerate(lab["cta"]):
            a = int(255 * MR.smooth((lt - i * 0.2) / 0.3))
            if a > 0:
                MR.text(d, (W / 2, H * (0.19 + i * 0.052)), line, F(50 * u),
                        fill=(255, 255, 255, a) if i == 0 else (*MR.YELLOW, a),
                        stroke=int(5 * u), stroke_fill=(0, 0, 0, a))
        pop = MR.ease_out_back((lt - 0.55) / 0.4)
        if pop > 0:
            MR.pill(d, (W / 2, H * 0.74), lab["cta_button"], F(40 * u), scale=max(pop, 0.05))
            a = int(255 * MR.smooth((lt - 0.9) / 0.3))
            if a > 0:
                MR.text(d, (W / 2, H * 0.80), lab["cta_sub"], F(26 * u), fill=(255, 255, 255, a),
                        stroke=int(3 * u), stroke_fill=(0, 0, 0, a))
    wf = F(22 * u)
    d.text((W - 24 * u, H - 30 * u), "ai.aethera", font=wf, fill=(255, 255, 255, 140),
           anchor="rs", stroke_width=int(1.5 * u), stroke_fill=(0, 0, 0, 120))
    return ov


def labels(cfg):
    return {
        "steps": [["model", "prave forme"],
                  ["osnovna boja", "jedna ravna boja"],
                  ["tekstura", "kaldrma, mrlje, prljavština"],
                  ["sjenčenje", "mokro, sjajno ili mat"],
                  ["svjetlo", cfg["light"]],
                  ["magla", "sad vidiš svjetlo"],
                  ["kiša", "kapi, prskanje, krugovi"],
                  ["post-produkcija", "sjaj, kontrast, zrno"]],
        "how": "Kako?", "n_steps": "8 koraka",
        "claim": ["0 preuzetih modela", "samo kod + AI", "Aethera AI · od nule"],
        "badge": "Aethera AI · kod + AI",
        "cta": ["Recite nam šta", "želite izgraditi."],
        "cta_button": "Pišite nam u DM",
        "cta_sub": "@ai.aethera · bez cjenovnika, sve od nule",
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("key")
    ap.add_argument("--renders", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--preview", type=float, default=0.0, help="render only N seconds")
    ap.add_argument("--frames", default="", help="comma list of times -> PNGs only")
    args = ap.parse_args()
    cfg = json.load(open(os.path.join(HERE, "reels3d.json")))[args.key]
    rdir = args.renders or os.path.join(HERE, "renders", args.key)
    out = args.out or os.path.join(ROOT, "videos", f"{args.key}.mp4")
    work = os.path.join(HERE, "out", args.key)
    os.makedirs(work, exist_ok=True)
    lab = labels(cfg)

    # ---- voiceover parts + timeline --------------------------------------
    vo = os.path.join(HERE, cfg["vo"])
    c = [0.0] + cfg["cuts"] + [dur(vo)]
    parts = []
    for i in range(4):
        p = os.path.join(work, f"vo_part{i}.wav")
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", vo, "-af",
                               f"atrim={c[i]:.3f}:{c[i + 1]:.3f},asetpts=PTS-STARTPTS,"
                               f"afade=t=in:d=0.015", "-ar", "44100", "-ac", "1", p])
        parts.append((p, dur(p)))
    hook, steps, claim, cta = parts
    T_HOOK = max(3.0, 0.25 + hook[1] + 0.3)
    T_REW = 0.9                                         # glitch back to the toy layer
    build0 = T_HOOK + T_REW
    sd = max(1.3, (steps[1] + 0.5) / 8)
    final0 = build0 + 8 * sd
    claim_dur = max(2.2, claim[1] + 0.5)
    cta0 = final0 + claim_dur
    total = cta0 + max(3.6, cta[1] + 1.0)
    print(f"[{args.key}] hook {T_HOOK:.2f} step {sd:.2f} claim {claim_dur:.2f} total {total:.2f}")
    placements = [(hook[0], 0.25), (steps[0], build0 + 0.1), (claim[0], final0 + 0.2),
                  (cta[0], cta0 + 0.2)]

    # ---- audio: music + VO -------------------------------------------------
    cuts = [T_HOOK] + [build0 + k * sd for k in range(8)] + [final0, cta0]
    music = os.path.join(work, "music.wav")
    subprocess.check_call([sys.executable, os.path.join(ROOT, "gen_audio.py"), music,
                           f"{total:.2f}", ",".join(f"{x:.2f}" for x in cuts),
                           f"{cta0:.2f}", str(cfg["seed"])])
    inputs, fc = ["-i", music], "[0:a]volume=0.30[m];"
    for i, (p, at) in enumerate(placements):
        inputs += ["-i", p]
        ms = int(at * 1000)
        fc += (f"[{i + 1}:a]adelay={ms}|{ms},highpass=f=70,"
               f"acompressor=threshold=-20dB:ratio=3:attack=5:release=120[v{i}];")
    fc += "[m]" + "".join(f"[v{i}]" for i in range(4)) + \
          "amix=inputs=5:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    mix = os.path.join(work, "mix.wav")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc,
                           "-map", "[a]", "-ar", "44100", mix])

    # ---- images ------------------------------------------------------------
    stages = {k: load_stage(rdir, k) for k in range(7)}
    aux = cv2.imread(os.path.join(rdir, "aux.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    cam = Camera(aux, total)
    neon_src = (aux[..., 0] > 0.85).astype(np.float32)
    lamp_src = ((aux[..., 0] > 0.5) & (aux[..., 0] < 0.7)).astype(np.float32)
    neon_src = cv2.GaussianBlur(cv2.dilate(neon_src, np.ones((9, 9), np.uint8)), (0, 0), 6)
    lamp_src = cv2.GaussianBlur(cv2.dilate(lamp_src, np.ones((9, 9), np.uint8)), (0, 0), 8)
    height_src = aux[..., 1] * 12.0
    depth_src = aux[..., 2] * 60.0
    fog = Fog(cfg["seed"])
    rain = Rain(cfg["seed"])
    grain_rs = np.random.RandomState(cfg["seed"] + 100)
    fog_tint = np.array([0.62, 0.70, 0.86], np.float32)
    F = MR.Fonts()

    def stage_at(t):
        """(img_a, img_b, mix 0..1, wipe x) + feature levels for time t."""
        if t < T_HOOK or t >= final0:
            return dict(base=6, nxt=None, k=0.0, fog=1, rain=1, post=1, neon_on=0.0 if t < T_HOOK else -9,
                        seg="hook" if t < T_HOOK else ("claim" if t < cta0 else "cta"), step=8)
        if t < build0:
            return dict(base=6, nxt=0, k=smoothstep((t - T_HOOK) / 0.45), fog=1, rain=1, post=1,
                        neon_on=-9, seg="rewind", step=0, glitch=(t - T_HOOK) / T_REW)
        s = int((t - build0) // sd) + 1                  # 1..8
        lt = t - build0 - (s - 1) * sd
        wipe = smoothstep(lt / 0.55)
        prev = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 6, 8: 6}[s]
        cur = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 6, 8: 6}[s]
        st = dict(base=prev, nxt=cur if cur != prev else None, k=wipe, seg="build", step=s,
                  fog=1 if s >= 6 else 0, rain=0, post=0, neon_on=-9)
        if s == 5:
            st["neon_on"] = build0 + 4 * sd + 0.55
        if s == 6:
            st["fog"] = wipe
        if s >= 7:
            st["rain"] = smoothstep(lt / 0.5) if s == 7 else 1
        if s == 8:
            st["post"] = smoothstep(lt / 0.6)
        return st

    times = [float(x) for x in args.frames.split(",")] if args.frames else None
    n_frames = int(round((args.preview or total) * FPS))
    proc = None
    if not times:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", mix,
               "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest",
               "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", out]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frame_times = times or [i / FPS for i in range(n_frames)]
    for fi, t in enumerate(frame_times):
        st = stage_at(t)
        mx, my = cam.maps(t)
        img = warp(stages[st["base"]], mx, my)
        if st.get("nxt") is not None and st["k"] > 0:
            b = warp(stages[st["nxt"]], mx, my)
            if st["seg"] == "rewind":
                g = st.get("glitch", 0)
                img = img * (1 - st["k"]) + b * st["k"]
                if g < 0.6:                           # tape-rewind glitch slices
                    rs = np.random.RandomState(int(t * 1000))
                    for _ in range(14):
                        y0 = rs.randint(0, H - 40)
                        hgt = rs.randint(8, 70)
                        img[y0:y0 + hgt] = np.roll(img[y0:y0 + hgt], rs.randint(-90, 90), axis=1)
                    img[..., 0] = np.roll(img[..., 0], 6, axis=1)
                    img[..., 2] = np.roll(img[..., 2], -6, axis=1)
                    img += 0.10 * max(0.0, 1 - abs(g - 0.25) / 0.25)
            else:                                    # glowing scan wipe left -> right
                xw = st["k"] * (W + 120) - 60
                ramp = np.clip((xw - np.arange(W, dtype=np.float32)) / 60.0, 0, 1)[None, :, None]
                img = img * (1 - ramp) + b * ramp
                if 0 < st["k"] < 1:
                    line = np.exp(-((np.arange(W, dtype=np.float32) - xw) / 7.0) ** 2)
                    img += (0.9 * line)[None, :, None] * np.array([0.8, 0.9, 1.0], np.float32)
        lit = st["base"] >= 5 or (st.get("nxt") or 0) >= 5
        if lit:
            neon = warp(neon_src, mx, my)
            lamp = warp(lamp_src, mx, my)
            lv = 1.0
            if st["neon_on"] > -9:
                lv = neon_level(t, st["neon_on"])
            elif st["seg"] == "hook":
                lv = neon_level(t, 0.35)
            else:
                lv = 0.97 + 0.03 * math.sin(t * 83) * math.sin(t * 5.1)
            lamp_lv = 0.95 + 0.05 * math.sin(t * 13.0) * math.sin(t * 3.7 + 1)
            img *= (1 - neon * (1 - lv))[..., None]
            img *= (1 - lamp * (1 - lamp_lv))[..., None]
        if st["fog"] > 0 or st["rain"] > 0:
            lm = light_map(img)
        if st["fog"] > 0:
            dep = warp(depth_src, mx, my, cv2.INTER_NEAREST)
            hgt = warp(height_src, mx, my, cv2.INTER_NEAREST)
            dep = np.where(dep <= 0.01, 40.0, dep)
            amt = (1 - np.exp(-dep / 9.0)) * np.clip(1.15 - hgt / 7.0, 0.25, 1.0)
            fl = fog.layer(t)
            scat = (0.05 + 0.95 * lm)
            img += (st["fog"] * 0.09 * fl * amt * scat)[..., None] * fog_tint
        if st["rain"] > 0:
            rl = rain.streaks(t)
            hgt = warp(height_src, mx, my, cv2.INTER_NEAREST)
            dep = warp(depth_src, mx, my, cv2.INTER_NEAREST)
            ground = (hgt < 0.2) & (dep > 0.5) & (dep < 14)
            gl = rain.ground_fx(t, 1 / FPS, ground, lm)
            drops = (rl * (0.06 + 0.85 * lm) + gl * (0.25 + 1.1 * lm)) * st["rain"]
            img += drops[..., None] * np.array([0.82, 0.88, 1.0], np.float32)
        if st["post"] > 0:
            img = post(img, st["post"], t, grain_rs)
        frame = np.clip(img, 0, 1)
        frame = Image.fromarray((frame * 255 + 0.5).astype(np.uint8), "RGB").convert("RGBA")
        seg = st["seg"]
        seg_t0 = {"hook": 0, "rewind": T_HOOK, "build": build0, "claim": final0, "cta": cta0}[seg]
        frame.alpha_composite(overlay(seg, t - seg_t0, t, F, lab, cfg, st["step"], sd))
        frame = frame.convert("RGB")
        if times:
            frame.save(os.path.join(work, f"frame_{t:05.2f}.png"))
        else:
            proc.stdin.write(frame.tobytes())
        if fi % 60 == 0:
            print(f"  frame {fi}/{len(frame_times)}", flush=True)
    if proc:
        proc.stdin.close()
        proc.wait()
        print("saved", out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
