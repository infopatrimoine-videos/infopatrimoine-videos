"""Info Patrimoine — « L'actu éco du matin » en motion design (1080x1920, voix off).
Même direction artistique que news_post.py (bleu nuit, or, photo assombrie, logo), mais tout est animé :
chiffres qui comptent, barres qui poussent, mots qui arrivent un par un, cartes qui glissent au rythme de la voix,
volets dorés entre les scènes, particules, égaliseur calé sur la voix.
usage: python3 motion_actu.py spec.json out.mp4
spec = {"date_txt", "intro_audio" (optionnel : sans lui, pas de couverture, on démarre sur la 1re actu), "outro_audio",
        "scenes": [{"audio", "say" (texte lu, sert à caler les puces), "kicker", "photo", "dark", "credit",
                    "visual_spec": {...}, "title", "facts": [3], "cues": [3 débuts de phrase de "say"], "source"}]}
"""
import sys, json, subprocess, math, re, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, "/home/claude/news")
import news_post as NP
from news_post import F, GOLD, WHITE, MUTED, NAVY0, NAVY1

W, H, FPS = 1080, 1920, 30
GAP, LEAD, T_VIS = 0.6, 0.35, 0.85
INK = (14, 20, 44)

# ---------- outils ----------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def seg(t, t0, d): return clamp((t - t0) / d)
def out3(x): x = clamp(x); return 1 - (1 - x) ** 3
def io(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def col(c, a=1.0): return tuple(c) + (int(255 * clamp(a)),)
def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout)
def D_(fr): return ImageDraw.Draw(fr, "RGBA")
def txt(d, xy, s, font, c, a=1.0, anchor="la"):
    if a > 0.01: d.text(xy, s, font=font, fill=col(c, a), anchor=anchor)

def paste_a(fr, sp, pos, a=1.0):
    if a <= 0.01: return
    if a < 0.995:
        sp = sp.copy(); sp.putalpha(sp.getchannel("A").point(lambda v: int(v * a)))
    fr.paste(sp, (int(pos[0]), int(pos[1])), sp)

def aa(w, h, fn):
    """dessine en 2x puis réduit : formes lissées."""
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0)); fn(ImageDraw.Draw(im), 2); return im.reduce(2)

def glow_sprite(text, font, color=GOLD, blur=36, pad=110):
    d = ImageDraw.Draw(Image.new("L", (4, 4))); l, t, r, b = d.textbbox((0, 0), text, font=font, anchor="mm")
    w, h = int(r - l) + 2 * pad, int(b - t) + 2 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((w / 2, h / 2), text, font=font, fill=col(color, 0.85), anchor="mm")
    return im.filter(ImageFilter.GaussianBlur(blur))

NUM = re.compile(r"\d[\d   ]*(?:,\d+)?")
def countup(s, p, v0=0.0):
    """« 37,6 » → 0,0 … 37,6 ; garde signe, unité, décimales et espaces de milliers."""
    m = NUM.search(s)
    if not m: return s
    raw = m.group(0).rstrip("   "); dec = len(raw.split(",")[1]) if "," in raw else 0
    v = float(re.sub(r"[   ]", "", raw).replace(",", "."))
    cur = v0 + (v - v0) * clamp(p)
    o = f"{cur:,.{dec}f}".replace(",", " ").replace(".", ",")
    return s[:m.start()] + o + s[m.start() + len(raw):]
def numval(s):
    m = NUM.search(s)
    return float(re.sub(r"[   ]", "", m.group(0)).replace(",", ".")) if m else 0.0

# ---------- fond ----------
def load_photo(path):
    ph = Image.open(path).convert("RGB"); BW, BH = int(W * 1.25), int(H * 1.25)
    r = max(BW / ph.width, BH / ph.height); ph = ph.resize((int(ph.width * r) + 1, int(ph.height * r) + 1), Image.LANCZOS)
    x = (ph.width - BW) // 2; y = (ph.height - BH) // 2; ph = ph.crop((x, y, x + BW, y + BH))
    a = np.asarray(ph).astype(np.float32); g = a.mean(2, keepdims=True); a = a * 0.75 + g * 0.25
    return Image.fromarray(a.astype(np.uint8))

def grad_mask(dark):
    yy = np.linspace(0, 1, H)[:, None]
    k = dark + (1 - dark) * np.clip((yy - 0.45) / 0.4, 0, 1) ** 1.3
    k = np.maximum(k, 0.75 * np.clip((0.16 - yy) / 0.16, 0, 1))
    return Image.fromarray((np.repeat(k, W, 1) * 255).astype(np.uint8), "L")

