"""
Phone mock-up UI for the Aethera website / booking reels.
Every screen is drawn with Pillow (no screenshots, no third-party logos);
business names are invented examples.

Screens: lock, calls, incoming, booking, calendar, search, oldsite, website,
feed, chat, brand. Each takes (lt = seconds since the screen appeared, spec).
"""
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SW, SH = 460, 996                       # screen size in output pixels
INTER = "/usr/share/fonts/opentype/inter/"
SYM = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_FC = {}


def font(kind, size):
    k = (kind, int(size))
    if k not in _FC:
        path = {"reg": INTER + "Inter-Regular.otf", "med": INTER + "Inter-Medium.otf",
                "semi": INTER + "Inter-SemiBold.otf", "bold": INTER + "Inter-Bold.otf",
                "black": INTER + "InterDisplay-Black.otf", "sym": SYM,
                "serif": "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"}[kind]
        _FC[k] = ImageFont.truetype(path, int(size))
    return _FC[k]


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def back(x, s=1.6):
    x = max(0.0, min(1.0, x)) - 1
    return x * x * ((s + 1) * x + s) + 1


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


INK = (20, 22, 28)
SUB = (110, 116, 128)
LINE = (228, 231, 236)
BG = (246, 247, 250)
RED = (226, 54, 54)
GREEN = (38, 176, 104)


def status_bar(d, dark=False, clock="09:41"):
    c = (255, 255, 255) if dark else INK
    d.text((34, 26), clock, font=font("semi", 19), fill=c, anchor="lm")
    for i in range(4):
        d.rectangle((SW - 108 + i * 8, 32 - i * 3, SW - 103 + i * 8, 34), fill=c)
    d.rounded_rectangle((SW - 64, 18, SW - 30, 34), 4, outline=c, width=2)
    d.rectangle((SW - 61, 21, SW - 40, 31), fill=c)


