"""
PRO_REAL reel, "pill" style — for step-profile scenes (street).

    hook      final frame + title pill ("Claude + Blender")
    8 steps   diagonal wipe from the previous step, progress bar "03/08",
              numbered label pill, mono caption with REAL scene statistics
    shots     the cinematic ending shots rendered by run_pipeline --shots
    cta       hero shot + call-to-action pill + three claims
    end       dimmed frame + handle, fade out

Works from stills (adds one continuous digital push-in) or from real camera
frames (run_pipeline --dolly N / --shot-frames N). Called by make_reel.py.
"""
import json
import os
import subprocess

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "assets", "fonts")
ACCENT = (255, 122, 69)
INK = (18, 18, 22)
WHITE = (255, 255, 255)

BOLD_CANDIDATES = [os.path.join(FONTS, "Inter-Bold.otf"), "C:/Windows/Fonts/seguisb.ttf",
                   "C:/Windows/Fonts/arialbd.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
SEMI_CANDIDATES = [os.path.join(FONTS, "Inter-SemiBold.otf")] + BOLD_CANDIDATES
MONO_CANDIDATES = [os.path.join(FONTS, "DejaVuSansMono.ttf"), "C:/Windows/Fonts/consola.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]

TEXT = {
    "en": dict(
        labels=["Model", "Color", "Texture", "Materials", "Sky", "Lights", "Air", "Rain"],
        caps=["{parts} parts · {tris} triangles", "{materials} materials",
              "drawn by code · 0 downloads", "{nodes} shader nodes",
              "procedural clouds · no HDRI", "{lights} lights · placed one by one",
              "haze · light shafts", "wet street · puddles · streaks"],
        title="Claude + Blender", cta=("Comment", "SCENE"),
        claims=["no scans", "no downloaded textures", "no AI video"]),
    "tr": dict(
        labels=["Model", "Renk", "Doku", "Malzeme", "Gökyüzü", "Işıklar", "Hava", "Yağmur"],
        caps=["{parts} parça · {tris} üçgen", "{materials} malzeme",
              "kodla çizildi · 0 indirme", "{nodes} shader node",
              "prosedürel bulut · HDRI yok", "{lights} ışık · tek tek yerleştirildi",
              "pus · ışık huzmeleri", "ıslak sokak · birikinti · yağmur"],
        title="Claude + Blender", cta=("Yoruma yaz", "SAHNE"),
        claims=["tarama yok", "hazır doku yok", "AI video yok"]),
    "bs": dict(
        labels=["Model", "Boja", "Tekstura", "Materijali", "Nebo", "Svjetla", "Zrak", "Kiša"],
        caps=["{parts} dijelova · {tris} trouglova", "{materials} materijala",
              "nacrtano kodom · 0 preuzimanja", "{nodes} shader nodova",
              "proceduralni oblaci · bez HDRI", "{lights} svjetala · jedno po jedno",
              "izmaglica · zrake svjetla", "mokra ulica · lokve · kiša"],
        title="Claude + Blender", cta=("Komentariši", "SCENA"),
        claims=["bez skenova", "bez preuzetih tekstura", "bez AI videa"]),
}
# which piece of the skill does the step (real names — the caption is not decoration)
TAGS = ["street.py", "specs()", "pro_real_ext.py", "make_material()", "world_dusk()",
        "light_practicals()", "fog_volume()", "rain_streaks()"]


def _font(cands, size):
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, max(8, int(size)))
    return ImageFont.load_default()


class Fonts:
    def __init__(self):
        self.c = {}

    def get(self, kind, size):
        key = (kind, int(size))
        if key not in self.c:
            self.c[key] = _font({"bold": BOLD_CANDIDATES, "semi": SEMI_CANDIDATES,
                                 "mono": MONO_CANDIDATES}[kind], size)
        return self.c[key]


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def fmt_int(n):
    return f"{int(n):,}".replace(",", " ")


def fmt_big(n):
    n = float(n)
    if n >= 1e6:
        return f"{n / 1e6:.1f}M"
    if n >= 1e4:
        return f"{n / 1e3:.0f}K"
    if n >= 1e3:
        return f"{n / 1e3:.1f}K"
    return str(int(n))


# ---------------------------------------------------------------------------
# footage
# ---------------------------------------------------------------------------

class Clip:
    """A still or a frame sequence, pre-scaled to cover the canvas."""

    def __init__(self, paths, W, H, over):
        self.paths, self.W, self.H, self.over = paths, W, H, over
        self.cache = {}

    @property
    def is_seq(self):
        return len(self.paths) > 1

    def _load(self, i):
        if i not in self.cache:
            if len(self.cache) > 3:
                self.cache.pop(next(iter(self.cache)))
            im = Image.open(self.paths[i]).convert("RGB")
            tw, th = int(self.W * self.over), int(self.H * self.over)
            s = max(tw / im.width, th / im.height)
            im = im.resize((max(tw, round(im.width * s)), max(th, round(im.height * s))),
                           Image.LANCZOS)
            l, t = (im.width - tw) // 2, (im.height - th) // 2
            self.cache[i] = im.crop((l, t, l + tw, t + th))
        return self.cache[i]

    def frame(self, u, zoom=1.0, cx=0.5, cy=0.5):
        """u = 0..1 position inside the clip (picks the frame of a sequence)."""
        i = min(len(self.paths) - 1, max(0, int(round(u * (len(self.paths) - 1)))))
        big = self._load(i)
        bw, bh = big.size
        cw, ch = bw / zoom, bh / zoom
        x0 = min(max(bw * cx - cw / 2, 0), bw - cw)
        y0 = min(max(bh * cy - ch / 2, 0), bh - ch)
        return big.resize((self.W, self.H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


def seq_paths(d):
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(".png"))


def gather(renders, W, H):
    mpath = os.path.join(renders, "manifest.json")
    man = json.load(open(mpath)) if os.path.exists(mpath) else {}
    defs = man.get("step_defs") or [dict(n=i + 1, key=k) for i, k in enumerate(
        ["model", "color", "texture", "materials", "sky", "lights", "air", "rain"])]
    steps = []
    for d in defs:
        ddir = os.path.join(renders, "dolly", f"step_{d['n']}")
        still = os.path.join(renders, f"stage_{d['n']}_{d['key']}.png")
        if os.path.isdir(ddir) and seq_paths(ddir):
            steps.append(Clip(seq_paths(ddir), W, H, 1.0))
        elif os.path.exists(still):
            steps.append(Clip([still], W, H, 1.14))
        else:
            raise SystemExit(f"missing render for step {d['n']}: {still}")
    final = os.path.join(renders, "final.png")
    if not os.path.exists(final):
        final = steps[-1].paths[-1]
    shots = {}
    for name, info in (man.get("shots") or {}).items():
        if info.get("dir") and os.path.isdir(os.path.join(renders, info["dir"])):
            shots[name] = Clip(seq_paths(os.path.join(renders, info["dir"])), W, H, 1.0)
        elif info.get("file") and os.path.exists(os.path.join(renders, info["file"])):
            shots[name] = Clip([os.path.join(renders, info["file"])], W, H, 1.14)
    hook_dir = os.path.join(renders, "shots", "open")
    if os.path.isdir(hook_dir) and seq_paths(hook_dir):
        shots["_open"] = Clip(seq_paths(hook_dir), W, H, 1.0)
    return man, defs, steps, Clip([final], W, H, 1.14), shots


# ---------------------------------------------------------------------------
# drawing
# ---------------------------------------------------------------------------

def glass(ov, box, radius, alpha=178, border=46):
    d = ImageDraw.Draw(ov)
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0 + 4, x1, y1 + 6), radius, fill=(0, 0, 0, 60))
    d.rounded_rectangle(box, radius, fill=(*INK, alpha), outline=(255, 255, 255, border), width=2)