NAVY_IMG = Image.new("RGB", (W, H), NAVY0)
PLAIN = None
def plain_bg():
    global PLAIN
    if PLAIN is None: PLAIN = NP.bg(W, H, glow=(0.5, 0.4)).convert("RGB")
    return PLAIN.copy()

def bg_frame(ph, mask, u, k, punch=0.0):
    if ph is None: return plain_bg()
    BW, BH = ph.size; z = 1.0 + 0.17 * u + punch; cw, ch = BW / z, BH / z
    dx = (BW - cw) / 2 * (0.9 if k % 2 else -0.9) * u; dy = (BH - ch) / 2 * (-0.5 if k % 3 else 0.5) * u
    x = (BW - cw) / 2 + dx; y = (BH - ch) / 2 + dy
    fr = ph.resize((W, H), Image.BILINEAR, box=(x, y, x + cw, y + ch))
    fr.paste(NAVY_IMG, (0, 0), mask); return fr

RNG = np.random.default_rng(7)
PART = [(RNG.uniform(0, W), RNG.uniform(0, H + 200), RNG.uniform(18, 60), int(RNG.choice([10, 16, 26])), RNG.uniform(0, 6.28)) for _ in range(38)]
PSPR = {}
for _s in (10, 16, 26):
    _im = Image.new("RGBA", (_s * 4, _s * 4), (0, 0, 0, 0))
    ImageDraw.Draw(_im).ellipse([_s * 1.5, _s * 1.5, _s * 2.5, _s * 2.5], fill=col(NP.GOLD_HI, 0.9))
    PSPR[_s] = _im.filter(ImageFilter.GaussianBlur(_s / 4))
def particles(fr, T, a=1.0):
    for x, y0, sp, s, ph in PART:
        y = (y0 - sp * T) % (H + 200) - 100; xx = x + 26 * math.sin(T * 0.5 + ph)
        paste_a(fr, PSPR[s], (xx, y), a * (0.25 + 0.3 * (0.5 + 0.5 * math.sin(T * 1.7 + ph))))

# ---------- habillage ----------
def make_logo():
    im = Image.new("RGBA", (W * NP.S, 400 * NP.S), (0, 0, 0, 0)); NP.logo(im, 64, 150, 130)
    im = im.resize((W, 400), Image.LANCZOS); bb = im.getbbox(); return im.crop(bb), (bb[0], bb[1])

def equalizer(d, env, T):
    x0, base = 884, 246
    for i in range(8):
        h = 8 + 64 * clamp(env * (0.55 + 0.45 * math.sin(T * 9 + i * 1.3) ** 2) * (1.15 - abs(i - 3.5) * 0.12))
        d.rounded_rectangle([x0 + i * 17, base - h, x0 + i * 17 + 9, base], 4, fill=col(GOLD, 0.95))

def progress(d, idx, frac, n):
    x0, x1, y = 64, 1016, 62; gap = 10; w = (x1 - x0 - gap * (n - 1)) / n
    for i in range(n):
        a = x0 + i * (w + gap)
        d.rounded_rectangle([a, y, a + w, y + 7], 3, fill=(255, 255, 255, 56))
        f = 1 if i < idx else (frac if i == idx else 0)
        if f > 0: d.rounded_rectangle([a, y, a + max(7, w * f), y + 7], 3, fill=col(GOLD))

def wipe(d, t, D, first, last):
    if not first:
        p = io(seg(t, 0, 0.5))
        if p < 1:
            x = -420 + (W + 840) * p
            d.polygon([(x, 0), (W + 10, 0), (W + 10, H), (x - 300, H)], fill=col(NAVY1))
            d.polygon([(x - 26, 0), (x, 0), (x - 300, H), (x - 326, H)], fill=col(GOLD))
            d.polygon([(x - 70, 0), (x - 54, 0), (x - 354, H), (x - 370, H)], fill=col(NP.GOLD_HI, 0.5))
    if not last:
        p = seg(t, D - 0.36, 0.36) ** 2
        if p > 0:
            x = -120 + (W + 540) * p
            d.polygon([(-10, 0), (x, 0), (x - 300, H), (-10, H)], fill=col(NAVY1))
            d.polygon([(x, 0), (x + 26, 0), (x - 274, H), (x - 300, H)], fill=col(GOLD))
            d.polygon([(x + 54, 0), (x + 70, 0), (x - 230, H), (x - 246, H)], fill=col(NP.GOLD_HI, 0.5))

