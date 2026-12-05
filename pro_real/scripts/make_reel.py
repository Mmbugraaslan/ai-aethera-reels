"""
PRO_REAL reel maker — turns the 9 stage renders into the vertical
"I got from HERE to HERE · 8 steps" breakdown video (Reels / TikTok / Shorts).

    python make_reel.py --renders pro_real_renders --out pro_real_reel.mp4
    python make_reel.py --renders r --out reel_tr.mp4 --lang tr --watermark ai.aethera
    python make_reel.py --renders r --grid steps_grid.jpg        # carousel image

Needs: Pillow and ffmpeg on PATH.
Timeline (default ≈ 25 s @ 30 fps, 1080x1920):
    intro split (before | after) → "How? 8 steps" → 8 steps with wipe
    transitions, progress bar, number, yellow pill + subtitle → "to HERE" →
    claim lines → split ending with "Which step changed it the most?"
"""
import argparse
import json
import os
import subprocess

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_CANDIDATES = [
    os.path.join(HERE, "..", "assets", "fonts", "LilitaOne-Regular.ttf"),
    "C:/Windows/Fonts/seguibl.ttf", "C:/Windows/Fonts/ariblk.ttf",
    "/System/Library/Fonts/Supplemental/Arial Black.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

# Lilita One has no ğ ş ı İ č ć š ž đ … -> any string with chars beyond Latin-1
# is drawn with Baloo 2 ExtraBold (same rounded heavy look, full Latin Extended).
FALLBACK_FONT = os.path.join(HERE, "..", "assets", "fonts", "Baloo2-Variable.ttf")
_fallback_cache = {}


def fit(font, s):
    """Return a font that can draw every character of s."""
    if not any(ord(c) > 255 for c in s) or not os.path.exists(FALLBACK_FONT):
        return font
    if "Baloo" in str(getattr(font, "path", "")):
        return font
    size = font.size
    if size not in _fallback_cache:
        f = ImageFont.truetype(FALLBACK_FONT, int(size * 1.05))
        try:
            f.set_variation_by_name("ExtraBold")
        except Exception:
            pass
        _fallback_cache[size] = f
    return _fallback_cache[size]


YELLOW = (247, 214, 74)
INK = (17, 17, 17)
WHITE = (255, 255, 255)

LABELS = {
    "en": {
        "steps": [("model", "the real shapes"),
                  ("base colour", "one flat colour each"),
                  ("texture", "dirt, cracks and stains"),
                  ("shading", "wet, shiny or dull"),
                  ("lighting", "street lamp + blue window"),
                  ("fog", "now you can see the light"),
                  ("rain", "drops, splashes, rings"),
                  ("post-processing", "glow, contrast, film grain")],
        "got_from": "I got from", "to": "to", "here": "HERE",
        "how": "How?", "n_steps": "8 steps",
        "claim": ["0 downloaded models", "just Claude + Blender", "+ our own custom skills"],
        "question": ["Which step changed", "it the most?"],
        "badge": "Claude + Blender", "badge_sub": "+ our own custom skills",
    },
    "tr": {
        "steps": [("model", "gerçek şekiller"),
                  ("temel renk", "her yüzeye tek düz renk"),
                  ("doku", "kir, çatlak ve lekeler"),
                  ("yüzey", "ıslak, parlak ya da mat"),
                  ("ışık", "sokak lambası + mavi pencere"),
                  ("sis", "artık ışığı görebilirsin"),
                  ("yağmur", "damla, sıçrama, halka"),
                  ("post-prodüksiyon", "parlama, kontrast, film greni")],
        "got_from": "buradan", "to": "buraya", "here": "GELDİM",
        "how": "Nasıl?", "n_steps": "8 adım",
        "claim": ["0 hazır model", "sadece Claude + Blender", "+ kendi skill'lerimiz"],
        "question": ["Hangi adım", "en çok değiştirdi?"],
        "badge": "Claude + Blender", "badge_sub": "+ kendi skill'lerimiz",
    },
}
LABELS["tr"]["here_from"] = "BAŞLADIM"
LABELS["bs"] = {
    "steps": [("model", "prave forme"),
              ("osnovna boja", "jedna ravna boja"),
              ("tekstura", "prljavština, pukotine, mrlje"),
              ("sjenčenje", "mokro, sjajno ili mat"),
              ("svjetlo", "ulična lampa + plavi prozor"),
              ("magla", "sad vidiš svjetlo"),
              ("kiša", "kapi, prskanje, krugovi"),
              ("post-produkcija", "sjaj, kontrast, filmsko zrno")],
    "got_from": "krenuo sam", "to": "stigao do", "here": "OVDJE", "here_from": "ODAVDE",
    "how": "Kako?", "n_steps": "8 koraka",
    "claim": ["0 preuzetih modela", "samo Claude + Blender", "+ naši vlastiti skillovi"],
    "question": ["Koji korak je", "najviše promijenio?"],
    "badge": "Claude + Blender", "badge_sub": "+ naši vlastiti skillovi",
}


# ---------------------------------------------------------------------------
# drawing helpers
# ---------------------------------------------------------------------------

class Fonts:
    def __init__(self, path=None):
        self.path = path or next((p for p in FONT_CANDIDATES if os.path.exists(p)), None)
        self.cache = {}

    def __call__(self, size):
        size = max(8, int(size))
        if size not in self.cache:
            self.cache[size] = (ImageFont.truetype(self.path, size) if self.path
                                else ImageFont.load_default())
        return self.cache[size]


def text(d, xy, s, font, fill=WHITE, stroke=0, stroke_fill=INK, anchor="mm", shadow=True):
    font = fit(font, s)
    if shadow:
        off = max(2, font.size // 18)
        d.text((xy[0] + off, xy[1] + off), s, font=font, fill=(0, 0, 0, 150), anchor=anchor,
               stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
    d.text(xy, s, font=font, fill=fill, anchor=anchor, stroke_width=stroke,
           stroke_fill=stroke_fill)


def pill(d, center, s, font, bg=YELLOW, fg=INK, pad=(0.55, 0.28), outline=None, scale=1.0):
    font = fit(font, s)
    bbox = d.textbbox((0, 0), s, font=font, anchor="lt")
    tw, th = bbox[2] - bbox[0], font.size
    pw, ph = tw + 2 * pad[0] * font.size, th + 2 * pad[1] * font.size
    pw, ph = pw * scale, ph * scale
    x0, y0 = center[0] - pw / 2, center[1] - ph / 2
    r = ph / 2
    d.rounded_rectangle((x0 + 3, y0 + 5, x0 + pw + 3, y0 + ph + 5), r, fill=(0, 0, 0, 90))
    d.rounded_rectangle((x0, y0, x0 + pw, y0 + ph), r, fill=bg,
                        outline=outline, width=max(2, int(font.size * 0.06)) if outline else 0)
    d.text((center[0], center[1] + font.size * 0.04), s, font=font, fill=fg, anchor="mm")


def progress(d, W, H, step, total=8, y=0.135):
    bw = W * 0.66
    gap = W * 0.012
    seg = (bw - gap * (total - 1)) / total
    x = (W - bw) / 2
    hgt = H * 0.0085
    yy = H * y
    for i in range(total):
        x0 = x + i * (seg + gap)
        filled = i < step
        d.rounded_rectangle((x0 - 2, yy - 2, x0 + seg + 2, yy + hgt + 2), hgt, fill=(25, 25, 25, 200))
        d.rounded_rectangle((x0, yy, x0 + seg, yy + hgt), hgt / 2,
                            fill=YELLOW if filled else (200, 200, 200, 230))


def ease_out_back(t, s=1.7):
    t = max(0.0, min(1.0, t)) - 1
    return t * t * ((s + 1) * t + s) + 1


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------
# images
# ---------------------------------------------------------------------------

def load_cover(path, W, H, over=1.12):
    im = Image.open(path).convert("RGB")
    tw, th = int(W * over), int(H * over)
    s = max(tw / im.width, th / im.height)
    im = im.resize((max(tw, int(im.width * s)), max(th, int(im.height * s))), Image.LANCZOS)
    l = (im.width - tw) // 2
    t = (im.height - th) // 2
    return im.crop((l, t, l + tw, t + th))


def view(big, W, H, zoom, cy=0.5):
    """Crop a zoomed window from the oversized image (smooth push-in).
    zoom 1.0 = whole image; the image is pre-scaled 1.12x so zooming stays sharp."""
    bw, bh = big.size
    cw, ch = bw / zoom, bh / zoom
    cx, cyy = bw / 2, bh * cy
    box = (cx - cw / 2, cyy - ch / 2, cx + cw / 2, cyy + ch / 2)
    return big.resize((W, H), Image.BILINEAR, box=box)


# ---------------------------------------------------------------------------
# reel
# ---------------------------------------------------------------------------

def find_renders(d):
    files = {}
    for f in os.listdir(d):
        if f.startswith("stage_") and f.endswith(".png"):
            try:
                files[int(f.split("_")[1])] = os.path.join(d, f)
            except ValueError:
                pass
    missing = [i for i in range(9) if i not in files]
    if missing:
        raise SystemExit(f"missing stage renders: {missing} in {d}")
    return files


def build_timeline(step_dur, fps, claim_dur=2.6, end_dur=3.4, intro_dur=3.0):
    segs = [("intro", intro_dur), ("how", 1.3)]
    segs += [(f"step{i}", step_dur) for i in range(1, 9)]
    segs += [("to_here", 1.4), ("claim", claim_dur), ("ending", end_dur)]
    out, t = [], 0.0
    for name, dur in segs:
        out.append((name, t, dur))
        t += dur
    return out, t


def render_reel(args):
    W, H = (int(v) for v in args.size.lower().split("x"))
    fps = args.fps
    lab = json.load(open(args.labels)) if args.labels else LABELS[args.lang]
    base = LABELS[args.lang]
    lab = {**base, **lab}
    if args.badge:
        lab["badge"] = args.badge
    if args.badge_sub:
        lab["badge_sub"] = args.badge_sub
    F = Fonts(args.font)
    files = find_renders(args.renders)
    big = {i: load_cover(files[i], W, H) for i in range(9)}
    timeline, total = build_timeline(args.step_dur, fps, args.claim_dur, args.end_dur,
                                     args.intro_dur)
    n_frames = int(round(total * fps))

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
    if args.music:
        cmd += ["-i", args.music, "-filter_complex",
                f"[1:a]atrim=0:{total:.2f},afade=t=out:st={max(0, total - 1.2):.2f}:d=1.2[a]",
                "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", args.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def seg_at(t):
        for name, t0, dur in timeline:
            if t0 <= t < t0 + dur:
                return name, t - t0, dur
        name, t0, dur = timeline[-1]
        return name, t - t0, dur

    for fi in range(n_frames):
        t = fi / fps
        name, lt, dur = seg_at(t)
        zoom = 1.0 + 0.09 * (t / total)            # one continuous dolly-in
        frame = draw_frame(name, lt, dur, t, zoom, big, W, H, F, lab, args)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    proc.wait()
    print(f"saved {args.out}  ({total:.1f}s, {n_frames} frames)")


def split(big_a, big_b, W, H, zoom, x_split):
    a = view(big_a, W, H, zoom)
    b = view(big_b, W, H, zoom)
    xs = int(x_split)
    out = b.copy()
    out.paste(a.crop((0, 0, xs, H)), (0, 0))
    return out


def divider(img, x, H, glow=True):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    if glow:
        d.rectangle((x - 10, 0, x + 10, H), fill=(190, 220, 255, 60))
    g = ov.filter(ImageFilter.GaussianBlur(8)) if glow else ov
    d2 = ImageDraw.Draw(g)
    d2.rectangle((x - 2, 0, x + 2, H), fill=(255, 255, 255, 255))
    img.paste(g, (0, 0), g)


def draw_frame(name, lt, dur, t, zoom, big, W, H, F, lab, args):
    if name in ("intro", "ending"):
        img = split(big[0], big[8], W, H, zoom, W / 2)
        divider(img, W // 2, H)
    elif name == "how":
        img = view(big[0], W, H, zoom)
    elif name.startswith("step"):
        k = int(name[4:])
        prev = big[k - 1] if k > 1 else big[0]
        cur = big[k]
        wipe = args.wipe
        if lt < wipe:
            x = smooth(lt / wipe) * W
            img = split(cur, prev, W, H, zoom, x)
            divider(img, int(x), H)
        else:
            img = view(cur, W, H, zoom)
    else:
        img = view(big[8], W, H, zoom)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    u = W / 720.0  # layout unit (designed at 720 wide)

    if name == "intro":
        pop = ease_out_back(lt / 0.45)
        bf = F(30 * u)
        bb = d.textbbox((0, 0), lab["badge"], font=bf, anchor="lt")
        bw, bh = bb[2] - bb[0] + 60 * u, 58 * u
        cx, cy = W / 2, H * 0.053
        d.rounded_rectangle((cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2), 16 * u,
                            fill=(255, 255, 255, 245))
        d.text((cx, cy + 2 * u), lab["badge"], font=fit(bf, lab["badge"]), fill=INK, anchor="mm")
        pill(d, (cx, cy + 50 * u), lab["badge_sub"], F(15 * u), scale=pop)
        small = F(34 * u)
        bigf = F(int(70 * u * (0.8 + 0.2 * pop)))
        here_l = lab.get("here_from", lab["here"])
        text(d, (W * 0.25, H * 0.6), lab["got_from"], small, stroke=int(3 * u))
        text(d, (W * 0.25, H * 0.663), here_l, bigf, fill=YELLOW, stroke=int(5 * u))
        text(d, (W * 0.75, H * 0.6), lab["to"], small, stroke=int(3 * u))
        text(d, (W * 0.75, H * 0.663), lab["here"], bigf, fill=YELLOW, stroke=int(5 * u))

    elif name == "how":
        pop = ease_out_back(lt / 0.35)
        text(d, (W / 2, H * 0.155), lab["how"], F(70 * u * pop + 1), fill=YELLOW, stroke=int(5 * u))
        text(d, (W / 2, H * 0.215), lab["n_steps"], F(40 * u), stroke=int(4 * u))

    elif name.startswith("step"):
        k = int(name[4:])
        title, sub = lab["steps"][k - 1]
        pop = ease_out_back((lt - args.wipe * 0.4) / 0.35)
        progress(d, W, H, k)
        if pop > 0:
            text(d, (W / 2, H * 0.19), str(k), F(78 * u * max(pop, 0.05)), fill=YELLOW,
                 stroke=int(6 * u))
            pill(d, (W / 2, H * 0.663), title, F(40 * u), scale=max(pop, 0.05))
            a = int(255 * smooth((lt - args.wipe) / 0.3))
            if a > 0:
                text(d, (W / 2, H * 0.722), sub, F(27 * u), fill=(255, 255, 255, a),
                     stroke=int(3 * u), stroke_fill=(0, 0, 0, a))

    elif name == "to_here":
        pop = ease_out_back(lt / 0.4)
        text(d, (W / 2, H * 0.29), lab["to"], F(34 * u), stroke=int(3 * u))
        text(d, (W / 2, H * 0.335), lab["here"], F(80 * u * pop + 1), fill=YELLOW,
             stroke=int(6 * u))

    elif name == "claim":
        for i, line in enumerate(lab["claim"]):
            a = int(255 * smooth((lt - i * 0.25) / 0.3))
            if a <= 0:
                continue
            col = (255, 255, 255, a) if i == 0 else (*YELLOW, a)
            text(d, (W / 2, H * (0.565 + i * 0.043)), line, F(36 * u), fill=col,
                 stroke=int(4 * u), stroke_fill=(0, 0, 0, a))

    elif name == "ending" and lab.get("cta"):
        # Aethera AI call to action instead of the engagement question
        for i, line in enumerate(lab["cta"]):
            a = int(255 * smooth((lt - i * 0.2) / 0.3))
            if a <= 0:
                continue
            text(d, (W / 2, H * (0.19 + i * 0.052)), line, F(50 * u),
                 fill=(255, 255, 255, a) if i == 0 else (*YELLOW, a), stroke=int(5 * u),
                 stroke_fill=(0, 0, 0, a))
        pop = ease_out_back((lt - 0.55) / 0.4)
        if pop > 0:
            pill(d, (W / 2, H * 0.68), lab["cta_button"], F(40 * u), scale=max(pop, 0.05))
            a = int(255 * smooth((lt - 0.9) / 0.3))
            if a > 0:
                text(d, (W / 2, H * 0.745), lab["cta_sub"], F(26 * u), fill=(255, 255, 255, a),
                     stroke=int(3 * u), stroke_fill=(0, 0, 0, a))
    elif name == "ending":
        for i, line in enumerate(lab["question"]):
            text(d, (W / 2, H * (0.2 + i * 0.045)), line, F(44 * u),
                 fill=WHITE if i == 0 else YELLOW, stroke=int(4 * u))
        hi = int(lt / 0.38) % 8
        for i, (title, _) in enumerate(lab["steps"]):
            col = 0 if i < 4 else 1
            row = i % 4
            cx = W * (0.25 if col == 0 else 0.75)
            cy = H * (0.69 + row * 0.047)
            appear = smooth((lt - i * 0.07) / 0.25)
            if appear <= 0:
                continue
            pill(d, (cx, cy), f"{i + 1} {title}", F(22 * u),
                 bg=YELLOW if i == hi else (255, 255, 255), scale=appear)

    if args.watermark:
        wf = F(22 * u)
        d.text((W - 24 * u, H - 30 * u), args.watermark, font=fit(wf, args.watermark), fill=(255, 255, 255, 140),
               anchor="rs", stroke_width=int(1.5 * u), stroke_fill=(0, 0, 0, 120))

    img = img.convert("RGBA")
    img.alpha_composite(ov)
    return img.convert("RGB")


def make_grid(args):
    """2x4 labelled carousel/thumbnail image of stages 1..8."""
    files = find_renders(args.renders)
    lab = LABELS[args.lang]
    tw, th = 540, 960
    F = Fonts(args.font)
    grid = Image.new("RGB", (tw * 4, th * 2), (10, 10, 12))
    for i in range(1, 9):
        im = load_cover(files[i], tw, th, over=1.0)
        d = ImageDraw.Draw(im, "RGBA")
        text(d, (tw / 2, th * 0.1), str(i), F(90), fill=YELLOW, stroke=6)
        pill(d, (tw / 2, th * 0.86), lab["steps"][i - 1][0], F(44))
        grid.paste(im, (((i - 1) % 4) * tw, ((i - 1) // 4) * th))
    grid.save(args.grid, quality=92)
    print("saved", args.grid)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--renders", required=True, help="folder with stage_0..stage_8 PNGs")
    ap.add_argument("--out", default="pro_real_reel.mp4")
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--step-dur", type=float, default=1.75)
    ap.add_argument("--wipe", type=float, default=0.38, help="wipe transition seconds")
    ap.add_argument("--claim-dur", type=float, default=2.6)
    ap.add_argument("--end-dur", type=float, default=3.4)
    ap.add_argument("--intro-dur", type=float, default=3.0)
    ap.add_argument("--lang", default="en", choices=sorted(LABELS))
    ap.add_argument("--labels", default="", help="JSON file overriding any label")
    ap.add_argument("--badge", default="")
    ap.add_argument("--badge-sub", default="")
    ap.add_argument("--watermark", default="")
    ap.add_argument("--music", default="")
    ap.add_argument("--font", default=None)
    ap.add_argument("--grid", default="", help="also/only write a 2x4 steps grid image")
    ap.add_argument("--grid-only", action="store_true")
    args = ap.parse_args()
    if args.grid:
        make_grid(args)
    if not args.grid_only:
        render_reel(args)


if __name__ == "__main__":
    main()