def draw_title(ov, F, W, H, u, text, a):
    d = ImageDraw.Draw(ov)
    f = F.get("bold", 40 * u)
    tw = d.textlength(text, font=f)
    dot = 13 * u
    pw, ph = tw + 3 * dot + 70 * u, 86 * u
    x0, y0 = 36 * u, H * 0.105 - (1 - a) * 30 * u
    glass(ov, (x0, y0, x0 + pw, y0 + ph), ph / 2, alpha=int(190 * a), border=int(50 * a))
    cy = y0 + ph / 2
    d.ellipse((x0 + 30 * u, cy - dot, x0 + 30 * u + 2 * dot, cy + dot), fill=(*ACCENT, int(255 * a)))
    d.text((x0 + 30 * u + 2 * dot + 18 * u, cy), text, font=f, fill=(255, 255, 255, int(255 * a)),
           anchor="lm")


def draw_progress(ov, F, W, H, u, k, n, frac):
    d = ImageDraw.Draw(ov)
    x0, x1, y0 = 36 * u, W - 36 * u, H * 0.105
    ph = 50 * u
    glass(ov, (x0, y0, x1, y0 + ph), ph / 2)
    cy = y0 + ph / 2
    f = F.get("mono", 21 * u)
    d.text((x0 + 22 * u, cy), f"{k:02d}", font=f, fill=WHITE, anchor="lm")
    wk = d.textlength(f"{k:02d}", font=f)
    d.text((x0 + 22 * u + wk, cy), f"/{n:02d}", font=f, fill=(255, 255, 255, 120), anchor="lm")
    bx0 = x0 + 22 * u + wk + d.textlength(f"/{n:02d}", font=f) + 20 * u
    bx1 = x1 - 26 * u
    gap = 9 * u
    seg = (bx1 - bx0 - gap * (n - 1)) / n
    hh = 5 * u
    for i in range(n):
        sx = bx0 + i * (seg + gap)
        d.rounded_rectangle((sx, cy - hh / 2, sx + seg, cy + hh / 2), hh / 2,
                            fill=(255, 255, 255, 46))
        if i < k - 1:
            d.rounded_rectangle((sx, cy - hh / 2, sx + seg, cy + hh / 2), hh / 2, fill=WHITE)
        elif i == k - 1:
            d.rounded_rectangle((sx, cy - hh / 2, sx + max(hh, seg * frac), cy + hh / 2), hh / 2,
                                fill=ACCENT)