# ---------- visuels animés ----------
def vis_figure(fr, d, vs, tv, T, pre):
    cx, cy = 540, 610 + 6 * math.sin(T * 1.5); f = F("XB", 230)
    if "glow" not in pre: pre["glow"] = glow_sprite(vs["value"], f)
    q = seg(tv, 0.95, 0.8)
    if 0 < q < 1:
        for k in (0, 1):
            r = 130 + (430 + 120 * k) * out3(q); d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col(GOLD, 0.55 * (1 - q)), width=7 - 3 * k)
    g = pre["glow"]; paste_a(fr, g, (cx - g.width / 2, cy - g.height / 2), seg(tv, 0.7, 0.5) * (0.75 + 0.25 * math.sin(T * 3)))
    e = out3(seg(tv, 0, 0.5))
    txt(d, (cx, cy + (1 - e) * 80), countup(vs["value"], out3(seg(tv, 0, 1.15))), f, GOLD, seg(tv, 0, 0.25), "mm")
    e = back(seg(tv, 0.55, 0.45)); txt(d, (cx, cy + 158 + (1 - e) * 50), vs.get("unit", ""), F("B", 60), WHITE, seg(tv, 0.55, 0.3), "mm")
    txt(d, (cx, cy + 228), vs.get("label", ""), F("M", 34), MUTED, seg(tv, 0.9, 0.4), "mm")

def vis_ranking(fr, d, vs, tv, T, pre):
    items = vs["items"]; hi = vs.get("hi", 0); vmax = max(i[1] for i in items); n = len(items)
    step = min(132, 640 / n); y0 = 640 - step * (n - 1) / 2
    for i, (lab, val, shown) in enumerate(items):
        t0 = 0.14 * i; a = seg(tv, t0, 0.3); g = out3(seg(tv, t0 + 0.1, 0.8)); y = y0 + i * step; sx = (1 - out3(seg(tv, t0, 0.4))) * -60
        is_hi = i == hi
        txt(d, (100 + sx, y), lab, F("B" if is_hi else "M", 38), WHITE if is_hi else MUTED, a, "lm")
        bw = 440 * val / vmax * g; x = 330
        if is_hi:
            pul = 0.5 + 0.5 * math.sin(T * 4)
            d.rounded_rectangle([x - 6, y - 30, x + bw + 6, y + 30], 16, fill=col(GOLD, 0.18 + 0.14 * pul))
        d.rounded_rectangle([x, y - 24, x + max(bw, 12), y + 24], 12, fill=col(GOLD) if is_hi else (255, 255, 255, int(78 * a)))
        txt(d, (x + bw + 22, y), countup(shown, g), F("B", 40), GOLD if is_hi else WHITE, a, "lm")

def vis_donut(fr, d, vs, tv, T, pre):
    cx, cy = 540, 610 + 6 * math.sin(T * 1.5); r, th = 250, 58; g = out3(seg(tv, 0.1, 1.3)); a = seg(tv, 0, 0.35)
    def f(dd, s):
        c = (r + 40) * s; R = r * s
        dd.ellipse([c - R, c - R, c + R, c + R], outline=(255, 255, 255, int(46 * a)), width=th * s)
        ang = 360 * vs["frac"] * g
        if ang > 0.5:
            dd.arc([c - R, c - R, c + R, c + R], -90, -90 + ang, fill=col(GOLD), width=th * s)
            for an in (-90, -90 + ang):
                rr = (r - th / 2) * s; px = c + rr * math.cos(math.radians(an)); py = c + rr * math.sin(math.radians(an)); k = th * s / 2
                dd.ellipse([px - k, py - k, px + k, py + k], fill=col(GOLD))
    sp = aa(2 * (r + 40), 2 * (r + 40), f); fr.paste(sp, (int(cx - r - 40), int(cy - r - 40)), sp)
    txt(d, (cx, cy), countup(vs["value"], g), F("XB", 112), GOLD, a, "mm")
    for k, ln in enumerate(vs.get("label", "").split("\n")):
        txt(d, (cx, cy + r + 78 + k * 46), ln, F("M", 36), MUTED, seg(tv, 0.8 + 0.1 * k, 0.4), "mm")