def tap(d, xy, lt, t0, dur=0.45):
    k = (lt - t0) / dur
    if 0 <= k <= 1:
        r = 14 + 26 * ease(k)
        a = int(160 * (1 - k))
        d.ellipse((xy[0] - r, xy[1] - r, xy[0] + r, xy[1] + r), fill=(255, 255, 255, a // 2),
                  outline=(40, 40, 40, a), width=3)


def notif(img, lt, items, top=66):
    """items: list of (t_appear, title, body, accent). Banners slide down and stack."""
    d = ImageDraw.Draw(img, "RGBA")
    shown = [it for it in items if lt >= it[0]]
    for j, (t0, title, body, acc) in enumerate(reversed(shown[-3:])):
        k = back((lt - t0) / 0.35)
        y = top + j * 104 - (1 - k) * 140
        if y < -100:
            continue
        a = int(240 * min(1, (lt - t0) / 0.15))
        d.rounded_rectangle((16, y, SW - 16, y + 92), 22, fill=(250, 250, 252, a))
        d.rounded_rectangle((30, y + 18, 70, y + 58), 10, fill=(*hexrgb(acc), a))
        d.text((50, y + 38), "✓" if "rezerv" in title.lower() or "termin" in title.lower()
               else "!", font=font("sym", 22), fill=(255, 255, 255, a), anchor="mm")
        d.text((84, y + 24), title, font=font("semi", 19), fill=(*INK, a), anchor="lm")
        d.text((84, y + 52), body, font=font("reg", 17), fill=(*SUB, a), anchor="lm")
        d.text((SW - 32, y + 24), "sada", font=font("reg", 15), fill=(*SUB, a), anchor="rm")


# ---------------------------------------------------------------------------
# screens
# ---------------------------------------------------------------------------

def scr_lock(lt, sp, assets):
    bg = assets.get("wall")
    img = (bg.copy() if bg is not None else Image.new("RGB", (SW, SH), (12, 14, 22))).convert("RGBA")
    shade = Image.new("RGBA", (SW, SH), (0, 0, 0, 90))
    img.alpha_composite(shade)
    d = ImageDraw.Draw(img, "RGBA")
    status_bar(d, dark=True, clock=sp.get("clock", "03:00"))
    d.text((SW / 2, 150), sp.get("day", "srijeda, 9. decembar"), font=font("med", 20),
           fill=(255, 255, 255, 230), anchor="mm")
    d.text((SW / 2, 230), sp.get("clock", "03:00"), font=font("black", 104),
           fill=(255, 255, 255, 245), anchor="mm")
    notif(img, lt, sp.get("notifs", []), top=330)
    return img


def scr_calls(lt, sp, assets):
    img = Image.new("RGBA", (SW, SH), (255, 255, 255, 255))
    d = ImageDraw.Draw(img, "RGBA")
    status_bar(d)
    d.text((28, 98), "Nedavni pozivi", font=font("bold", 32), fill=INK, anchor="lm")
    d.rounded_rectangle((28, 132, 230, 166), 17, fill=BG)
    d.text((129, 149), "Propušteni", font=font("semi", 16), fill=RED, anchor="mm")
    for i, (num, when) in enumerate(sp["rows"]):
        t0 = 0.15 + i * sp.get("gap", 0.45)
        if lt < t0:
            continue
        a = int(255 * ease((lt - t0) / 0.2))
        y = 200 + i * 86
        d.ellipse((28, y, 76, y + 48), fill=(*RED, int(a * 0.12)))
        d.text((52, y + 24), "☎", font=font("sym", 24), fill=(*RED, a), anchor="mm")
        d.text((92, y + 14), num, font=font("semi", 21), fill=(*RED, a), anchor="lm")
        d.text((92, y + 40), "Propušteni poziv", font=font("reg", 16), fill=(*SUB, a), anchor="lm")
        d.text((SW - 28, y + 24), when, font=font("reg", 16), fill=(*SUB, a), anchor="rm")
        d.line((92, y + 66, SW - 20, y + 66), fill=LINE, width=1)
    return img


def scr_incoming(lt, sp, assets):
    img = Image.new("RGBA", (SW, SH), (18, 20, 30, 255))
    d = ImageDraw.Draw(img, "RGBA")
    status_bar(d, dark=True)
    d.text((SW / 2, 200), sp.get("who", "Nepoznat broj"), font=font("semi", 34),
           fill=(255, 255, 255), anchor="mm")
    d.text((SW / 2, 244), "dolazni poziv...", font=font("reg", 20), fill=(190, 194, 204),
           anchor="mm")
    p = 0.5 + 0.5 * math.sin(lt * 9)
    for cx, col, ic in ((120, RED, "✕"), (SW - 120, GREEN, "☎")):
        r = 44 + 6 * p
        d.ellipse((cx - r, 820 - r, cx + r, 820 + r), fill=(*col, 255))
        d.text((cx, 820), ic, font=font("sym", 34), fill=(255, 255, 255), anchor="mm")
    return img


def _app_header(d, sp):
    acc = hexrgb(sp["accent"])
    d.rectangle((0, 0, SW, 168), fill=acc)
    status_bar(d, dark=True)
    d.text((28, 98), sp["brand"], font=font("bold", 30), fill=(255, 255, 255), anchor="lm")
    d.text((28, 134), sp.get("tag", "Online rezervacije"), font=font("med", 17),
           fill=(255, 255, 255, 220), anchor="lm")
    return acc


def scr_booking(lt, sp, assets):
    """Pick a day, a time slot, confirm. sp: brand, accent, service, days, slots, pick_day,
    pick_slot, t_day, t_slot, t_btn, t_ok, taken"""
    img = Image.new("RGBA", (SW, SH), (*BG, 255))
    d = ImageDraw.Draw(img, "RGBA")
    acc = _app_header(d, sp)
    d.text((28, 206), sp.get("service", "Usluga"), font=font("semi", 18), fill=SUB, anchor="lm")
    d.rounded_rectangle((28, 226, SW - 28, 284), 14, fill=(255, 255, 255))
    d.text((48, 255), sp.get("service_name", "Šišanje + brada · 40 min"), font=font("semi", 20),
           fill=INK, anchor="lm")
    # day strip
    d.text((28, 318), "Dan", font=font("semi", 18), fill=SUB, anchor="lm")
    days = sp.get("days", ["Pon 7", "Uto 8", "Sri 9", "Čet 10", "Pet 11"])
    w = (SW - 56 - 4 * 10) / 5
    pick_day = sp.get("pick_day", 2)
    for i, dd in enumerate(days):
        x0 = 28 + i * (w + 10)
        sel = i == pick_day and lt >= sp.get("t_day", 0.6)
        d.rounded_rectangle((x0, 340, x0 + w, 420), 16, fill=acc if sel else (255, 255, 255))
        a, b = dd.split(" ")
        c = (255, 255, 255) if sel else INK
        d.text((x0 + w / 2, 366), a, font=font("med", 16), fill=c if sel else SUB, anchor="mm")
        d.text((x0 + w / 2, 396), b, font=font("bold", 24), fill=c, anchor="mm")
    # slots
    d.text((28, 456), "Termin", font=font("semi", 18), fill=SUB, anchor="lm")
    slots = sp.get("slots", ["09:00", "09:30", "10:00", "10:30", "11:00", "11:30",
                             "12:00", "12:30", "13:00"])
    taken = set(sp.get("taken", [0, 3, 6]))
    cw = (SW - 56 - 2 * 12) / 3
    pick = sp.get("pick_slot", 4)
    for i, s in enumerate(slots):
        r, c = divmod(i, 3)
        x0, y0 = 28 + c * (cw + 12), 478 + r * 70
        sel = i == pick and lt >= sp.get("t_slot", 1.2)
        tk = i in taken
        fill = acc if sel else ((236, 238, 242) if tk else (255, 255, 255))
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + 56), 14, fill=fill,
                            outline=None if sel or tk else LINE, width=1)
        d.text((x0 + cw / 2, y0 + 28), s, font=font("semi", 20),
               fill=(255, 255, 255) if sel else ((170, 174, 182) if tk else INK), anchor="mm")
    # button
    by = 720 + 0
    pressed = sp.get("t_btn", 1.9)
    bp = 1 - 0.04 * math.exp(-((lt - pressed - 0.1) / 0.08) ** 2)
    bw = (SW - 56) * bp
    d.rounded_rectangle((SW / 2 - bw / 2, by, SW / 2 + bw / 2, by + 70), 20, fill=INK)
    d.text((SW / 2, by + 35), "Rezerviši termin", font=font("bold", 22), fill=(255, 255, 255),
           anchor="mm")
    # taps
    x_day = 28 + pick_day * (w + 10) + w / 2
    tap(d, (x_day, 380), lt, sp.get("t_day", 0.6) - 0.05)
    r, c = divmod(pick, 3)
    tap(d, (28 + c * (cw + 12) + cw / 2, 478 + r * 70 + 28), lt, sp.get("t_slot", 1.2) - 0.05)
    tap(d, (SW / 2, by + 35), lt, pressed)
    # confirmation sheet
    tk = sp.get("t_ok", 2.3)
    if lt >= tk:
        k = back((lt - tk) / 0.4)
        y0 = SH - 360 * k
        dim = Image.new("RGBA", (SW, SH), (0, 0, 0, int(110 * ease((lt - tk) / 0.3))))
        img.alpha_composite(dim)
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle((0, y0, SW, SH + 40), 34, fill=(255, 255, 255))
        d.ellipse((SW / 2 - 44, y0 + 40, SW / 2 + 44, y0 + 128), fill=GREEN)
        d.text((SW / 2, y0 + 84), "✓", font=font("sym", 46), fill=(255, 255, 255), anchor="mm")
        d.text((SW / 2, y0 + 172), "Rezervacija potvrđena", font=font("bold", 26), fill=INK,
               anchor="mm")
        d.text((SW / 2, y0 + 214), sp.get("ok_line", f"{days[pick_day]} · {slots[pick]}"),
               font=font("med", 20), fill=SUB, anchor="mm")
        d.text((SW / 2, y0 + 250), "Podsjetnik stiže dan ranije", font=font("reg", 17),
               fill=SUB, anchor="mm")
    return img


