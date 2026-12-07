"""
AETHERA DOSJE — noir mini-series reels (season 1, six cases).

Each episode: cold open on a grey, lifeless shop in the rain -> the clues
(why nobody comes) -> "Aethera preuzima slučaj": the shop comes alive
(colour, texture, night lights, neon flickering on) -> SLUČAJ ZATVOREN stamp
-> "Vaš slučaj je sljedeći" + DM call to action + "Nastavlja se...".
No technical words anywhere on screen.

    python3 pro_real/dosje_reel.py d01_prazni_stolovi
needs pro_real/renders/<scene>/stage_1..6 + aux.png, voiceover in pro_real/vo/
"""
import argparse
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import animate_reel as A  # noqa: E402

W, H, FPS = A.W, A.H, A.FPS
RED = (214, 40, 40)
AMBER = (247, 214, 74)
INTER = "/usr/share/fonts/opentype/inter/"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


class Fonts:
    def __init__(self):
        self.c = {}

    def __call__(self, kind, size):
        k = (kind, int(size))
        if k not in self.c:
            path = {"title": INTER + "InterDisplay-Black.otf",
                    "bold": INTER + "Inter-ExtraBold.otf",
                    "semi": INTER + "Inter-SemiBold.otf",
                    "mono": MONO,
                    "sym": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"}[kind]
            self.c[k] = ImageFont.truetype(path, int(size))
        return self.c[k]


def shadow_text(d, xy, s, font, fill=(255, 255, 255, 255), anchor="mm", stroke=0, sh=4,
                spacing=0):
    a = fill[3] if len(fill) == 4 else 255
    d.text((xy[0] + sh, xy[1] + sh), s, font=font, fill=(0, 0, 0, int(a * 0.6)), anchor=anchor,
           stroke_width=stroke, stroke_fill=(0, 0, 0, int(a * 0.6)))
    d.text(xy, s, font=font, fill=fill, anchor=anchor, stroke_width=stroke,
           stroke_fill=(0, 0, 0, a))


def fit(F, kind, size, s, maxw):
    f = F(kind, size)
    w = f.getlength(s)
    return f if w <= maxw else F(kind, size * maxw / w)


def typed(s, lt, cps=28):
    n = max(0, int(lt * cps))
    return s[:n]


def ease(x):
    return A.smoothstep(x)


# ---------------------------------------------------------------------------
# looks
# ---------------------------------------------------------------------------

def dead_grade(img):
    """Grey, cold, lifeless: desaturated, darker, low contrast, blue-grey cast."""
    lum = img @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    g = lum[..., None] * 0.9 + img * 0.1
    g = 0.035 + g * 0.40
    return g * np.array([0.92, 0.97, 1.06], np.float32)


def letterbox(img, frac=0.045):
    b = int(H * frac)
    img[:b] *= 0.0
    img[-b:] *= 0.0
    return img


# ---------------------------------------------------------------------------
# overlay per segment
# ---------------------------------------------------------------------------

def overlay(seg, lt, seg_dur, F, ep, t):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    u = W / 1080.0
    if seg == "open":
        a = int(255 * ease(lt / 0.5))
        shadow_text(d, (W / 2, H * 0.30), "AETHERA DOSJE", F("mono", 40 * u),
                    fill=(*AMBER, a), sh=3)
        d.line((W * 0.3, H * 0.325, W * 0.7, H * 0.325), fill=(*AMBER, int(a * 0.7)), width=3)
        for i, line in enumerate(ep["hook"]):
            aa = int(255 * ease((lt - 0.25 - i * 0.45) / 0.3))
            if aa > 0:
                shadow_text(d, (W / 2, H * (0.375 + i * 0.062)), line,
                            fit(F, "title", 84 * u, line, W * 0.88),
                            fill=(255, 255, 255, aa) if i == 0 else (*AMBER, aa), sh=6)
    elif seg == "clues" and ep["clues"]:
        shadow_text(d, (W * 0.09, H * 0.62), "TRAGOVI", F("mono", 34 * u),
                    fill=(*AMBER, 230), anchor="lm", sh=2)
        n = len(ep["clues"])
        for i, c in enumerate(ep["clues"]):
            t0 = 0.3 + i * (seg_dur - 0.6) / n
            if lt < t0:
                continue
            y = H * (0.665 + i * 0.058)
            a = int(255 * ease((lt - t0) / 0.25))
            d.rounded_rectangle((W * 0.08, y - 34 * u, W * 0.92, y + 34 * u), 10 * u,
                                fill=(10, 10, 12, int(a * 0.72)))
            d.text((W * 0.12, y), "✕", font=F("sym", 40 * u), fill=(*RED, a), anchor="lm")
            d.text((W * 0.19, y), typed(c, lt - t0, 32), font=F("semi", 40 * u),
                   fill=(240, 240, 240, a), anchor="lm")
    elif seg == "fix":
        a = int(255 * ease(lt / 0.35))
        shadow_text(d, (W / 2, H * 0.17), "AETHERA", F("title", 92 * u), fill=(255, 255, 255, a),
                    sh=5)
        shadow_text(d, (W / 2, H * 0.215), "PREUZIMA SLUČAJ", F("mono", 40 * u),
                    fill=(*AMBER, a), sh=3)
        n = len(ep["fixes"])
        for i, c in enumerate(ep["fixes"]):
            t0 = 0.5 + i * (seg_dur - 0.8) / n
            if lt < t0:
                continue
            y = H * (0.69 + i * 0.058)
            aa = int(255 * ease((lt - t0) / 0.25))
            d.rounded_rectangle((W * 0.08, y - 34 * u, W * 0.92, y + 34 * u), 10 * u,
                                fill=(10, 10, 12, int(aa * 0.6)))
            d.text((W * 0.12, y), "✓", font=F("sym", 42 * u), fill=(90, 220, 140, aa),
                   anchor="lm")
            d.text((W * 0.19, y), c, font=F("semi", 40 * u), fill=(255, 255, 255, aa),
                   anchor="lm")
    elif seg == "closed":
        # rubber stamp slams in
        k = ease(lt / 0.22)
        scale = 1.9 - 0.9 * k
        a = int(255 * min(1, lt / 0.12))
        st = Image.new("RGBA", (int(760 * u), int(230 * u)), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((8, 8, st.width - 8, st.height - 8), 18 * u, outline=(*RED, a),
                             width=int(10 * u))
        sd.text((st.width / 2, st.height * 0.42), "SLUČAJ", font=F("title", 70 * u),
                fill=(*RED, a), anchor="mm")
        sd.text((st.width / 2, st.height * 0.75), "ZATVOREN", font=F("mono", 46 * u),
                fill=(*RED, a), anchor="mm")
        st = st.rotate(-9, expand=True, resample=Image.BICUBIC)
        st = st.resize((int(st.width * scale), int(st.height * scale)), Image.BICUBIC)
        ov.alpha_composite(st, (int(W / 2 - st.width / 2), int(H * 0.30 - st.height / 2)))
        aa = int(255 * ease((lt - 0.4) / 0.3))
        if aa > 0:
            shadow_text(d, (W / 2, H * 0.47), ep["result"], F("bold", 62 * u),
                        fill=(255, 255, 255, aa), sh=5)
    elif seg == "cta":
        a = int(255 * ease(lt / 0.35))
        shadow_text(d, (W / 2, H * 0.19), "Vaš slučaj", F("title", 88 * u), fill=(255, 255, 255, a),
                    sh=5)
        shadow_text(d, (W / 2, H * 0.245), "je sljedeći.", F("title", 88 * u),
                    fill=(*AMBER, a), sh=5)
        pop = A.MR.ease_out_back((lt - 0.5) / 0.4)
        if pop > 0:
            f = F("bold", 52 * u)
            txt = "Pišite nam u DM"
            bb = d.textbbox((0, 0), txt, font=f, anchor="lt")
            pw, ph = (bb[2] - bb[0] + 110 * u) * pop, 112 * u * pop
            cx, cy = W / 2, H * 0.72
            d.rounded_rectangle((cx - pw / 2 + 4, cy - ph / 2 + 7, cx + pw / 2 + 4, cy + ph / 2 + 7),
                                ph / 2, fill=(0, 0, 0, 110))
            d.rounded_rectangle((cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2), ph / 2,
                                fill=AMBER)
            if pop > 0.6:
                d.text((cx, cy + 2), txt, font=f, fill=(17, 17, 17), anchor="mm")
        aa = int(255 * ease((lt - 1.0) / 0.4))
        if aa > 0:
            shadow_text(d, (W / 2, H * 0.79), "Æ AETHERA  ·  @ai.aethera", F("mono", 32 * u),
                        fill=(235, 235, 235, aa), sh=2)
    # episode tag (always, small, top-left inside the letterbox safe zone)
    if seg == "cover":
        return cover_overlay(ov, d, F, ep, u)
    d.text((W * 0.06, H * 0.075), "AETHERA DOSJE", font=F("mono", 26 * u),
           fill=(255, 255, 255, 150), anchor="lm")
    return ov


def cover_overlay(ov, d, F, ep, u):
    """Reel cover / end card: big hook headline centred in the 3:4 grid crop."""
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for i in range(H):
        k = abs(i - H * 0.42) / (H * 0.42)
        sd.line((0, i, W, i), fill=(0, 0, 0, int(150 * max(0.0, 1 - k) ** 0.6)))
    ov.alpha_composite(shade)
    shadow_text(d, (W / 2, H * 0.30), "AETHERA DOSJE", F("mono", 42 * u), fill=(*AMBER, 255), sh=3)
    d.line((W * 0.3, H * 0.325, W * 0.7, H * 0.325), fill=(*AMBER, 200), width=3)
    lines = ep.get("cover", ep["hook"])
    for i, line in enumerate(lines):
        shadow_text(d, (W / 2, H * (0.39 + i * 0.07)), line,
                    fit(F, "title", 96 * u, line, W * 0.9),
                    fill=(255, 255, 255, 255) if i == 0 else (*AMBER, 255), sh=7)
    st = Image.new("RGBA", (int(560 * u), int(150 * u)), (0, 0, 0, 0))
    s2 = ImageDraw.Draw(st)
    s2.rounded_rectangle((6, 6, st.width - 6, st.height - 6), 14 * u, outline=(*RED, 255),
                         width=int(8 * u))
    s2.text((st.width / 2, st.height / 2), "SLUČAJ ZATVOREN", font=F("mono", 44 * u),
            fill=(*RED, 255), anchor="mm")
    st = st.rotate(-7, expand=True, resample=Image.BICUBIC)
    ov.alpha_composite(st, (int(W / 2 - st.width / 2), int(H * 0.56)))
    return ov


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("key")
    ap.add_argument("--frames", default="")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    ep = json.load(open(os.path.join(HERE, "dosje.json")))[args.key]
    rdir = os.path.join(HERE, "renders", ep["scene"])
    out = args.out or os.path.join(ROOT, "videos", f"{args.key}.mp4")
    work = os.path.join(HERE, "out", args.key)
    os.makedirs(work, exist_ok=True)

    vo = os.path.join(HERE, ep["vo"])
    TEMPO = ep.get("tempo", 1.08)
    vo_len = A.dur(vo) / TEMPO
    OFF = 0.35
    b = [x / TEMPO + OFF for x in ep["bounds"]]          # starts of clues, fix, closed, cta (VO time)
    end = vo_len + OFF + 1.3
    COVER = 0.6
    total = end + COVER
    segs = [("open", 0.0, b[0]), ("clues", b[0], b[1]), ("fix", b[1], b[2]),
            ("closed", b[2], b[3]), ("cta", b[3], end), ("cover", end, total + 1)]
    json.dump({"cover_ms": int((end + COVER / 2) * 1000), "total": total},
              open(os.path.join(work, "cover.json"), "w"))
    print(f"[{args.key}] total {total:.2f}s  segs", [(s, round(a, 2)) for s, a, _ in segs])

    # audio
    music = os.path.join(work, "music.wav")
    subprocess.check_call([sys.executable, os.path.join(ROOT, "gen_audio.py"), music,
                           f"{total:.2f}", ",".join(f"{x:.2f}" for x in b), f"{b[3]:.2f}",
                           str(ep["seed"])])
    mix = os.path.join(work, "mix.wav")
    ms = int(OFF * 1000)
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", music, "-i", vo,
                           "-filter_complex",
                           f"[0:a]volume=0.26[m];[1:a]atempo={TEMPO},adelay={ms}|{ms},highpass=f=70,"
                           "acompressor=threshold=-20dB:ratio=3:attack=5:release=120[v];"
                           "[m][v]amix=inputs=2:duration=first:normalize=0,"
                           "loudnorm=I=-14:TP=-1.5:LRA=11[a]",
                           "-map", "[a]", "-ar", "44100", mix])

    stages = {k: A.load_stage(rdir, k) for k in (1, 2, 3, 5, 6)}
    aux = cv2.imread(os.path.join(rdir, "aux.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    cam = A.Camera(aux, total)
    neon_src = cv2.GaussianBlur(cv2.dilate((aux[..., 0] > 0.85).astype(np.float32),
                                           np.ones((9, 9), np.uint8)), (0, 0), 6)
    height_src, depth_src = aux[..., 1] * 12.0, aux[..., 2] * 60.0
    fog, rain = A.Fog(ep["seed"]), A.Rain(ep["seed"])
    grs = np.random.RandomState(ep["seed"] + 7)
    tint = np.array([0.62, 0.70, 0.86], np.float32)
    F = Fonts()
    montage = []
    for sc, label in ep.get("montage", []):
        md = os.path.join(HERE, "renders", sc)
        maux = cv2.imread(os.path.join(md, "aux.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
        montage.append((A.load_stage(md, 6), A.Camera(maux, total), label))
    fix0, fix1 = b[1], b[2]
    order = [1, 2, 3, 5, 6]
    sweep = (fix1 - fix0 - 0.3) / (len(order) - 1)
    neon_on = fix0 + 0.15 + 3 * sweep + 0.35

    def look(t, mx, my):
        """returns linear-ish RGB float image for time t."""
        if t < fix0:
            img = dead_grade(A.warp(stages[1], mx, my))
            return img, 0.0, False
        if t >= fix1:
            return A.warp(stages[6], mx, my), 1.0, True
        lt = t - fix0 - 0.15
        i = int(max(0, lt) // sweep)
        if lt < 0:
            img = dead_grade(A.warp(stages[1], mx, my))
            return img, 0.0, False
        if i >= len(order) - 1:
            return A.warp(stages[6], mx, my), 1.0, True
        a, bb = order[i], order[i + 1]
        k = A.smoothstep((lt - i * sweep) / min(0.6, sweep * 0.8))
        ia = A.warp(stages[a], mx, my)
        if i == 0:
            ia = dead_grade(ia) * (1 - k * 0.0)
        ib = A.warp(stages[bb], mx, my)
        # light sweep rising from the street to the roof
        yw = (1 - k) * (H + 160) - 80
        ramp = np.clip((np.arange(H, dtype=np.float32) - yw) / 80.0, 0, 1)[:, None, None]
        img = ia * (1 - ramp) + ib * ramp
        if 0 < k < 1:
            glow = np.exp(-((np.arange(H, dtype=np.float32) - yw) / 10.0) ** 2)
            img += (0.8 * glow)[:, None, None] * np.array([1.0, 0.85, 0.55], np.float32)
        return img, (1.0 if bb >= 5 else 0.0) * k, bb >= 5

    times = [float(x) for x in args.frames.split(",")] if args.frames else None
    proc = None
    if not times:
        proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
                                 "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                 "-i", mix, "-map", "0:v", "-map", "1:a", "-c:a", "aac",
                                 "-b:a", "192k", "-shortest", "-c:v", "libx264", "-preset",
                                 "medium", "-crf", "21", "-maxrate", "10M", "-bufsize", "20M",
                                 "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                                stdin=subprocess.PIPE)
    ftimes = times or [i / FPS for i in range(int(round(total * FPS)))]
    for fi, t in enumerate(ftimes):
        mx, my = cam.maps(t)
        mlabel = None
        if montage and b[0] <= t < b[1]:
            per = (b[1] - b[0]) / len(montage)
            mi = min(len(montage) - 1, int((t - b[0]) // per))
            mimg, mcam, mlabel = montage[mi]
            mx, my = mcam.maps(t)
            img, alive, night = A.warp(mimg, mx, my), 1.0, True
            mlt = t - b[0] - mi * per
            img = img * min(1.0, mlt / 0.12 + 0.2)          # hard cut with a quick flash-in
        else:
            img, alive, night = look(t, mx, my)
        if night and not mlabel:
            neon = A.warp(neon_src, mx, my)
            lv = A.neon_level(t, neon_on) if t < fix1 + 1.0 else \
                0.97 + 0.03 * math.sin(t * 83) * math.sin(t * 5.1)
            img = img * (1 - neon * (1 - lv))[..., None]
        lm = A.light_map(img)
        dep = A.warp(depth_src, mx, my, cv2.INTER_NEAREST)
        hgt = A.warp(height_src, mx, my, cv2.INTER_NEAREST)
        dep = np.where(dep <= 0.01, 40.0, dep)
        amt = (1 - np.exp(-dep / 9.0)) * np.clip(1.15 - hgt / 7.0, 0.25, 1.0)
        fog_amt = 0.13 if not night else 0.09
        img += (fog_amt * fog.layer(t) * amt * (0.25 + 0.75 * lm))[..., None] * tint
        rl = rain.streaks(t)
        ground = (hgt < 0.2) & (dep > 0.5) & (dep < 14)
        gl = rain.ground_fx(t, 1 / FPS, ground, lm if night else lm + 0.2)
        rain_lv = 0.12 if not night else 0.06
        drops = rl * (rain_lv + 0.85 * lm) + gl * (0.3 + 1.0 * lm)
        img += drops[..., None] * np.array([0.82, 0.88, 1.0], np.float32)
        img = A.post(img, 0.65 + 0.35 * alive if night else 0.55, t, grs)
        img = letterbox(img)
        frame = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).convert("RGBA")
        seg = next(s for s in segs if s[1] <= t < s[2]) if t < total else segs[-1]
        frame.alpha_composite(overlay(seg[0], t - seg[1], seg[2] - seg[1], F, ep, t))
        if mlabel:
            dd = ImageDraw.Draw(frame)
            shadow_text(dd, (W / 2, H * 0.66), mlabel, F("mono", 48), sh=3)
            shadow_text(dd, (W / 2, H * 0.71), "SLUČAJ ZATVOREN", F("title", 58), fill=(*RED, 255), sh=4)
        frame = frame.convert("RGB")
        if seg[0] == "cover" and not os.path.exists(os.path.join(work, "cover.png")):
            frame.save(os.path.join(work, "cover.png"))
        if times:
            frame.save(os.path.join(work, f"frame_{t:05.2f}.png"))
        else:
            proc.stdin.write(frame.tobytes())
        if fi % 120 == 0:
            print(f"  frame {fi}/{len(ftimes)}", flush=True)
    if proc:
        proc.stdin.close()
        proc.wait()
        print("saved", out, f"{total:.1f}s")


if __name__ == "__main__":
    main()