def vis_quote(fr, d, vs, tv, T, pre):
    f = F("S", 62); y = 420
    if "lines" not in pre: pre["lines"] = NP.wrap(d, vs["text"], f, 860)
    e = back(seg(tv, 0, 0.5)); txt(d, (100, y + (1 - e) * 60), "«", F("XB", 240), GOLD, seg(tv, 0, 0.25), "lm")
    k = 0; yy = y + 150
    for ln in pre["lines"]:
        x = 110
        for w in ln.split(" "):
            p = seg(tv, 0.4 + 0.085 * k, 0.3); e = out3(p)
            txt(d, (x, yy + (1 - e) * 26), w, f, WHITE, p, "lm"); x += d.textlength(w + " ", font=f); k += 1
        yy += 80
    tw = 0.4 + 0.085 * k + 0.2; g = out3(seg(tv, tw, 0.5))
    if g > 0: d.rectangle([110, yy + 34, 110 + 90 * g, yy + 40], fill=col(GOLD))
    txt(d, (224, yy + 37), vs.get("who", ""), F("M", 34), MUTED, seg(tv, tw + 0.2, 0.4), "lm")

def vis_receipt(fr, d, vs, tv, T, pre):
    rows = vs["rows"]; tot = vs["total"]; hh = 150 + len(rows) * 78 + 140; x0, x1 = 220, 860
    e = back(seg(tv, 0, 0.6)); y0 = 340 - (1 - e) * 900 + 5 * math.sin(T * 1.5); a = seg(tv, 0, 0.2)
    if a <= 0: return
    pts = [(x0, y0 + 18), (x0 + 18, y0), (x1 - 18, y0), (x1, y0 + 18), (x1, y0 + hh)]
    nz = 16; zw = (x1 - x0) / nz
    for i in range(nz): pts += [(x1 - zw * (i + 0.5), y0 + hh + 22), (x1 - zw * (i + 1), y0 + hh)]
    d.polygon([(px + 10, py + 14) for px, py in pts], fill=(0, 0, 0, 90)); d.polygon(pts, fill=col(WHITE))
    txt(d, (540, y0 + 64), "TICKET", F("XB", 36), INK, 1, "mm")
    for i, (lab, val) in enumerate(rows):
        p = seg(tv, 0.6 + 0.3 * i, 0.3); y = y0 + 150 + i * 78; sx = (1 - out3(p)) * 30
        txt(d, (x0 + 44 - sx, y), lab, F("M", 36), INK, p, "lm"); txt(d, (x1 - 44 + sx, y), countup(val, out3(seg(tv, 0.6 + 0.3 * i, 0.6))), F("B", 36), INK, p, "rm")
    tt = 0.6 + 0.3 * len(rows); g = seg(tv, tt, 0.4); y = y0 + 150 + len(rows) * 78 - 14
    for k in range(int(24 * g)): d.rectangle([x0 + 44 + k * 23, y, x0 + 44 + k * 23 + 12, y + 3], fill=col(INK))
    p = seg(tv, tt + 0.25, 0.35); e = back(p)
    txt(d, (x0 + 44, y + 66), tot[0], F("XB", 44), INK, p, "lm"); txt(d, (x1 - 44, y + 66 + (1 - e) * 20), tot[1], F("XB", 54), (176, 128, 40), p, "rm")

def vis_versus(fr, d, vs, tv, T, pre):
    y = 600 + 6 * math.sin(T * 1.5); L, R = vs["left"], vs["right"]; f = F("XB", 116)
    if "glow" not in pre: pre["glow"] = glow_sprite(R[0], f, blur=30, pad=90)
    e = out3(seg(tv, 0, 0.5)); a = seg(tv, 0, 0.3)
    txt(d, (275 - (1 - e) * 120, y), L[0], f, WHITE, a, "mm")
    for k, ln in enumerate(L[1].split("\n")): txt(d, (275, y + 104 + k * 46), ln, F("M", 36), MUTED, seg(tv, 0.3, 0.4), "mm")
    g = out3(seg(tv, 0.6, 0.5))
    if g > 0:
        xa = 500 + 80 * g; d.line([(500, y), (xa, y)], fill=col(GOLD), width=10)
        d.polygon([(xa + 24, y), (xa - 6, y - 22), (xa - 6, y + 22)], fill=col(GOLD))
    p = seg(tv, 1.0, 0.3); e = back(seg(tv, 1.0, 0.5))
    gl = pre["glow"]; paste_a(fr, gl, (805 - gl.width / 2, y - gl.height / 2), seg(tv, 1.5, 0.5) * (0.7 + 0.3 * math.sin(T * 3)))
    txt(d, (805 + (1 - e) * 90, y), countup(R[0], out3(seg(tv, 1.0, 0.9)), numval(L[0])), f, GOLD, p, "mm")
    for k, ln in enumerate(R[1].split("\n")): txt(d, (805, y + 104 + k * 46), ln, F("M", 36), MUTED, seg(tv, 1.3, 0.4), "mm")