def scr_calendar(lt, sp, assets):
    img = Image.new("RGBA", (SW, SH), (*BG, 255))
    d = ImageDraw.Draw(img, "RGBA")
    acc = _app_header(d, {**sp, "tag": sp.get("tag", "Ova sedmica")})
    cols = ["Pon", "Uto", "Sri", "Čet", "Pet"]
    hours = list(range(9, 18))
    x0, y0 = 70, 210
    cw, rh = (SW - x0 - 18) / 5, 76
    for i, c in enumerate(cols):
        d.text((x0 + i * cw + cw / 2, y0 - 16), c, font=font("semi", 16), fill=SUB, anchor="mm")
    for j, h in enumerate(hours):
        d.text((18, y0 + j * rh + 12), f"{h}:00", font=font("reg", 14), fill=SUB, anchor="lm")
        d.line((x0, y0 + j * rh, SW - 18, y0 + j * rh), fill=LINE, width=1)
    rng = np.random.RandomState(sp.get("seed", 3))
    cells = [(i, j) for i in range(5) for j in range(len(hours))]
    rng.shuffle(cells)
    n = len(cells)
    fill_dur = sp.get("fill_dur", 2.6)
    for k, (i, j) in enumerate(cells):
        t0 = 0.2 + fill_dur * k / n
        if lt < t0:
            continue
        p = back((lt - t0) / 0.25)
        cx, cy = x0 + i * cw + cw / 2, y0 + j * rh + rh / 2
        w2, h2 = (cw - 8) / 2 * p, (rh - 8) / 2 * p
        shade = 0.75 + 0.25 * ((i + j) % 3) / 2
        col = tuple(int(c * shade + 255 * (1 - shade)) for c in acc)
        d.rounded_rectangle((cx - w2, cy - h2, cx + w2, cy + h2), 10, fill=col)
    full = min(1.0, max(0.0, (lt - 0.2) / fill_dur))
    d.rounded_rectangle((28, SH - 96, SW - 28, SH - 34), 18, fill=(255, 255, 255))
    d.text((SW / 2, SH - 65), sp.get("full_text", "Kalendar pun") if full >= 1 else
           f"Popunjeno {int(full * 100)}%", font=font("bold", 22),
           fill=GREEN if full >= 1 else INK, anchor="mm")
    return img