def draw_step(ov, F, W, H, u, k, label, tag, cap, a_label, a_cap):
    d = ImageDraw.Draw(ov)
    if a_label > 0:
        f = F.get("bold", 54 * u)
        tw = d.textlength(label, font=f)
        ph = 100 * u
        r = 37 * u
        x0 = 36 * u
        y0 = H * 0.662 + (1 - a_label) * 26 * u
        pw = 14 * u + 2 * r + 22 * u + tw + 40 * u
        glass(ov, (x0, y0, x0 + pw, y0 + ph), ph / 2, alpha=int(188 * a_label),
              border=int(46 * a_label))
        cx, cy = x0 + 14 * u + r, y0 + ph / 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(*ACCENT, int(255 * a_label)))
        d.text((cx, cy + 1 * u), str(k), font=F.get("bold", 36 * u),
               fill=(255, 255, 255, int(255 * a_label)), anchor="mm")
        d.text((cx + r + 22 * u, cy), label, font=f, fill=(255, 255, 255, int(255 * a_label)),
               anchor="lm")
    if a_cap > 0:
        f = F.get("mono", 21 * u)
        tw1 = d.textlength(tag + " ", font=f)
        tw2 = d.textlength(cap, font=f)
        ph = 48 * u
        x0 = 36 * u
        y0 = H * 0.662 + 114 * u + (1 - a_cap) * 14 * u
        glass(ov, (x0, y0, x0 + tw1 + tw2 + 40 * u, y0 + ph), 14 * u, alpha=int(170 * a_cap),
              border=int(40 * a_cap))
        cy = y0 + ph / 2
        d.text((x0 + 20 * u, cy), tag, font=f, fill=(*ACCENT, int(255 * a_cap)), anchor="lm")
        d.text((x0 + 20 * u + tw1, cy), cap, font=f, fill=(255, 255, 255, int(235 * a_cap)),
               anchor="lm")