def vis_stat3(fr, d, vs, tv, T, pre):
    items = vs["items"]; n = len(items); step = 230; y0 = 620 - step * (n - 1) / 2
    for i, (val, lab) in enumerate(items):
        t0 = 0.3 * i; p = seg(tv, t0, 0.3); e = back(seg(tv, t0, 0.5)); y = y0 + i * step
        d.rounded_rectangle([80, y - 92, 80 + 920 * out3(seg(tv, t0, 0.5)), y + 92], 28, fill=(255, 255, 255, int(20 * p)))
        txt(d, (120 - (1 - e) * 80, y), countup(val, out3(seg(tv, t0, 0.9))), F("XB", 92), GOLD, p, "lm")
        for k, ln in enumerate(lab.split("\n")):
            txt(d, (960, y - 22 + k * 46), ln, F("B" if k == 0 else "M", 34), WHITE if k == 0 else MUTED, seg(tv, t0 + 0.25, 0.4), "rm")

def vis_bars(fr, d, vs, tv, T, pre):
    vals = vs["values"]; labs = vs["labels"]; n = len(vals); hi = vs.get("hi", -1) % n; vmax = max(abs(v) for v in vals) or 1
    pos = any(v > 0 for v in vals); neg = any(v < 0 for v in vals); x0, w, y0, h = 120, 840, 380, 520
    zero = y0 + h * (0.5 if pos and neg else (1.0 if pos else 0.0)); sc = h * (0.45 if pos and neg else 0.9) / vmax; bw = w / n * 0.56
    d.line([(x0, zero), (x0 + w * out3(seg(tv, 0, 0.5)), zero)], fill=(255, 255, 255, 110), width=3)
    for i, v in enumerate(vals):
        t0 = 0.15 + 0.16 * i; g = back(seg(tv, t0, 0.7)); a = seg(tv, t0, 0.25); cx = x0 + w / n * (i + 0.5); top = zero - v * sc * g
        box = [cx - bw / 2, min(zero, top), cx + bw / 2, max(zero, top) + (3 if v == 0 else 0)]
        if a > 0: d.rounded_rectangle(box, 12, fill=col(GOLD, a) if i == hi else (255, 255, 255, int(80 * a)))
        s = countup(("+" if v > 0 else ("−" if v < 0 else "")) + f"{abs(v):.1f}".replace(".", ",") + " %", out3(seg(tv, t0, 0.7)))
        txt(d, (cx, top - 40 if v >= 0 else top + 40), s, F("B", 38), GOLD if i == hi else WHITE, a, "mm")
        txt(d, (cx, y0 + h + 60), labs[i], F("M", 32), MUTED, a, "mm")

def vis_static(fr, d, vs, tv, T, pre):
    if "layer" not in pre:
        im = Image.new("RGBA", (W * NP.S, H * NP.S), (0, 0, 0, 0)); NP.draw_visual(im, vs, dy=190)
        im = im.resize((W, H), Image.LANCZOS); bb = im.getbbox() or (0, 0, 4, 4); pre["layer"] = im.crop(bb); pre["bb"] = bb
    sp = pre["layer"]; bb = pre["bb"]; g = out3(seg(tv, 0, 0.9))
    if g <= 0: return
    cw = max(2, int(sp.width * g)); part = sp.crop((0, 0, cw, sp.height))
    paste_a(fr, part, (bb[0], bb[1] + (1 - g) * 40 + 5 * math.sin(T * 1.5)), seg(tv, 0, 0.4))

VIS = {"figure": vis_figure, "ranking": vis_ranking, "donut": vis_donut, "quote": vis_quote, "receipt": vis_receipt,
       "versus": vis_versus, "stat3": vis_stat3, "bars": vis_bars}