def scr_search(lt, sp, assets):
    img = Image.new("RGBA", (SW, SH), (255, 255, 255, 255))
    d = ImageDraw.Draw(img, "RGBA")
    status_bar(d)
    d.rounded_rectangle((22, 70, SW - 22, 126), 28, fill=BG)
    q = sp["query"][:max(0, int((lt - 0.1) * 16))]
    d.ellipse((44, 86, 62, 104), outline=SUB, width=3)
    d.line((60, 102, 68, 110), fill=SUB, width=3)
    d.text((82, 98), q + ("|" if int(lt * 3) % 2 == 0 else ""), font=font("med", 20), fill=INK,
           anchor="lm")
    t_res = 0.1 + len(sp["query"]) / 16 + 0.25
    for i, (title, line, stars, hl) in enumerate(sp["results"]):
        t0 = t_res + i * 0.18
        if lt < t0:
            continue
        a = int(255 * ease((lt - t0) / 0.2))
        y = 160 + i * 150
        if hl:
            hc = hexrgb(hl)
            tint = tuple(int(255 + (c - 255) * 0.10 * a / 255) for c in hc)
            d.rounded_rectangle((14, y - 10, SW - 14, y + 130), 18, fill=tint,
                                outline=hc, width=3)
        d.text((30, y + 14), title, font=font("bold", 22), fill=(26, 66, 170, a), anchor="lm")
        d.text((30, y + 48), "★" * stars + "☆" * (5 - stars), font=font("sym", 18),
               fill=(240, 168, 30, a), anchor="lm")
        d.text((30, y + 82), line, font=font("reg", 17), fill=(*SUB, a), anchor="lm")
    return img


