"""
Aethera AI · website & booking-system reels.

Rainy Sarajevo shop scene (animated: camera, rain, fog, neon) + a floating phone
that plays a real-looking UI story (notification at 3 am, missed calls, booking
flow, filling calendar, new website...). Hook headline in the first second,
notification dings, cover end card. No technical words on screen.

    python3 pro_real/ui_reel.py w1_rezervacije_dok_spavate [--frames 1,5,9]
config: pro_real/ui_reels.json
"""
import argparse
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import animate_reel as A  # noqa: E402
import dosje_reel as D    # noqa: E402
import ui_phone as P      # noqa: E402

W, H, FPS = A.W, A.H, A.FPS
AMBER = D.AMBER


def ding_wav(path):
    sr = 44100
    t = np.arange(int(sr * 0.9)) / sr
    env = np.exp(-t * 6.5)
    s = (np.sin(2 * np.pi * 1318.5 * t) * 0.6 + np.sin(2 * np.pi * 1975.5 * t) * 0.35
         + np.sin(2 * np.pi * 2637 * t) * 0.12) * env
    s[: int(sr * 0.004)] *= np.linspace(0, 1, int(sr * 0.004))
    wavfile.write(path, sr, (s * 0.5 * 32767).astype(np.int16))


def crop(img_arr, box, size):
    """box in relative coords (x0, y0, x1, y1) of a float RGB array -> PIL RGB"""
    h, w = img_arr.shape[:2]
    x0, y0, x1, y1 = int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)
    a = (np.clip(img_arr[y0:y1, x0:x1], 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(a).resize(size, Image.LANCZOS)


class PhoneTrack:
    """Which screen is on the phone at time t, with slide transitions."""

    def __init__(self, screens, assets):
        self.s = sorted(screens, key=lambda x: x["t"])
        self.assets = assets

    def _draw(self, idx, t):
        sc = self.s[idx]
        return P.SCREENS[sc["screen"]](t - sc["t"], sc, self.assets).convert("RGBA")

    def screen(self, t):
        idx = max(0, max(i for i, s in enumerate(self.s) if s["t"] <= t) if t >= self.s[0]["t"] else 0)
        cur = self._draw(idx, t)
        lt = t - self.s[idx]["t"]
        if idx > 0 and lt < 0.32:
            k = P.ease(lt / 0.32)
            prev = self._draw(idx - 1, t)
            out = Image.new("RGBA", (P.SW, P.SH), (0, 0, 0, 255))
            out.alpha_composite(prev, (int(-P.SW * k), 0))
            out.alpha_composite(cur, (int(P.SW * (1 - k)), 0))
            return out
        return cur


def headline(d, lines, lt, F, y0=0.155, size=86, colors=None):
    u = W / 1080.0
    for i, line in enumerate(lines):
        aa = int(255 * D.ease((lt - 0.05 - i * 0.28) / 0.25))
        if aa <= 0:
            continue
        col = (255, 255, 255, aa) if i == 0 else (*AMBER, aa)
        pop = A.MR.ease_out_back((lt - 0.05 - i * 0.28) / 0.35)
        f = D.fit(F, "title", size * u * (0.9 + 0.1 * max(0, min(pop, 1.2))), line, W * 0.9)
        D.shadow_text(d, (W / 2, H * (y0 + i * 0.058)), line, f, fill=col, sh=6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("key")
    ap.add_argument("--frames", default="")
    args = ap.parse_args()
    cfg = json.load(open(os.path.join(HERE, "ui_reels.json")))[args.key]
    rdir = os.path.join(HERE, "renders", cfg["scene"])
    out = os.path.join(ROOT, "videos", f"{args.key}.mp4")
    work = os.path.join(HERE, "out", args.key)
    os.makedirs(work, exist_ok=True)

    vo = os.path.join(HERE, cfg["vo"])
    TEMPO = cfg.get("tempo", 1.06)
    OFF = 0.3
    vo_len = A.dur(vo) / TEMPO
    b = [x / TEMPO + OFF for x in cfg["bounds"]]
    end = vo_len + OFF + 1.2
    COVER = 0.6
    total = end + COVER
    segs = [("hook", 0.0, b[0]), ("problem", b[0], b[1]), ("solution", b[1], b[2]),
            ("proof", b[2], b[3]), ("cta", b[3], end), ("cover", end, total + 1)]
    seg_start = {s: a for s, a, _ in segs}
    json.dump({"cover_ms": int((end + COVER / 2) * 1000), "total": total},
              open(os.path.join(work, "cover.json"), "w"))
    print(f"[{args.key}] total {total:.2f}s", [(s, round(a, 2)) for s, a, _ in segs])

    # ---- phone screens with absolute times ------------------------------------
    screens, dings = [], []
    for sc in cfg["screens"]:
        sc = dict(sc)
        sc["t"] = seg_start[sc["seg"]] + sc.get("at", 0.0)
        screens.append(sc)
        for n in sc.get("notifs", []):
            dings.append(sc["t"] + n[0])
        if sc["screen"] == "booking":
            dings.append(sc["t"] + sc.get("t_ok", 2.3))
    screens.append({"seg": "cta", "t": seg_start["cta"], "screen": "brand"})

    # ---- audio: music + VO + dings ------------------------------------------
    music = os.path.join(work, "music.wav")
    subprocess.check_call([sys.executable, os.path.join(ROOT, "gen_audio.py"), music,
                           f"{total:.2f}", ",".join(f"{x:.2f}" for x in b[:4]), f"{b[3]:.2f}",
                           str(cfg["seed"])])
    ding = os.path.join(work, "ding.wav")
    ding_wav(ding)
    ms = int(OFF * 1000)
    inputs = ["-i", music, "-i", vo]
    fc = (f"[0:a]volume=0.24[m];[1:a]atempo={TEMPO},adelay={ms}|{ms},highpass=f=70,"
          "acompressor=threshold=-20dB:ratio=3:attack=5:release=120[v];")
    mixin = "[m][v]"
    for i, dt in enumerate(dings):
        inputs += ["-i", ding]
        dm = int(dt * 1000)
        fc += f"[{i + 2}:a]adelay={dm}|{dm},volume=0.55[d{i}];"
        mixin += f"[d{i}]"
    fc += f"{mixin}amix=inputs={2 + len(dings)}:duration=first:normalize=0," \
          "loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    mix = os.path.join(work, "mix.wav")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc,
                           "-map", "[a]", "-ar", "44100", mix])

    # ---- scene ---------------------------------------------------------------
    stages = {k: A.load_stage(rdir, k) for k in (1, 6)}
    aux = cv2.imread(os.path.join(rdir, "aux.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    cam = A.Camera(aux, total)
    neon_src = cv2.GaussianBlur(cv2.dilate((aux[..., 0] > 0.85).astype(np.float32),
                                           np.ones((9, 9), np.uint8)), (0, 0), 6)
    height_src, depth_src = aux[..., 1] * 12.0, aux[..., 2] * 60.0
    fog, rain = A.Fog(cfg["seed"]), A.Rain(cfg["seed"])
    grs = np.random.RandomState(cfg["seed"] + 9)
    tint = np.array([0.62, 0.70, 0.86], np.float32)
    F = D.Fonts()

    # phone assets from the renders (no external images)
    alive = stages[6]
    assets = {"wall": crop(alive, (0.05, 0.05, 0.95, 0.95), (P.SW, P.SH)).filter(
        ImageFilter.GaussianBlur(6)),
        "hero": crop(alive, tuple(cfg.get("hero_box", (0.05, 0.38, 0.95, 0.72))), (P.SW, 560))}
    tiles = []
    for sc in cfg.get("tile_scenes", []):
        img = A.load_stage(os.path.join(HERE, "renders", sc), 6)
        for box in ((0.05, 0.4, 0.75, 0.75), (0.25, 0.1, 0.95, 0.45), (0.0, 0.55, 0.6, 0.95)):
            tiles.append(crop(img, box, (240, 300)))
    assets["tiles"] = tiles
    track = PhoneTrack(screens, assets)

    sol0 = b[1]

    def scene(t, mx, my):
        if seg_start["problem"] <= t < sol0 + 0.15:
            return D.dead_grade(A.warp(stages[1], mx, my)), False
        img = A.warp(stages[6], mx, my)
        if sol0 + 0.15 <= t < sol0 + 0.95:      # light sweep: dead -> alive
            k = A.smoothstep((t - sol0 - 0.15) / 0.8)
            dead = D.dead_grade(A.warp(stages[1], mx, my))
            yw = (1 - k) * (H + 160) - 80
            ramp = np.clip((np.arange(H, dtype=np.float32) - yw) / 80.0, 0, 1)[:, None, None]
            img = dead * (1 - ramp) + img * ramp
            glow = np.exp(-((np.arange(H, dtype=np.float32) - yw) / 10.0) ** 2)
            img += (0.8 * glow)[:, None, None] * np.array([1.0, 0.85, 0.55], np.float32)
        return img, True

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
    neon_on = sol0 + 0.75
    for fi, t in enumerate(ftimes):
        seg = next(s for s in segs if s[1] <= t < s[2])
        mx, my = cam.maps(t)
        img, night = scene(t, mx, my)
        if night:
            neon = A.warp(neon_src, mx, my)
            if seg[0] == "hook":
                lv = A.neon_level(t, 0.1)
            elif t < neon_on + 1.0:
                lv = A.neon_level(t, neon_on)
            else:
                lv = 0.97 + 0.03 * math.sin(t * 83) * math.sin(t * 5.1)
            img = img * (1 - neon * (1 - lv))[..., None]
        lm = A.light_map(img)
        dep = A.warp(depth_src, mx, my, cv2.INTER_NEAREST)
        hgt = A.warp(height_src, mx, my, cv2.INTER_NEAREST)
        dep = np.where(dep <= 0.01, 40.0, dep)
        amt = (1 - np.exp(-dep / 9.0)) * np.clip(1.15 - hgt / 7.0, 0.25, 1.0)
        img += ((0.09 if night else 0.13) * fog.layer(t) * amt * (0.25 + 0.75 * lm))[..., None] * tint
        rl = rain.streaks(t)
        ground = (hgt < 0.2) & (dep > 0.5) & (dep < 14)
        gl = rain.ground_fx(t, 1 / FPS, ground, lm if night else lm + 0.2)
        img += (rl * ((0.06 if night else 0.12) + 0.85 * lm) + gl * (0.3 + lm))[..., None] \
            * np.array([0.82, 0.88, 1.0], np.float32)
        img = A.post(img, 0.9 if night else 0.55, t, grs)
        # darken the top band so headlines read
        grad = np.clip(1 - np.arange(H, dtype=np.float32) / (H * 0.36), 0, 1) ** 1.5
        img *= (1 - 0.45 * grad)[:, None, None]
        # ---- phone ----
        if seg[0] == "cover":
            scr = P.SCREENS[cfg.get("cover_screen", {}).get("screen", "booking")](
                9.0, {**cfg.get("cover_screen", {})}, assets)
            ph = P.phone_rgba(scr)
            img = P.composite(img, ph, W / 2, H * 0.66, 0.78, -4, 2)
        else:
            enter = A.MR.ease_out_back((t - 0.1) / 0.55)
            cy = H * 0.615 + (1 - enter) * H * 0.6 + 8 * math.sin(t * 1.6)
            yaw = 6 * math.sin(t * 0.7)
            roll = 1.5 * math.sin(t * 0.9 + 1)
            # at the CTA the phone shrinks a little so the DM pill sits clear below it
            u = min(1.0, max(0.0, (t - seg_start['cta']) / 0.5))
            kc = u * u * (3 - 2 * u)
            cy -= kc * H * 0.015
            ph = P.phone_rgba(track.screen(t))
            img = P.composite(img, ph, W / 2, cy, 1.0 - 0.16 * kc, yaw, roll)
        img = D.letterbox(img, 0.035)
        frame = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        lt = t - seg[1]
        heads = cfg["heads"]
        if seg[0] == "cover":
            D.shadow_text(d, (W / 2, H * 0.085), "Æ  AETHERA", F("mono", 40), fill=(*AMBER, 255), sh=3)
            for i, line in enumerate(cfg.get("cover", heads["hook"])):
                f = D.fit(F, "title", 100, line, W * 0.92)
                D.shadow_text(d, (W / 2, H * (0.17 + i * 0.068)), line, f,
                              fill=(255, 255, 255, 255) if i == 0 else (*AMBER, 255), sh=7)
        elif seg[0] == "cta":
            headline(d, ["Recite nam šta", "želite izgraditi."], lt, F, size=88)
            pop = A.MR.ease_out_back((lt - 0.6) / 0.4)
            if pop > 0:
                f = F("bold", 52)
                txt = "Pišite nam u DM"
                bb = d.textbbox((0, 0), txt, font=f, anchor="lt")
                pw, phh = (bb[2] - bb[0] + 110) * pop, 108 * pop
                cx, cyy = W / 2, H * 0.915
                d.rounded_rectangle((cx - pw / 2 + 4, cyy - phh / 2 + 7, cx + pw / 2 + 4,
                                     cyy + phh / 2 + 7), phh / 2, fill=(0, 0, 0, 110))
                d.rounded_rectangle((cx - pw / 2, cyy - phh / 2, cx + pw / 2, cyy + phh / 2),
                                    phh / 2, fill=AMBER)
                if pop > 0.6:
                    d.text((cx, cyy + 2), txt, font=f, fill=(17, 17, 17), anchor="mm")
        else:
            headline(d, heads[seg[0]], lt, F)
        d.text((W - 40, H * 0.05), "@ai.aethera", font=F("mono", 24), fill=(255, 255, 255, 140),
               anchor="rm")
        frame.alpha_composite(ov)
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