def draw_cta(ov, F, W, H, u, cta, claims, a, a2, question=""):
    d = ImageDraw.Draw(ov)
    if question and a > 0:
        fq = F.get("bold", 50 * u)
        d.text((W / 2, H * 0.655 - 58 * u + (1 - a) * 30 * u), question, font=fq,
               fill=(255, 255, 255, int(255 * a)), anchor="mm", stroke_width=int(2 * u),
               stroke_fill=(0, 0, 0, int(120 * a)))
    f1 = F.get("semi", 44 * u)
    f2 = F.get("bold", 44 * u)
    t1, t2 = cta
    w1 = d.textlength(t1, font=f1)
    w2 = d.textlength(t2, font=f2)
    ph = 108 * u
    cap_w = w2 + 60 * u
    pw = 40 * u + w1 + 26 * u + cap_w + 14 * u
    x0 = (W - pw) / 2
    y0 = H * 0.655 + (1 - a) * 30 * u
    glass(ov, (x0, y0, x0 + pw, y0 + ph), ph / 2, alpha=int(195 * a), border=int(50 * a))
    cy = y0 + ph / 2
    d.text((x0 + 40 * u, cy), t1, font=f1, fill=(255, 255, 255, int(255 * a)), anchor="lm")
    kx0 = x0 + 40 * u + w1 + 26 * u
    d.rounded_rectangle((kx0, cy - 40 * u, kx0 + cap_w, cy + 40 * u), 40 * u,
                        fill=(255, 255, 255, int(255 * a)))
    d.text((kx0 + cap_w / 2, cy + 1 * u), t2, font=f2, fill=(*INK, int(255 * a)), anchor="mm")
    if a2 > 0 and claims:
        f = F.get("mono", 19 * u)
        s = "  ·  ".join(claims)
        tw = d.textlength(s, font=f)
        yy = y0 + ph + 22 * u
        glass(ov, ((W - tw) / 2 - 22 * u, yy, (W + tw) / 2 + 22 * u, yy + 44 * u), 14 * u,
              alpha=int(150 * a2), border=int(36 * a2))
        d.text((W / 2, yy + 22 * u), s, font=f, fill=(255, 255, 255, int(225 * a2)), anchor="mm")


def draw_end_lines(ov, F, W, H, u, lines, a):
    if not lines or a <= 0:
        return
    d = ImageDraw.Draw(ov)
    for k, txt in enumerate(lines):
        f = F.get("bold" if k == 0 else "semi", (34 if k == 0 else 30) * u)
        col = (255, 255, 255) if k == 0 else ACCENT
        d.text((W / 2, H * 0.5 + (70 + 52 * k) * u), txt, font=f, fill=(*col, int(255 * a)),
               anchor="mm")


def draw_handle(ov, F, W, H, u, handle, a, big=False):
    if not handle:
        return
    d = ImageDraw.Draw(ov)
    h = handle if handle.startswith("@") else "@" + handle
    if big:
        f = F.get("bold", 46 * u)
        tw = d.textlength(h, font=f)
        r = 26 * u
        cx = W / 2 - tw / 2 - 20 * u
        d.ellipse((cx - r, H * 0.5 - r, cx + r, H * 0.5 + r), outline=(255, 255, 255, int(255 * a)),
                  width=int(5 * u))
        d.ellipse((cx - r * 0.42, H * 0.5 - r * 0.42, cx + r * 0.42, H * 0.5 + r * 0.42),
                  fill=(*ACCENT, int(255 * a)))
        d.text((cx + r + 18 * u, H * 0.5), h, font=f, fill=(255, 255, 255, int(255 * a)),
               anchor="lm")
    else:
        f = F.get("semi", 22 * u)
        d.text((W - 40 * u, H * 0.2), h.upper(), font=f, fill=(255, 255, 255, int(200 * a)),
               anchor="rm", stroke_width=int(1 * u), stroke_fill=(0, 0, 0, int(90 * a)))


def wipe(prev, cur, p, W, H, u):
    """Diagonal wipe left -> right with a thin bright edge."""
    slant = W * 0.22
    x = -slant + (W + 2 * slant) * smooth(p)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon([(0, 0), (x + slant, 0), (x - slant, H), (0, H)], fill=255)
    out = Image.composite(cur, prev, mask)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.line([(x + slant, 0), (x - slant, H)], fill=(255, 214, 190, 120), width=int(14 * u))
    ov = ov.filter(ImageFilter.GaussianBlur(7 * u))
    ImageDraw.Draw(ov).line([(x + slant, 0), (x - slant, H)], fill=(255, 255, 255, 255),
                            width=max(2, int(3 * u)))
    out = out.convert("RGBA")
    out.alpha_composite(ov)
    return out.convert("RGB")