def scr_oldsite(lt, sp, assets):
    img = Image.new("RGBA", (SW, SH), (232, 232, 226, 255))
    d = ImageDraw.Draw(img, "RGBA")
    status_bar(d)
    d.rectangle((0, 50, SW, 110), fill=(180, 180, 172))
    d.text((12, 80), sp.get("brand", "Ordinacija"), font=font("serif", 15), fill=(60, 60, 60),
           anchor="lm")
    for i in range(18):
        w = 140 + (i * 53) % 260
        d.rectangle((12, 130 + i * 22, 12 + w, 138 + i * 22), fill=(170, 170, 164))
    # loading spinner + counter
    secs = min(5.0, lt * 1.6)
    cx, cy = SW / 2, 640
    for k in range(12):
        ang = k / 12 * 2 * math.pi + lt * 6
        a = int(60 + 190 * ((k / 12 + lt) % 1))
        d.ellipse((cx + 46 * math.cos(ang) - 6, cy + 46 * math.sin(ang) - 6,
                   cx + 46 * math.cos(ang) + 6, cy + 46 * math.sin(ang) + 6), fill=(90, 90, 90, a))
    d.text((cx, cy + 100), f"Učitavanje... {secs:0.1f}s", font=font("med", 22), fill=(90, 90, 90),
           anchor="mm")
    if lt > 2.2:
        a = int(255 * ease((lt - 2.2) / 0.3))
        d.rounded_rectangle((40, 800, SW - 40, 880), 18, fill=(*RED, a))
        d.text((SW / 2, 840), "Posjetilac je otišao", font=font("bold", 22),
               fill=(255, 255, 255, a), anchor="mm")
    return img


