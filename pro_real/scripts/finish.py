"""
PRO_REAL stage 8 — post-processing (glow, contrast, grade, vignette, CA, grain).

Pure numpy, no re-render. Runs anywhere: system Python with Pillow,
or inside Blender's Python (falls back to bpy image IO when Pillow is missing).

    python finish.py stage_7_rain.png stage_8_post.png --strength 1.0 --seed 7
"""
import argparse

import numpy as np


# ---------------------------------------------------------------------------
# IO
# ---------------------------------------------------------------------------

def load(path):
    try:
        from PIL import Image
        im = Image.open(path)
        if im.mode in ("I;16", "I;16B", "I"):
            a = np.asarray(im, dtype=np.float32) / 65535.0
            a = np.stack([a] * 3, -1)
        else:
            a = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
        return a
    except ImportError:
        import bpy
        img = bpy.data.images.load(path, check_existing=False)
        img.colorspace_settings.name = "Non-Color"   # raw stored values
        w, h = img.size
        a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
        bpy.data.images.remove(img)
        return a


def save(path, a):
    a = np.clip(a, 0, 1)
    try:
        from PIL import Image
        Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(path)
    except ImportError:
        import bpy
        h, w, _ = a.shape
        img = bpy.data.images.new("pro_real_post", w, h, alpha=False)
        img.colorspace_settings.name = "Non-Color"
        rgba = np.concatenate([a[::-1], np.ones((h, w, 1), np.float32)], -1)
        img.pixels[:] = rgba.ravel()
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
        bpy.data.images.remove(img)


# ---------------------------------------------------------------------------
# filters
# ---------------------------------------------------------------------------

def _box1d(a, r, axis):
    if r < 1:
        return a
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    p = np.pad(a, pad, mode="edge")
    c = np.cumsum(p, axis=axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def blur(a, sigma):
    """Gaussian approximation: 3 box passes per axis (fast, dependency-free)."""
    if sigma < 0.5:
        return a
    r = max(1, int(round(np.sqrt(12 * sigma * sigma / 3 + 1) / 2)))
    out = a
    for _ in range(3):
        out = _box1d(out, r, 0)
        out = _box1d(out, r, 1)
    return out


def lum(a):
    return a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722


def radial_scale(ch, s):
    """Scale one channel around the centre (bilinear) — chromatic aberration."""
    h, w = ch.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cy, cx = (h - 1) / 2, (w - 1) / 2
    sx = cx + (xx - cx) / s
    sy = cy + (yy - cy) / s
    x0 = np.clip(np.floor(sx).astype(int), 0, w - 2)
    y0 = np.clip(np.floor(sy).astype(int), 0, h - 2)
    fx = np.clip(sx - x0, 0, 1)
    fy = np.clip(sy - y0, 0, 1)
    a = ch[y0, x0] * (1 - fx) + ch[y0, x0 + 1] * fx
    b = ch[y0 + 1, x0] * (1 - fx) + ch[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


# ---------------------------------------------------------------------------
# the look
# ---------------------------------------------------------------------------

def finish(src, dst, strength=1.0, seed=7, grain=1.0, glow=1.0, vignette=1.0,
           contrast=1.0, warm=1.0):
    a = load(src)
    h, w, _ = a.shape
    k = strength
    res = min(1.0, (w / 1080.0)) ** 0.5     # grain/CA scale with resolution
    lin = np.power(np.clip(a, 0, 1), 2.2) * (1 + 0.12 * k)   # small gain

    # 1) GLOW — soft-knee threshold, three radii (tight core, halo, atmosphere)
    L = lum(lin)
    t = 0.28
    knee = np.clip((L - t) / (1 - t), 0, None) ** 1.5
    bright = lin * (knee / np.maximum(L, 1e-5))[..., None]
    b1 = blur(bright, w * 0.004)
    b2 = blur(bright, w * 0.016)
    b3 = blur(bright, w * 0.055)
    bloom = 0.9 * b1 + 0.75 * b2 + 0.6 * b3
    bloom *= np.array([1.0, 0.93, 0.82], np.float32) ** warm   # warm lamp bloom
    # halation: red fringe around strong highlights (film)
    hal = blur(bright, w * 0.01) * np.array([0.35, 0.08, 0.02], np.float32)
    lin = lin + (bloom * 1.25 + hal) * k * glow

    d = np.power(np.clip(lin, 0, None), 1 / 2.2)
    d = d / (1 + np.maximum(d - 1, 0))          # soft clip over 1.0

    # 2) CONTRAST — pivoted S-curve + tiny black lift
    piv = 0.42
    c = 1 + 0.12 * k * contrast
    d = piv + (d - piv) * c
    s = np.clip(d, 0, 1)
    d = d + (s * s * (3 - 2 * s) - s) * 0.22 * k * contrast
    d = d * (1 - 0.015 * k) + 0.015 * k

    # 3) GRADE — teal shadows / warm highlights, slight desat in deep shadows
    Ld = lum(np.clip(d, 0, 1))[..., None]
    shadow = (1 - Ld) ** 2
    high = Ld ** 2
    d = d + shadow * np.array([-0.012, 0.004, 0.022], np.float32) * k
    d = d + high * np.array([0.03, 0.012, -0.02], np.float32) * k * warm
    grey = Ld
    d = d * (1 - 0.12 * k * shadow) + grey * 0.12 * k * shadow

    # 4) CHROMATIC ABERRATION — very subtle lens fringe
    if k > 0:
        d[..., 0] = radial_scale(d[..., 0], 1 + 0.0016 * k)
        d[..., 2] = radial_scale(d[..., 2], 1 - 0.0016 * k)

    # 5) VIGNETTE — elliptical, darker at the bottom/top corners
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w / 2) / (w / 2)
    ny = (yy - h / 2) / (h / 2)
    r = np.sqrt(nx * nx * 0.9 + ny * ny * 0.6)
    vig = 1 - 0.32 * k * vignette * np.clip(r - 0.3, 0, None) ** 1.6
    d = d * vig[..., None]

    # 6) FILM GRAIN — luma grain, strongest in mid-tones, slightly soft
    rng = np.random.default_rng(seed)
    g = rng.normal(0, 1, (h, w)).astype(np.float32)
    g = 0.7 * g + 0.3 * blur(g[..., None], 0.8)[..., 0]
    Ld = lum(np.clip(d, 0, 1))
    amp = (0.008 + 0.016 * 4 * Ld * (1 - Ld)) * k * grain * res
    d = d + (g * amp)[..., None]

    save(dst, d)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--strength", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--grain", type=float, default=1.0)
    ap.add_argument("--glow", type=float, default=1.0)
    ap.add_argument("--vignette", type=float, default=1.0)
    ap.add_argument("--contrast", type=float, default=1.0)
    ap.add_argument("--warm", type=float, default=1.0)
    a = ap.parse_args()
    finish(a.src, a.dst, a.strength, a.seed, a.grain, a.glow, a.vignette, a.contrast, a.warm)
    print("saved", a.dst)


if __name__ == "__main__":
    main()