# ---------- scène ----------
def fact_card(text, active):
    def f(dd, s):
        dd.rounded_rectangle([0, 0, 920 * s, 64 * s], 18 * s, fill=(255, 255, 255, 46 if active else 22),
                             outline=col(GOLD, 0.9) if active else None, width=2 * s)
        dd.rounded_rectangle([0, 0, 10 * s, 64 * s], 5 * s, fill=col(GOLD, 1 if active else 0.6))
        dd.text((36 * s, 32 * s), text, font=F("M", 34 * s), fill=col(WHITE, 1 if active else 0.62), anchor="lm")
    return aa(920, 64, f)

def pill(text, fill, ink, size=30, padx=26, h=54, outline=None):
    f0 = F("B", size * 2); w = int(ImageDraw.Draw(Image.new("L", (4, 4))).textlength(text, font=f0) / 2) + 2 * padx
    def f(dd, s):
        dd.rounded_rectangle([1, 1, w * s - 2, h * s - 2], h * s / 2, fill=fill, outline=outline, width=2 * s)
        dd.text((w * s / 2, h * s / 2), text, font=f0, fill=ink, anchor="mm")
    return aa(w, h, f)

def build_scene(sc, k, n, adur):
    P = {"k": k, "n": n, "sc": sc, "pre": {}}
    P["ph"] = load_photo(sc["photo"]) if sc.get("photo") else None
    P["mask"] = grad_mask(sc.get("dark", 0.55))
    d = ImageDraw.Draw(Image.new("L", (4, 4))); f = F("S", 70)
    lines = NP.wrap(d, sc["title"], f, 920); lh = 78; y0 = 1432 - len(lines) * lh
    P["words"] = []
    for li, ln in enumerate(lines):
        x = 80
        for w in ln.split(" "): P["words"].append((w, x, y0 + li * lh)); x += d.textlength(w + " ", font=f)
    P["ty"] = y0
    P["kick"] = pill(sc.get("kicker", "L'ACTU ÉCO").upper(), col(GOLD), col(INK))
    P["cards"] = [(fact_card(t, False), fact_card(t, True)) for t in sc.get("facts", [])]
    say = sc.get("say", ""); cues = []
    for i, _ in enumerate(P["cards"]):
        c = (sc.get("cues") or [None] * 9)[i] if i < len(sc.get("cues") or []) else None
        j = say.find(c) if (c and say) else -1
        t = LEAD + adur * (j / len(say)) * 0.98 if j >= 0 else LEAD + adur * (0.3 + 0.24 * i)
        cues.append(max(t, 1.5 + 0.5 * i, (cues[-1] + 0.9) if cues else 0))
    P["cues"] = cues
    fnum = F("XB", 560); gs = Image.new("RGBA", (700, 700), (0, 0, 0, 0))
    ImageDraw.Draw(gs).text((350, 350), str(k + 1), font=fnum, fill=col(GOLD), anchor="mm"); P["num"] = gs
    return P

def scene_frame(P, t, D, T, env, LOGO):
    sc = P["sc"]; cues = P["cues"]
    punch = sum(0.022 * math.exp(-5 * (t - c)) for c in cues if t >= c)
    fr = bg_frame(P["ph"], P["mask"], t / D, P["k"], punch); particles(fr, T); d = D_(fr)
    # grand numéro qui traverse l'écran
    p = seg(t, 0.12, 0.95)
    if 0 < p < 1:
        s = 0.55 + 0.9 * out3(p); a = min(seg(p, 0, 0.18), 1 - seg(p, 0.55, 0.45)) * 0.95
        sp = P["num"].resize((int(700 * s), int(700 * s)), Image.BILINEAR); paste_a(fr, sp, (540 - sp.width / 2, 640 - sp.height / 2), a)
    # visuel
    tv = t - T_VIS
    if tv > 0: VIS.get(sc["visual_spec"]["visual"], vis_static)(fr, d, sc["visual_spec"], tv, T, P["pre"])
    # étiquette + titre mot à mot + barre or
    g = out3(seg(t, 0.55, 0.45))
    if g > 0:
        kp = P["kick"]; cw = max(2, int(kp.width * g)); paste_a(fr, kp.crop((0, 0, cw, kp.height)), (80, P["ty"] - 78), 1)
    f = F("S", 70)
    for i, (w, x, y) in enumerate(P["words"]):
        p = seg(t, 0.7 + 0.07 * i, 0.35); txt(d, (x, y + (1 - out3(p)) * 40), w, f, WHITE, p)
    g = out3(seg(t, 1.0, 0.5))
    if g > 0: d.rectangle([80, 1458, 80 + 72 * g + 28 * g * (0.5 + 0.5 * math.sin(T * 2.2)), 1474], fill=col(GOLD))
    # puces : glissent au moment où la voix les dit, la puce en cours est surlignée
    for i, (off, on) in enumerate(P["cards"]):
        c = cues[i]; p = seg(t, c, 0.5)
        if p <= 0: continue
        active = t < (cues[i + 1] if i + 1 < len(cues) else 1e9)
        paste_a(fr, on if active else off, (80 - (1 - back(p)) * 700, 1512 + i * 78), seg(t, c, 0.2))
    txt(d, (80, 1790), sc.get("source", ""), F("M", 26), MUTED, seg(t, 1.2, 0.5), "lm")
    txt(d, (W - 40, H - 26), sc.get("credit", ""), F("M", 22), MUTED, 0.86 * seg(t, 1.2, 0.5), "rm")
    fr.paste(LOGO[0], LOGO[1], LOGO[0]); equalizer(d, env, T)
    progress(d, P["k"], t / D, P["n"])
    return fr