def scr_website(lt, sp, assets):
    """Modern site: hero image, headline, CTA, sections, auto-scroll."""
    acc = hexrgb(sp["accent"])
    page_h = 2200
    page = Image.new("RGBA", (SW, page_h), (255, 255, 255, 255))
    d = ImageDraw.Draw(page, "RGBA")
    hero = assets.get("hero")
    if hero is not None:
        page.paste(hero.resize((SW, 560)), (0, 0))
    grad = Image.new("RGBA", (SW, 560), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(560):
        gd.line((0, y, SW, y), fill=(0, 0, 0, int(200 * (y / 560) ** 1.6)))
    page.alpha_composite(grad, (0, 0))
    d.text((28, 380), sp["headline"][0], font=font("black", 44), fill=(255, 255, 255), anchor="lm")
    d.text((28, 430), sp["headline"][1], font=font("black", 44), fill=(*acc, 255), anchor="lm")
    d.rounded_rectangle((28, 476, 268, 536), 18, fill=acc)
    d.text((148, 506), sp.get("cta", "Zakaži termin"), font=font("bold", 20), fill=(255, 255, 255),
           anchor="mm")
    y = 600
    d.text((28, y), "Usluge", font=font("bold", 30), fill=INK, anchor="lm")
    for i, s in enumerate(sp.get("services", ["Pregled", "Čišćenje", "Izbjeljivanje",
                                              "Implantati"])):
        yy = y + 50 + i * 96
        d.rounded_rectangle((28, yy, SW - 28, yy + 80), 18, fill=BG)
        d.ellipse((46, yy + 20, 86, yy + 60), fill=(*acc, 255))
        d.text((104, yy + 40), s, font=font("semi", 21), fill=INK, anchor="lm")
        d.text((SW - 48, yy + 40), "›", font=font("bold", 28), fill=SUB, anchor="mm")
    y2 = y + 50 + 4 * 96 + 40
    d.text((28, y2), "Recenzije", font=font("bold", 30), fill=INK, anchor="lm")
    for i, (who, txt) in enumerate(sp.get("reviews", [("Amra", "Brzo i lako, zakazala za minut."),
                                                      ("Haris", "Konačno online termin!")])):
        yy = y2 + 50 + i * 130
        d.rounded_rectangle((28, yy, SW - 28, yy + 112), 18, fill=BG)
        d.text((48, yy + 28), "★★★★★", font=font("sym", 18), fill=(240, 168, 30), anchor="lm")
        d.text((48, yy + 60), txt, font=font("med", 18), fill=INK, anchor="lm")
        d.text((48, yy + 88), "— primjer recenzije", font=font("reg", 14), fill=SUB, anchor="lm")
    scroll = (page_h - SH) * ease((lt - sp.get("t_scroll", 0.8)) / sp.get("scroll_dur", 2.8)) \
        * sp.get("scroll_frac", 0.55)
    img = page.crop((0, int(scroll), SW, int(scroll) + SH))
    dd = ImageDraw.Draw(img, "RGBA")
    # sticky nav: transparent over the hero, solid white once the page scrolls
    solid = scroll > 40
    if solid:
        dd.rectangle((0, 0, SW, 124), fill=(255, 255, 255))
        dd.line((0, 124, SW, 124), fill=LINE, width=1)
    nc = INK if solid else (255, 255, 255)
    dd.text((28, 98), sp["brand"], font=font("bold", 22), fill=nc, anchor="lm")
    for k in range(3):
        dd.rounded_rectangle((SW - 58, 88 + k * 9, SW - 30, 91 + k * 9), 2, fill=nc)
    status_bar(dd, dark=not solid)
    # floating sticky CTA once scrolled
    if scroll > 300:
        dd.rounded_rectangle((28, SH - 100, SW - 28, SH - 34), 20, fill=acc)
        dd.text((SW / 2, SH - 67), sp.get("cta", "Zakaži termin"), font=font("bold", 22),
                fill=(255, 255, 255), anchor="mm")
    return img


def scr_feed(lt, sp, assets):
    img = Image.new("RGBA", (SW, SH), (255, 255, 255, 255))
    d = ImageDraw.Draw(img, "RGBA")
    status_bar(d)
    d.text((28, 96), sp.get("handle", "@vas.biznis"), font=font("bold", 24), fill=INK, anchor="lm")
    d.ellipse((28, 130, 128, 230), fill=hexrgb(sp["accent"]))
    d.text((78, 180), sp.get("initial", "K"), font=font("black", 44), fill=(255, 255, 255),
           anchor="mm")
    for i, (n, lab) in enumerate((("128", "objava"), ("4,1k", "pratilaca"), ("312", "prati"))):
        x = 190 + i * 92
        d.text((x, 168), n, font=font("bold", 22), fill=INK, anchor="mm")
        d.text((x, 196), lab, font=font("reg", 15), fill=SUB, anchor="mm")
    tiles = assets.get("tiles", [])
    tw = (SW - 4) / 3
    for k in range(12):
        r, c = divmod(k, 3)
        t0 = 0.15 + k * 0.08
        if lt < t0 or not tiles:
            continue
        p = ease((lt - t0) / 0.25)
        tile = tiles[k % len(tiles)].resize((int(tw), int(tw * 1.25)))
        x, y = int(c * (tw + 2)), int(270 + r * (tw * 1.25 + 2))
        if y > SH:
            continue
        tile = tile.convert("RGBA")
        tile.putalpha(int(255 * p))
        img.alpha_composite(tile, (x, y))
    return img


def scr_chat(lt, sp, assets):
    img = Image.new("RGBA", (SW, SH), (*BG, 255))
    d = ImageDraw.Draw(img, "RGBA")
    status_bar(d)
    d.text((28, 96), "Poruke", font=font("bold", 32), fill=INK, anchor="lm")
    for i, (who, msg) in enumerate(sp["rows"]):
        t0 = 0.1 + i * sp.get("gap", 0.35)
        if lt < t0:
            continue
        a = int(255 * ease((lt - t0) / 0.2))
        y = 150 + i * 104
        d.rounded_rectangle((20, y, SW - 20, y + 90), 18, fill=(255, 255, 255, a))
        d.ellipse((34, y + 20, 84, y + 70), fill=(*hexrgb(sp["colors"][i % len(sp["colors"])]), a))
        d.text((59, y + 45), who[0], font=font("bold", 22), fill=(255, 255, 255, a), anchor="mm")
        d.text((98, y + 30), who, font=font("semi", 19), fill=(*INK, a), anchor="lm")
        d.text((98, y + 60), msg, font=font("reg", 16), fill=(*SUB, a), anchor="lm")
        d.ellipse((SW - 54, y + 34, SW - 32, y + 56), fill=(*RED, a))
    return img


def scr_brand(lt, sp, assets):
    img = Image.new("RGBA", (SW, SH), (6, 6, 8, 255))
    d = ImageDraw.Draw(img, "RGBA")
    k = ease(lt / 0.5)
    d.text((SW / 2, 380), "Æ", font=font("black", int(150 * (0.8 + 0.2 * k))),
           fill=(126, 231, 255, int(255 * k)), anchor="mm")
    d.text((SW / 2, 500), "AETHERA", font=font("black", 46), fill=(255, 255, 255, int(255 * k)),
           anchor="mm")
    for i, s in enumerate(sp.get("lines", ["Web stranice", "Rezervacije", "Aplikacije",
                                           "Video · Društvene mreže"])):
        a = int(255 * ease((lt - 0.4 - i * 0.18) / 0.25))
        d.text((SW / 2, 590 + i * 44), s, font=font("med", 22), fill=(200, 206, 220, a),
               anchor="mm")
    return img


SCREENS = {"lock": scr_lock, "calls": scr_calls, "incoming": scr_incoming,
           "booking": scr_booking, "calendar": scr_calendar, "search": scr_search,
           "oldsite": scr_oldsite, "website": scr_website, "feed": scr_feed,
           "chat": scr_chat, "brand": scr_brand}


# ---------------------------------------------------------------------------
# phone body + compositing
# ---------------------------------------------------------------------------

BZ = 16


def phone_rgba(screen):
    W2, H2 = SW + 2 * BZ, SH + 2 * BZ
    ph = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    d = ImageDraw.Draw(ph)
    d.rounded_rectangle((0, 0, W2 - 1, H2 - 1), 70, fill=(22, 23, 27, 255))
    d.rounded_rectangle((3, 3, W2 - 4, H2 - 4), 67, outline=(80, 84, 92, 255), width=2)
    mask = Image.new("L", (SW, SH), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, SW - 1, SH - 1), 56, fill=255)
    scr = screen.convert("RGBA")
    scr.putalpha(mask)
    ph.alpha_composite(scr, (BZ, BZ))
    d.rounded_rectangle((W2 / 2 - 62, BZ + 12, W2 / 2 + 62, BZ + 46), 17, fill=(0, 0, 0, 255))
    # glass reflection
    gl = Image.new("RGBA", (W2, H2), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    gd.polygon([(W2 * 0.55, 0), (W2, 0), (W2, H2 * 0.35), (W2 * 0.2, H2)], fill=(255, 255, 255, 14))
    ph.alpha_composite(gl)
    return ph


def composite(frame, ph, cx, cy, scale, yaw_deg, roll_deg, alpha=1.0):
    """Perspective-place the phone RGBA onto float RGB frame (H, W, 3) 0..1."""
    H, W = frame.shape[:2]
    pw, phh = ph.size
    w, h = pw * scale, phh * scale
    yaw = math.radians(yaw_deg)
    # simple yaw: one side shorter
    k = 0.10 * math.sin(yaw) * 2
    hl, hr = h * (1 + k), h * (1 - k)
    wx = w * math.cos(yaw)
    pts = np.float32([[-wx / 2, -hl / 2], [wx / 2, -hr / 2], [wx / 2, hr / 2], [-wx / 2, hl / 2]])
    rr = math.radians(roll_deg)
    rot = np.float32([[math.cos(rr), -math.sin(rr)], [math.sin(rr), math.cos(rr)]])
    pts = pts @ rot.T + np.float32([cx, cy])
    src = np.float32([[0, 0], [pw, 0], [pw, phh], [0, phh]])
    M = cv2.getPerspectiveTransform(src, pts)
    arr = np.asarray(ph).astype(np.float32) / 255.0
    warped = cv2.warpPerspective(arr, M, (W, H), flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = warped[..., 3:4] * alpha
    # soft shadow
    sh = cv2.GaussianBlur(warped[..., 3], (0, 0), 28)
    sh = np.roll(np.roll(sh, 30, axis=0), 14, axis=1) * 0.55 * alpha
    frame = frame * (1 - sh[..., None])
    return frame * (1 - a) + warped[..., :3] * a