def whip(a, b, p, H, down=True):
    """Fast vertical push with motion smear between two shots."""
    e = smooth(p)
    off = int(e * H)
    out = Image.new("RGB", a.size)
    if down:
        out.paste(a, (0, off))
        out.paste(b, (0, off - H))
    else:
        out.paste(a, (0, -off))
        out.paste(b, (0, H - off))
    speed = 4 * p * (1 - p)
    if speed > 0.05:
        r = int(46 * speed)
        acc = None
        for dy in (-r, -r // 2, 0, r // 2, r):
            sh = out.transform(out.size, Image.AFFINE, (1, 0, 0, 0, 1, dy), resample=Image.NEAREST)
            acc = sh if acc is None else Image.blend(acc, sh, 0.5 if dy != 0 else 0.34)
        out = Image.blend(out, acc, 0.85)
    return out


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def render(args):
    W, H = (int(v) for v in args.size.lower().split("x"))
    fps = args.fps
    u = W / 720.0
    F = Fonts()
    man, defs, steps, final, shots = gather(args.renders, W, H)
    T = dict(TEXT[args.lang])
    if args.labels:
        T.update(json.load(open(args.labels, encoding="utf-8")))
    if args.title:
        T["title"] = args.title
    if args.cta or args.cta_key:
        T["cta"] = (args.cta or T["cta"][0], args.cta_key or T["cta"][1])
    if args.claims:
        T["claims"] = [c.strip() for c in args.claims.split("|") if c.strip()]
    handle = args.handle or args.watermark
    n = len(steps)

    st = (man.get("stages") or {})
    last_stats = {}
    for d in defs:
        s = (st.get(str(d["n"])) or {}).get("stats") or {}
        if s:
            last_stats = s
    def cap_for(i):
        s = (st.get(str(defs[i]["n"])) or {}).get("stats") or last_stats
        vals = dict(parts=fmt_int(s.get("parts", 0)), tris=fmt_big(s.get("triangles", 0)),
                    meshes=fmt_int(s.get("meshes", 0)), materials=fmt_int(s.get("materials", 0)),
                    nodes=fmt_int(s.get("shader_nodes", 0)), lights=fmt_int(s.get("lights", 0)),
                    emissive=fmt_int(s.get("emissive_materials", 0)))
        try:
            return T["caps"][i].format(**vals)
        except (KeyError, IndexError):
            return T["caps"][i] if i < len(T["caps"]) else ""

    order = [k for k in (args.shot_order.split(",") if args.shot_order else ["birds", "fly"])
             if k in shots]
    hero = shots.get("hero", final)

    segs = [("hook", args.hook_dur, None)]
    segs += [("step", args.step_dur, i) for i in range(n)]
    segs += [("shot", args.shot_dur, k) for k in order]
    segs += [("cta", args.cta_dur, None), ("end", args.end_dur, None)]
    timeline, t = [], 0.0
    for kind, dur, ref in segs:
        timeline.append((kind, t, dur, ref))
        t += dur
    total = t
    n_frames = int(round(total * fps))
    steps_t0 = timeline[1][1]
    steps_len = n * args.step_dur

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
    if args.music:
        cmd += ["-i", args.music, "-filter_complex",
                f"[1:a]atrim=0:{total:.2f},afade=t=out:st={max(0, total - 1.2):.2f}:d=1.2[a]",
                "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", args.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def step_frame(i, lt):
        clip = steps[i]
        if clip.is_seq:
            return clip.frame(lt / args.step_dur)
        gz = 1.0 + 0.11 * ((i * args.step_dur + lt) / steps_len)   # one continuous push
        return clip.frame(0, zoom=gz, cy=0.5)

    def shot_frame(key, lt, dur):
        clip = hero if key == "hero" else shots[key]
        pu = lt / dur
        if clip.is_seq:
            return clip.frame(pu)
        if key == "birds":
            return clip.frame(0, zoom=1.03 + 0.07 * pu, cy=0.46 + 0.07 * pu)
        return clip.frame(0, zoom=1.0 + 0.1 * pu, cy=0.5)

    wd = args.wipe
    for fi in range(n_frames):
        t = fi / fps
        kind, t0, dur, ref = next((s for s in timeline if s[1] <= t < s[1] + s[2]), timeline[-1])
        lt = t - t0
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if kind == "hook":
            img = (shots["_open"].frame(lt / dur) if "_open" in shots
                   else final.frame(0, zoom=1.02 + 0.05 * lt / dur))
            a = ease_out(lt / 0.4) * (1 - smooth((lt - (dur - 0.25)) / 0.25))
            draw_title(ov, F, W, H, u, T["title"], a)
            draw_handle(ov, F, W, H, u, handle, a)
        elif kind == "step":
            i = ref
            cur = step_frame(i, lt)
            if lt < wd:
                prev = ((shots["_open"].frame(1.0) if "_open" in shots else final.frame(0, zoom=1.07))
                        if i == 0
                        else step_frame(i - 1, args.step_dur + lt))
                img = wipe(prev, cur, lt / wd, W, H, u)
            else:
                img = cur
            draw_progress(ov, F, W, H, u, i + 1, n, min(1.0, lt / dur))
            out_a = 1 - smooth((lt - (dur - 0.16)) / 0.16) if i < n - 1 else 1.0
            draw_step(ov, F, W, H, u, i + 1, T["labels"][i], T.get("tags", TAGS)[i] if i < len(T.get("tags", TAGS)) else "",
                      cap_for(i), ease_out((lt - wd * 0.45) / 0.3) * out_a,
                      ease_out((lt - wd * 0.45 - 0.18) / 0.3) * out_a)
            draw_handle(ov, F, W, H, u, handle, 1.0)
        elif kind == "shot":
            img = shot_frame(ref, lt, dur)
            idx = order.index(ref)
            if lt < 0.2:
                prev = (step_frame(n - 1, args.step_dur) if idx == 0
                        else shot_frame(order[idx - 1], args.shot_dur, args.shot_dur))
                img = whip(prev, img, lt / 0.2, H, down=(idx % 2 == 0))
            draw_handle(ov, F, W, H, u, handle, 1.0)
        elif kind == "cta":
            img = shot_frame("hero", lt, dur + args.end_dur)
            if lt < 0.2:
                prev = (shot_frame(order[-1], args.shot_dur, args.shot_dur) if order
                        else step_frame(n - 1, args.step_dur))
                img = whip(prev, img, lt / 0.2, H, down=(len(order) % 2 == 0))
            draw_cta(ov, F, W, H, u, T["cta"], T["claims"], ease_out((lt - 0.35) / 0.4),
                     ease_out((lt - 0.7) / 0.4), question=T.get("cta_q", ""))
            draw_handle(ov, F, W, H, u, handle, 1.0)
        else:  # end card
            img = shot_frame("hero", args.cta_dur + lt, args.cta_dur + dur)
            dim = smooth(lt / 0.5) * 0.72
            fade = smooth((lt - (dur - 0.6)) / 0.6)
            img = Image.blend(img, Image.new("RGB", (W, H), (6, 6, 9)), min(1.0, dim + fade * 0.3))
            draw_cta(ov, F, W, H, u, T["cta"], T["claims"], 1 - smooth(lt / 0.35),
                     1 - smooth(lt / 0.35), question=T.get("cta_q", ""))
            draw_handle(ov, F, W, H, u, handle, smooth((lt - 0.25) / 0.4) * (1 - fade), big=True)
            draw_end_lines(ov, F, W, H, u, T.get("end_lines"), smooth((lt - 0.4) / 0.4) * (1 - fade))
        img = img.convert("RGBA")
        img.alpha_composite(ov)
        proc.stdin.write(img.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()
    print(f"saved {args.out}  ({total:.1f}s, {n_frames} frames, pill style)")


def grid(args):
    """2x4 labelled carousel image of the 8 steps."""
    tw, th = 540, 960
    F = Fonts()
    man, defs, steps, final, shots = gather(args.renders, tw, th)
    T = TEXT[args.lang]
    out = Image.new("RGB", (tw * 4, th * 2), (10, 10, 12))
    for i, clip in enumerate(steps[:8]):
        clip.over = 1.0
        im = clip.frame(0).convert("RGBA")
        ov = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        draw_step(ov, F, tw, th, tw / 720.0 * 1.25, i + 1, T["labels"][i], "", "", 1.0, 0.0)
        im.alpha_composite(ov)
        out.paste(im.convert("RGB"), ((i % 4) * tw, (i // 4) * th))
    out.save(args.grid, quality=92)
    print("saved", args.grid)