# ---------- intro / outro ----------
def rings(fr, cx, cy, T, a):
    def f(dd, s):
        c = 300 * s
        for i, (r, w, sp, ln) in enumerate([(215, 5, 60, 110), (245, 3, -40, 70), (275, 2, 25, 200)]):
            for k in range(3):
                st = T * sp + k * 120 + i * 40
                dd.arc([c - r * s, c - r * s, c + r * s, c + r * s], st, st + ln / (1 + (i == 0)), fill=col(GOLD, a * (0.9 - 0.25 * i)), width=w * s)
    sp = aa(600, 600, f); fr.paste(sp, (int(cx - 300), int(cy - 300)), sp)

def letters(d, text, cx, y, font, t, t0, c=WHITE, step=0.045):
    tw = d.textlength(text, font=font); x = cx - tw / 2
    for i, ch in enumerate(text):
        p = seg(t, t0 + step * i, 0.35); e = back(p)
        txt(d, (x, y - (1 - e) * 70), ch, font, c, p, "ls"); x += d.textlength(text[:i + 1], font=font) - d.textlength(text[:i], font=font)

def build_card(kind, spec, n):
    P = {"kind": kind, "logo": NP.MT.logo(600)}
    if kind == "intro":
        P["date"] = pill(spec["date_txt"], col(GOLD), col(INK), size=38, padx=34, h=72)
        chips = [pill(s.get("kicker", "").upper(), (255, 255, 255, 26), col(WHITE), size=30, padx=26, h=60, outline=col(GOLD, 0.9)) for s in spec["scenes"]]
        rows, cur, cw = [], [], 0
        for c in chips:
            if cur and cw + c.width + 18 > 940: rows.append(cur); cur, cw = [], 0
            cur.append(c); cw += c.width + 18
        if cur: rows.append(cur)
        P["chips"] = []
        for ri, r in enumerate(rows):
            tw = sum(c.width for c in r) + 18 * (len(r) - 1); x = 540 - tw / 2
            for c in r: P["chips"].append((c, x, 1380 + ri * 82)); x += c.width + 18
        P["sub"] = f"{n} infos à retenir"
    else:
        P["btn"] = pill("S'ABONNER", col(GOLD), col(INK), size=40, padx=54, h=92)
    return P

def card_frame(P, t, D, T, env):
    fr = plain_bg(); particles(fr, T, 1.4); d = D_(fr); cx, cy = 540, 640
    rings(fr, cx, cy, T, seg(t, 0.2, 0.6))
    q = seg(t, 0.25, 0.9)
    if 0 < q < 1:
        r = 150 + 520 * out3(q); d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col(GOLD, 0.6 * (1 - q)), width=8)
    lg = P["logo"]
    if lg is not None:
        s = int(320 * (0.2 + 0.8 * back(seg(t, 0, 0.6))) * (1 + 0.02 * math.sin(T * 3) + 0.05 * env)); sp = lg.resize((s, s), Image.LANCZOS)
        paste_a(fr, sp, (cx - s / 2, cy - s / 2), seg(t, 0, 0.2))
    if P["kind"] == "intro":
        letters(d, "L'ACTU ÉCO", 540, 1100, F("XB", 128), t, 0.45)
        g = out3(seg(t, 1.0, 0.5)); dp = P["date"]
        if g > 0:
            cw = max(2, int(dp.width * g)); paste_a(fr, dp.crop(((dp.width - cw) // 2, 0, (dp.width + cw) // 2, dp.height)), (540 - cw / 2, 1150), 1)
        txt(d, (540, 1290), P["sub"], F("M", 42), MUTED, seg(t, 1.5, 0.4), "mm")
        for i, (c, x, y) in enumerate(P["chips"]):
            p = seg(t, 2.1 + 0.28 * i, 0.4); paste_a(fr, c, (x, y + (1 - back(p)) * 60), seg(t, 2.1 + 0.28 * i, 0.2))
    else:
        letters(d, "À demain !", 540, 1100, F("XB", 128), t, 0.45)
        txt(d, (540, 1180), "Info Patrimoine · l'actu éco chaque matin", F("M", 40), MUTED, seg(t, 1.0, 0.4), "mm")
        p = seg(t, 1.5, 0.5); b = P["btn"]; by = 1300
        if p > 0:
            for k in range(2):
                q = ((T * 0.8 + k * 0.5) % 1.0); e = 60 * q
                d.rounded_rectangle([540 - b.width / 2 - e, by - e, 540 + b.width / 2 + e, by + b.height + e], 46 + e, outline=col(GOLD, 0.5 * (1 - q) * p), width=4)
            paste_a(fr, b, (540 - b.width / 2, by + (1 - back(p)) * 80), seg(t, 1.5, 0.2))
    return fr

# ---------- montage ----------
def main(spec_path, out):
    spec = json.load(open(spec_path)); scenes = spec["scenes"]; n = len(scenes)
    has_intro = bool(spec.get("intro_audio"))   # sans intro_audio : pas de couverture, la vidéo démarre sur la 1re actu
    auds = ([spec["intro_audio"]] if has_intro else []) + [s["audio"] for s in scenes] + [spec["outro_audio"]]
    ad = [dur(a) for a in auds]; durs = [LEAD + x + GAP for x in ad]; durs[-1] += 0.8; total = sum(durs)
    starts = np.cumsum([0] + durs[:-1]); inputs, filt = [], []
    for i, (a, st) in enumerate(zip(auds, starts)):
        inputs += ["-i", a]; ms = int((st + LEAD) * 1000); filt.append(f"[{i}:a]aresample=44100,adelay={ms}|{ms}[a{i}]")
    filt.append("".join(f"[a{i}]" for i in range(len(auds))) + f"amix=inputs={len(auds)}:normalize=0,apad,atrim=0:{total:.3f}[aout]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt), "-map", "[aout]",
                    "-ac", "1", "-c:a", "pcm_s16le", "_voice.wav"], check=True)
    wv = wave.open("_voice.wav"); x = np.frombuffer(wv.readframes(wv.getnframes()), np.int16).astype(np.float32) / 32768; sr = wv.getframerate()
    hop = sr // FPS; nfr = int(total * FPS) + 2
    env = np.array([np.sqrt(np.mean(x[i * hop:(i + 2) * hop] ** 2)) if (i + 2) * hop < len(x) else 0 for i in range(nfr)])
    env = np.clip(env / (np.percentile(env, 95) + 1e-6), 0, 1.2); env = np.convolve(env, [0.25, 0.5, 0.25], "same")
    LOGO = make_logo()
    o = 1 if has_intro else 0
    segs = ([("card", build_card("intro", spec, n))] if has_intro else []) + [("scene", build_scene(s, k, n, ad[k + o])) for k, s in enumerate(scenes)] + [("card", build_card("outro", spec, n))]
    if out == "--stills":
        return segs, durs, env, LOGO
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-i", "_voice.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    gi = 0
    for si, ((kind, P), D) in enumerate(zip(segs, durs)):
        for k in range(int(round(D * FPS))):
            t = k / FPS; T = gi / FPS; e = float(env[min(gi, len(env) - 1)])
            fr = card_frame(P, t, D, T, e) if kind == "card" else scene_frame(P, t, D, T, e, LOGO)
            wipe(D_(fr), t, D, si == 0, si == len(segs) - 1)
            p.stdin.write(fr.tobytes()); gi += 1
        print(f"scène {si} : {D:.1f}s", flush=True)
    p.stdin.close(); p.wait(); print("total", round(total, 1), "s")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
