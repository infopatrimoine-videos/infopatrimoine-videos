import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
DUR = 75.0

# ---------------- map data ----------------
LEV = {60: (cv2.imread('base.png'), cv2.imread('flat.png')),
       30: (cv2.imread('base_h.png'), cv2.imread('flat_h.png')),
       15: (cv2.imread('base_q.png'), cv2.imread('flat_q.png'))}
MASK = cv2.imread('mask.png', 0)
def grade(im):
    b, g, r = [c.astype(np.int16) for c in cv2.split(im)]
    water = np.clip((b - r - 15) * 6, 0, 255).astype(np.uint8)
    water = cv2.GaussianBlur(water, (0, 0), 2)[..., None].astype(np.uint16)
    dark = im.astype(np.uint16)
    dark = np.dstack([dark[..., 0] * 62 // 100, dark[..., 1] * 66 // 100, dark[..., 2] * 45 // 100])
    return ((im.astype(np.uint16) * (255 - water) + dark * water) // 255).astype(np.uint8)
LEV = {k: (grade(a), grade(b)) for k, (a, b) in LEV.items()}
GEO = json.load(open('geo.json'))
POLY = json.load(open('himalaya_poly.json'))
NORTH, SOUTH = POLY[:13], POLY[13:][::-1]
CENTER = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(NORTH, SOUTH)]

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG = np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)
VIG3 = (np.dstack([VIG] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)

def ramp(t, t0, d=0.25):
    return ease((t - t0) / d)

def life(t, t0, t1, d=0.25):
    return ramp(t, t0, d) * (1 - ramp(t, t1 - d, d))

# camera keys: (t, lon, lat, zoom px/deg)
CAM = [
    (0.0, 84, 29, 23), (2.2, 84, 31, 34), (5.0, 84.5, 31, 38),
    (6.2, 86.9, 28.6, 80), (9.6, 86.9, 28.6, 86),
    (10.6, 82, 31.5, 40), (13.5, 82, 31.5, 42),
    (14.6, 86, 34, 25), (23.3, 84, 32, 24),
    (24.2, 80, 25, 25), (30.3, 80, 25, 27),
    (31.0, 82, 27, 26), (35.4, 82, 27, 27),
    (36.4, 84, 31, 36), (42.2, 85, 31, 38),
    (43.4, 92, 27, 21), (58.6, 92, 26, 22),
    (59.8, 84.2, 28.3, 72), (63.0, 84.2, 28.3, 76),
    (64.0, 80, 27, 23), (67.6, 80, 27, 24),
    (68.4, 84, 31, 33), (75.0, 84, 31, 35),
]

def camera(t):
    for (t0, *a), (t1, *b) in zip(CAM, CAM[1:]):
        if t0 <= t <= t1:
            u = ease((t - t0) / (t1 - t0))
            # zoom in log space
            lon = a[0] + (b[0] - a[0]) * u
            lat = a[1] + (b[1] - a[1]) * u
            z = math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * u)
            return lon, lat, z
    return CAM[-1][1:]

def geo2s(lon, lat, cam):
    clon, clat, z = cam
    return 540 + (lon - clon) * z, 960 - (lat - clat) * z

def warp(img, p, cam, interp=cv2.INTER_LINEAR):
    clon, clat, z = cam
    s = z / p
    M = np.float32([[s, 0, 540 + (45 - clon) * z], [0, s, 960 - (80 - clat) * z]])
    return cv2.warpAffine(img, M, (W, H), flags=interp, borderMode=cv2.BORDER_REFLECT)

def flat_amount(t):
    """0 = real Himalaya, 1 = deleted. returns (global, sweep or None)"""
    if t < 2.0: return 0.0
    if t < 2.9: return ('sweep', (t - 2.0) / 0.9)
    if t < 68.4: return 1.0
    if t < 71.0: return 1 - 0.55 * ease((t - 68.4) / 2.6)   # partial regrowth
    if t < 71.6: return 0.45 + 0.55 * ease((t - 71.0) / 0.6)   # back to deleted
    if t < 73.3: return 1.0
    if t < 73.7: return 1 - ease((t - 73.3) / 0.4)  # ctrl+z restores
    return 0.0

def map_frame(t, cam):
    z = cam[2]
    p = 60 if z > 40 else (30 if z > 19 else 15)
    base, flat = LEV[p]
    f = flat_amount(t)
    if isinstance(f, tuple):
        u = f[1]
        a = warp(base, p, cam); b = warp(flat, p, cam)
        m = warp(cv2.resize(MASK, (base.shape[1], base.shape[0])) if p != 60 else MASK, p, cam).astype(np.float32) / 255
        # sweep west -> east
        x_lon = 72 + u * 27
        sx, _ = geo2s(x_lon, 0, cam)
        ramp_x = np.clip((sx - np.arange(W, dtype=np.float32)) / 120.0 + 0.5, 0, 1)[None, :]
        al = (m * ramp_x)[..., None]
        img = (a * (1 - al) + b * al).astype(np.uint8)
    elif f <= 0.001:
        img = warp(base, p, cam)
    elif f >= 0.999:
        img = warp(flat, p, cam)
    else:
        img = cv2.addWeighted(warp(base, p, cam), 1 - f, warp(flat, p, cam), f, 0)
    img = cv2.multiply(img, VIG3, scale=1 / 255)
    return img

# ---------------- drawing helpers ----------------
ICON = {}
def icon(name):
    if name not in ICON:
        ICON[name] = cairo.ImageSurface.create_from_png('icons/%s.png' % name)
    return ICON[name]

GREEN = (0.78, 0.98, 0.25)
NAVY = (0.10, 0.13, 0.38)
NAVY_B = (0.30, 0.38, 0.78)
RED = (0.93, 0.22, 0.20)
CYAN = (0.30, 0.82, 1.0)
ICE = (0.70, 0.88, 1.0)
FONT = "Montserrat"

def font(cr, size, weight=cairo.FONT_WEIGHT_BOLD):
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight)
    cr.set_font_size(size)

def rrect(cr, x, y, w, h, r):
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()

def draw_icon(cr, name, x, y, size, alpha=1.0):
    s = icon(name)
    cr.save(); cr.translate(x - size / 2, y - size / 2); cr.scale(size / 128, size / 128)
    cr.set_source_surface(s, 0, 0); cr.paint_with_alpha(alpha); cr.restore()

def tag(cr, x, y, text, a, ic=None, size=34, anchor='c', strike=0.0, color=NAVY, sub=None):
    """glossy pill label. (x,y)=anchor point; anchor c/l/r"""
    if a <= 0: return
    font(cr, size)
    ext = cr.text_extents(text)
    h = size * 1.9
    pad = size * 0.75
    chip = h * 0.78 if ic else 0
    gap = size * 0.4 if ic else 0
    w = ext[4] + pad * 2 + chip + gap - (pad * 0.55 if ic else 0)
    r = h / 2
    sc = 0.75 + 0.25 * ease(a * 1.3)
    cr.save(); cr.translate(x, y); cr.scale(sc, sc)
    ox = {'c': -w / 2, 'l': 0, 'r': -w}[anchor]
    cr.push_group()
    # soft shadow (layered)
    for k in range(6, 0, -1):
        rrect(cr, ox - k * 1.5 + 2, -h / 2 + 7 - k * 1.5 + 4, w + k * 3, h + k * 3, r + k * 1.5)
        cr.set_source_rgba(0, 0, 0.05, 0.07); cr.fill()
    # body gradient
    rrect(cr, ox, -h / 2, w, h, r)
    g = cairo.LinearGradient(0, -h / 2, 0, h / 2)
    g.add_color_stop_rgb(0, 0.20, 0.30, 0.78)
    g.add_color_stop_rgb(0.55, 0.11, 0.16, 0.52)
    g.add_color_stop_rgb(1, 0.07, 0.10, 0.36)
    cr.set_source(g); cr.fill_preserve()
    # border: light top -> faint bottom
    gb = cairo.LinearGradient(0, -h / 2, 0, h / 2)
    gb.add_color_stop_rgba(0, 0.75, 0.85, 1, 0.95); gb.add_color_stop_rgba(1, 0.45, 0.55, 1, 0.35)
    cr.set_source(gb); cr.set_line_width(2.5); cr.stroke()
    # glossy top highlight
    rrect(cr, ox + 6, -h / 2 + 4, w - 12, h * 0.42, r * 0.8)
    gh = cairo.LinearGradient(0, -h / 2, 0, -h / 2 + h * 0.45)
    gh.add_color_stop_rgba(0, 1, 1, 1, 0.22); gh.add_color_stop_rgba(1, 1, 1, 1, 0.0)
    cr.set_source(gh); cr.fill()
    tx = ox + pad
    if ic:
        cxp = ox + h * 0.11 + chip / 2
        cr.arc(cxp, 0, chip / 2, 0, 2 * math.pi)
        gc = cairo.RadialGradient(cxp - chip * 0.15, -chip * 0.2, 2, cxp, 0, chip / 2)
        gc.add_color_stop_rgb(0, 1, 1, 1); gc.add_color_stop_rgb(1, 0.82, 0.88, 1)
        cr.set_source(gc); cr.fill()
        draw_icon(cr, ic, cxp, 0, chip * 0.68)
        tx = ox + h * 0.11 + chip + gap
    # text with subtle shadow
    by = size * 0.36
    cr.move_to(tx + 1.5, by + 2); cr.set_source_rgba(0, 0, 0.1, 0.45); cr.show_text(text)
    cr.move_to(tx, by); cr.set_source_rgb(1, 1, 1); cr.show_text(text)
    if strike > 0:
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        x0s = tx - 6; L = ext[4] + 12
        cr.set_source_rgba(0, 0, 0, 0.5); cr.set_line_width(9)
        cr.move_to(x0s, 2); cr.line_to(x0s + L * ease(strike), 2); cr.stroke()
        cr.set_source_rgb(1.0, 0.30, 0.30); cr.set_line_width(6)
        cr.move_to(x0s, 0); cr.line_to(x0s + L * ease(strike), 0); cr.stroke()
    cr.pop_group_to_source(); cr.paint_with_alpha(min(1, a * 1.5))
    cr.restore()
    return w * sc, h * sc

def pin(cr, x, y, a, col=RED, s=1.0):
    if a <= 0: return
    cr.save(); cr.translate(x, y - (1 - ease(a)) * 30); cr.scale(s, s)
    cr.push_group()
    cr.move_to(0, 0); cr.curve_to(-6, -14, -16, -22, -16, -34)
    cr.arc(0, -34, 16, math.pi, 0); cr.curve_to(16, -22, 6, -14, 0, 0); cr.close_path()
    cr.set_source_rgb(*col); cr.fill_preserve(); cr.set_source_rgb(1, 1, 1); cr.set_line_width(3); cr.stroke()
    cr.arc(0, -34, 6, 0, 2 * math.pi); cr.set_source_rgb(1, 1, 1); cr.fill()
    cr.pop_group_to_source(); cr.paint_with_alpha(min(1, a)); cr.restore()

def cross(cr, x, y, a, s=22):
    if a <= 0: return
    cr.save(); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    k = ease(a)
    for w, c in ((14, (0, 0, 0, 0.6)), (8, RED + (1,))):
        cr.set_source_rgba(*c); cr.set_line_width(w)
        cr.move_to(x - s, y - s); cr.line_to(x - s + 2 * s * min(1, k * 2), y - s + 2 * s * min(1, k * 2)); cr.stroke()
        if k > 0.5:
            q = (k - 0.5) * 2
            cr.move_to(x + s, y - s); cr.line_to(x + s - 2 * s * q, y - s + 2 * s * q); cr.stroke()
    cr.restore()

def geo_path(cr, pts, cam, close=False):
    for i, (lo, la) in enumerate(pts):
        x, y = geo2s(lo, la, cam)
        (cr.move_to if i == 0 else cr.line_to)(x, y)
    if close: cr.close_path()

def dashed_outline(cr, pts, cam, a, t, fill=None):
    if a <= 0: return
    cr.save()
    geo_path(cr, pts, cam, True)
    if fill:
        cr.set_source_rgba(*fill[:3], fill[3] * a); cr.fill_preserve()
    cr.set_source_rgba(1, 1, 1, a); cr.set_line_width(4); cr.set_dash([14, 10], -t * 40); cr.stroke()
    cr.restore()

def arrow(cr, pts, cam, prog, a, col, width=16):
    """pts in geo; prog 0..1 along length"""
    if a <= 0 or prog <= 0: return
    sp = [geo2s(*p, cam) for p in pts]
    # smooth with catmull-rom sampling
    def cr_pt(p0, p1, p2, p3, u):
        return tuple(0.5 * ((2 * p1[i]) + (-p0[i] + p2[i]) * u + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * u * u + (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * u ** 3) for i in range(2))
    ext = [sp[0]] + sp + [sp[-1]]
    dense = []
    for i in range(len(sp) - 1):
        for k in range(20):
            dense.append(cr_pt(ext[i], ext[i + 1], ext[i + 2], ext[i + 3], k / 20))
    dense.append(sp[-1])
    seg = [math.dist(dense[i], dense[i + 1]) for i in range(len(dense) - 1)]
    L = sum(seg) * prog
    out = [dense[0]]; acc = 0
    for i, s in enumerate(seg):
        if acc + s >= L:
            u = (L - acc) / s if s else 0
            out.append((dense[i][0] + (dense[i + 1][0] - dense[i][0]) * u, dense[i][1] + (dense[i + 1][1] - dense[i][1]) * u)); break
        acc += s; out.append(dense[i + 1])
    if len(out) < 2: return
    ex, ey = out[-1]; px, py = out[-2]
    ang = math.atan2(ey - py, ex - px)
    cr.save(); cr.push_group()
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    hl = width * 2.2
    body = out[:]
    for lw, c in ((width + 8, (0.03, 0.05, 0.15)), (width, col)):
        cr.set_source_rgb(*c); cr.set_line_width(lw)
        cr.move_to(*body[0])
        for q in body[1:-1]: cr.line_to(*q)
        cr.line_to(ex - math.cos(ang) * hl * 0.6, ey - math.sin(ang) * hl * 0.6)
        cr.stroke()
        e = 4 if lw > width else 0
        cr.move_to(ex + math.cos(ang) * e, ey + math.sin(ang) * e)
        cr.line_to(ex - math.cos(ang - 0.5) * (hl + e), ey - math.sin(ang - 0.5) * (hl + e))
        cr.line_to(ex - math.cos(ang + 0.5) * (hl + e), ey - math.sin(ang + 0.5) * (hl + e))
        cr.close_path(); cr.fill()
    cr.pop_group_to_source(); cr.paint_with_alpha(a); cr.restore()

def key(cr, x, y, text, a, pressed=0.0, size=42):
    if a <= 0: return
    font(cr, size, cairo.FONT_WEIGHT_BOLD)
    ext = cr.text_extents(text)
    w = ext[4] + 70; h = size * 2.1
    sc = 0.6 + 0.4 * ease(a * 1.4)
    cr.save(); cr.translate(x, y); cr.scale(sc, sc)
    dy = 8 * pressed
    cr.push_group()
    rrect(cr, -w / 2 + 6, -h / 2 + 14, w, h, 18); cr.set_source_rgba(0, 0, 0, 0.45); cr.fill()
    rrect(cr, -w / 2, -h / 2 + 10, w, h, 18); cr.set_source_rgb(0.62, 0.64, 0.68); cr.fill()
    rrect(cr, -w / 2, -h / 2 + dy, w, h, 18)
    g = cairo.LinearGradient(0, -h / 2, 0, h / 2); g.add_color_stop_rgb(0, 1, 1, 1); g.add_color_stop_rgb(1, 0.86, 0.87, 0.9)
    cr.set_source(g); cr.fill()
    cr.set_source_rgb(0.08, 0.08, 0.1); cr.move_to(-ext[4] / 2, size * 0.36 + dy); cr.show_text(text)
    cr.pop_group_to_source(); cr.paint_with_alpha(min(1, a * 1.5)); cr.restore()

def cursor(cr, x, y, a, s=1.6):
    if a <= 0: return
    cr.save(); cr.translate(x, y); cr.scale(s, s)
    pts = [(0, 0), (0, 34), (8, 26), (14, 40), (20, 37), (14, 24), (25, 24)]
    cr.move_to(*pts[0])
    for p in pts[1:]: cr.line_to(*p)
    cr.close_path()
    cr.set_source_rgba(1, 1, 1, a); cr.fill_preserve(); cr.set_source_rgba(0, 0, 0, a); cr.set_line_width(2); cr.stroke()
    cr.restore()

def big_text(cr, x, y, parts, size, a=1.0, sc=1.0, maxw=980):
    """parts: list of (text, highlighted). centered line"""
    font(cr, size, cairo.FONT_WEIGHT_BOLD)
    widths = [cr.text_extents(p)[4] for p, _ in parts]
    tw = sum(widths)
    if tw > maxw:
        size = size * maxw / tw; font(cr, size); widths = [cr.text_extents(p)[4] for p, _ in parts]; tw = sum(widths)
    cr.save(); cr.translate(x, y); cr.scale(sc, sc)
    cx = -tw / 2
    cr.new_path()
    for (p, hl), w in zip(parts, widths):
        cr.move_to(cx, 0); cr.text_path(p); cx += w
    path = cr.copy_path()
    cr.new_path(); cr.translate(3, 5); cr.append_path(path); cr.set_source_rgba(0, 0, 0, 0.5 * a); cr.fill()
    cr.translate(-3, -5)
    cr.new_path(); cr.append_path(path)
    cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_line_width(size * 0.16); cr.set_source_rgba(0, 0, 0, a); cr.stroke()
    cx = -tw / 2
    for (p, hl), w in zip(parts, widths):
        cr.move_to(cx, 0); cr.text_path(p); cx += w
        cr.set_source_rgba(*(GREEN if hl else (1, 1, 1)), a); cr.fill()
    cr.restore()

def parse(s):
    """'MOT *VERT* MOT' -> parts"""
    out = []
    for i, chunk in enumerate(s.split('*')):
        if chunk: out.append((chunk, i % 2 == 1))
    return out

# ---------------- captions ----------------
CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.6, "*SUPPRIMER* L'HIMALAYA"),
 (2.6, 3.9, "À LA PLACE :"), (3.9, 5.4, "UNE *MER*|DE *2 700 KM*"),
 (5.4, 7.6, "ADIEU *L'EVEREST*"), (7.6, 9.8, "ET SES *8 849 M*"),
 (9.8, 11.6, "ET ADIEU *TOUS*|LES SOMMETS"), (11.6, 13.6, "DE PLUS DE|*8 000 MÈTRES*"),
 (13.6, 15.0, "*PREMIER* PROBLÈME"), (15.0, 16.6, "L'HIMALAYA,|C'ÉTAIT UN *MUR*"),
 (16.6, 18.3, "IL BLOQUAIT|L'AIR *FROID*"), (18.3, 19.9, "VENU DE *SIBÉRIE*"),
 (19.9, 21.6, "SANS MUR, IL|*DESCEND*"), (21.6, 23.3, "JUSQU'EN *INDE*"),
 (23.3, 25.3, "ET *ÉTOUFFE*|LA MOUSSON"), (25.3, 27.6, "OR LA MOUSSON,|C'EST *75 %*"),
 (27.6, 30.3, "DES *PLUIES*|DE L'INDE"),
 (30.3, 32.6, "DANS LES MODÈLES|*CLIMATIQUES*"), (32.6, 35.4, "MOINS DE MONTAGNE|= *MOINS DE MOUSSON*"),
 (35.4, 36.8, "*DEUXIÈME* PROBLÈME"), (36.8, 38.2, "*L'EAU*"),
 (38.2, 40.2, "SES GLACIERS =|LE *3E PÔLE*"), (40.2, 42.6, "LA PLUS GRANDE RÉSERVE|DE *GLACE* HORS DES PÔLES"),
 (42.6, 45.2, "ILS ALIMENTENT|*10 GRANDS FLEUVES*"), (45.2, 49.0, "*INDUS*, *GANGE*,|*MÉKONG*, *YANGTSÉ*…"),
 (49.0, 51.4, "*1,65 MILLIARD*|DE PERSONNES"), (51.4, 53.7, "EN AVAL|*DÉPENDENT* DE CETTE EAU"),
 (53.7, 56.4, "PLUS DE RÉSERVE|POUR LA *SAISON SÈCHE*"), (56.4, 58.7, "LES FLEUVES DEVIENNENT|*CAPRICIEUX*"),
 (58.7, 60.4, "ET LE *NÉPAL* ?"), (60.4, 63.2, "PRESQUE ENTIÈREMENT|*SOUS L'EAU*"),
 (63.2, 65.2, "LE PLUS *FOU* ?"), (65.2, 67.7, "L'INDE POUSSE TOUJOURS|VERS LE *NORD*"),
 (67.7, 69.8, "LA MER SE|*REFERMERAIT*…"), (69.8, 71.6, "ET LES MONTAGNES|*REPOUSSERAIENT*"),
 (71.6, 75.0, "BON… JE LE|*REMETS* ?"),
]

def draw_caption(cr, t):
    for t0, t1, s in CAPS:
        if t0 <= t < t1:
            k = t - t0
            sc = 1.0 + 0.18 * (1 - ease(k / 0.14))
            lines = s.split('|')
            y0 = 1400 - (len(lines) - 1) * 40
            for i, ln in enumerate(lines):
                big_text(cr, 540, y0 + i * 84, parse(ln), 70, 1.0, sc)

# ---------------- scenes ----------------
PEAKS = [(86.925, 27.988), (76.51, 35.88), (88.15, 27.70), (87.09, 27.89), (86.66, 28.09), (83.49, 28.70),
         (84.56, 28.55), (74.59, 35.24), (83.82, 28.60), (76.70, 35.72), (76.57, 35.81), (85.78, 28.35), (76.65, 35.76), (86.93, 27.96)]

def prep_rivers():
    out = {}
    src = (87, 31)
    for name, lines in GEO['rivers'].items():
        segs = []
        for ln in lines:
            if len(ln) < 2: continue
            d0 = math.dist(ln[0], src); d1 = math.dist(ln[-1], src)
            if d1 < d0: ln = ln[::-1]
            start = min(d0, d1)
            acc = [start]
            for a, b in zip(ln, ln[1:]): acc.append(acc[-1] + math.dist(a, b))
            segs.append((ln, acc))
        out[name] = segs
    return out
RIV = prep_rivers()
RIV_LABEL = {'Indus': (70.5, 28.5), 'Gange': (82.5, 25.0), 'Brahmapoutre': (92.5, 25.6), 'Yangtsé': (108, 30.5),
             'Mékong': (102.5, 17.5), 'Fleuve Jaune': (104, 37.5), 'Salouen': (98.6, 21), 'Irrawaddy': (95.0, 18.5)}

def draw_rivers(cr, cam, prog, a, dry=0.0, t=0):
    if a <= 0: return
    R = 4 + prog * 40
    col = tuple(CYAN[i] * (1 - dry) + (0.75, 0.55, 0.32)[i] * dry for i in range(3))
    for lw, c in ((9, (0.02, 0.1, 0.25, 0.7 * a)), (5, col + (a,))):
        cr.set_line_width(lw); cr.set_source_rgba(*c)
        cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
        if dry > 0.3: cr.set_dash([10, 14], -t * 20)
        else: cr.set_dash([])
        for name, segs in RIV.items():
            for ln, acc in segs:
                started = False
                for (p, d) in zip(ln, acc):
                    if d > R: break
                    x, y = geo2s(*p, cam)
                    if not started: cr.move_to(x, y); started = True
                    else: cr.line_to(x, y)
                cr.stroke()
    cr.set_dash([])

def bar_panel(cr, t, a):
    if a <= 0: return
    cr.save(); cr.push_group()
    x, y, w, h = 150, 260, 780, 430
    rrect(cr, x + 4, y + 10, w, h, 28); cr.set_source_rgba(0, 0, 0.05, 0.35); cr.fill()
    rrect(cr, x, y, w, h, 28)
    g = cairo.LinearGradient(0, y, 0, y + h); g.add_color_stop_rgba(0, 0.18, 0.27, 0.72, 0.96); g.add_color_stop_rgba(1, 0.06, 0.09, 0.32, 0.96)
    cr.set_source(g); cr.fill_preserve()
    gb = cairo.LinearGradient(0, y, 0, y + h); gb.add_color_stop_rgba(0, 0.75, 0.85, 1, 0.9); gb.add_color_stop_rgba(1, 0.45, 0.55, 1, 0.3)
    cr.set_source(gb); cr.set_line_width(2.5); cr.stroke()
    font(cr, 30); cr.set_source_rgb(1, 1, 1)
    u = ease((t - 31.4) / 3.0)
    vals = [1 - 0.8 * u, 1 - 0.6 * u]
    labels = [("Hauteur Himalaya", "1f3d4", (0.85, 0.85, 0.9)), ("Force de la mousson", "1f327", CYAN)]
    for i, ((lab, ic, col), v) in enumerate(zip(labels, vals)):
        by = y + 70 + i * 170
        draw_icon(cr, ic, x + 55, by + 10, 50)
        cr.set_source_rgb(1, 1, 1); font(cr, 32); cr.move_to(x + 95, by + 20); cr.show_text(lab)
        rrect(cr, x + 40, by + 55, w - 80, 56, 12); cr.set_source_rgba(1, 1, 1, 0.12); cr.fill()
        rrect(cr, x + 40, by + 55, max(30, (w - 80) * v), 56, 12); cr.set_source_rgb(*col); cr.fill()
        font(cr, 30); cr.set_source_rgb(0.05, 0.07, 0.2); cr.move_to(x + 60, by + 94); cr.show_text("%d %%" % round(v * 100))
    font(cr, 22, cairo.FONT_WEIGHT_NORMAL); cr.set_source_rgba(1, 1, 1, 0.7)
    cr.move_to(x + 40, y + h - 22); cr.show_text("Tendance illustrative · d'après Boos & Kuang (Nature, 2010)")
    cr.pop_group_to_source(); cr.paint_with_alpha(a); cr.restore()

def pie(cr, x, y, rad, frac, a):
    if a <= 0: return
    cr.save()
    cr.arc(x, y, rad + 4, 0, 2 * math.pi); cr.set_source_rgba(0.03, 0.05, 0.15, a); cr.fill()
    cr.arc(x, y, rad, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, a); cr.fill()
    cr.move_to(x, y); cr.arc(x, y, rad, -math.pi / 2, -math.pi / 2 + 2 * math.pi * frac); cr.close_path()
    cr.set_source_rgba(*CYAN, a); cr.fill()
    cr.restore()

def overlay(cr, t, cam):
    # --- intro title
    a = life(t, 0.0, 2.6, 0.3)
    if a > 0:
        big_text(cr, 540, 300, parse("ET SI ON *SUPPRIMAIT*"), 64, a)
        big_text(cr, 540, 380, parse("*L'HIMALAYA* ?"), 64, a)
    # --- highlight + suppr
    a = life(t, 0.25, 2.9, 0.3)
    hl_fill = (0.95, 0.55, 0.2, 0.45)
    dashed_outline(cr, POLY, cam, a, t, hl_fill)
    kx, ky = 540, 1130
    key(cr, kx, ky, "SUPPR", life(t, 0.7, 2.6, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.6:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1500 + (ky + 10 - 1500) * u, life(t, 0.9, 2.6, 0.2))
    # --- new sea
    a = life(t, 3.0, 5.6, 0.3)
    dashed_outline(cr, POLY, cam, a * 0.8, t)
    tag(cr, 540, 560, "≈ 2 700 km de long", a, ic='1f30a', size=36)
    # --- Everest
    ex, ey = geo2s(86.925, 27.988, cam)
    a = life(t, 6.0, 10.2)
    pin(cr, ex, ey, a)
    tag(cr, ex, ey - 90, "Everest · 8 849 m", a, ic='1f3d4', anchor='c')
    cross(cr, ex, ey - 35, ramp(t, 7.9, 0.4) * life(t, 6.0, 10.2), 26)
    # --- 8000ers
    for i, (lo, la) in enumerate(PEAKS):
        x, y = geo2s(lo, la, cam)
        a = life(t, 10.6 + i * 0.12, 13.8)
        if a > 0:
            draw_icon(cr, '1f3d4', x, y - 10, 46, a)
            cross(cr, x, y - 10, ramp(t, 11.8 + i * 0.07, 0.3) * a, 16)
    tag(cr, 540, 560, "14 sommets > 8 000 m : tous effacés", life(t, 11.0, 13.8), ic='1f3d4', size=32)
    # --- wall
    wa = life(t, 14.6, 21.2, 0.4)
    if wa > 0:
        crack = ramp(t, 19.9, 1.0)
        cr.save(); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
        geo_path(cr, CENTER, cam)
        path = cr.copy_path(); cr.new_path()
        for lw, c in ((34, (0.05, 0.05, 0.1)), (24, (0.88, 0.86, 0.82))):
            cr.append_path(path); cr.set_line_width(lw); cr.set_source_rgba(*c, wa * (1 - 0.6 * crack))
            if crack > 0: cr.set_dash([40 * (1 - crack) + 8, 30 * crack + 2])
            cr.stroke(); cr.set_dash([])
        cr.restore()
        mx, my = geo2s(*CENTER[6], cam)
        tag(cr, mx, my + 80, "le « mur » himalayen", wa, ic='1f9ca' if False else '1f3d4', size=30, strike=crack)
    # cold air
    cold_a = life(t, 16.4, 25.0, 0.4)
    cold_paths = [[(78, 52), (80, 45), (81, 37), (79, 29), (78, 22)],
                  [(92, 53), (90, 45), (87, 37), (84, 29), (82, 22.5)],
                  [(104, 50), (99, 43), (93, 36), (89, 29), (87, 24)]]
    for k, pth in enumerate(cold_paths):
        if t < 19.9:
            prog = 0.55 * ease((t - 16.6 - k * 0.2) / 1.2)
        else:
            prog = 0.55 + 0.45 * ease((t - 20.0 - k * 0.15) / 1.4)
        arrow(cr, pth, cam, prog, cold_a, ICE, 14)
    sx, sy = geo2s(92, 49, cam)
    tag(cr, sx, sy, "air froid et sec de Sibérie", life(t, 16.8, 23.3), ic='2744', size=30)
    ix, iy = geo2s(79, 21, cam)
    a = life(t, 21.5, 23.6)
    if a > 0: draw_icon(cr, '1f321', ix + 60, iy, 70, a)
    # monsoon
    mon_a = life(t, 23.0, 30.3, 0.4)
    mon = [[(62, 8), (68, 14), (73, 19), (77, 24)], [(85, 5), (88, 13), (88, 19), (85, 24)]]
    for k, pth in enumerate(mon):
        prog = ease((t - 23.1 - k * 0.2) / 1.0)
        squash = ramp(t, 24.3, 0.8)
        arrow(cr, pth, cam, prog * (1 - 0.45 * squash), mon_a * (1 - 0.5 * squash), CYAN, 18)
    a = life(t, 23.4, 30.3)
    if a > 0:
        cx_, cy_ = geo2s(78, 21, cam)
        draw_icon(cr, '1f327', cx_, cy_, 110, a)
        cross(cr, cx_, cy_, ramp(t, 24.4, 0.4) * a, 40)
    # India + 75%
    a = life(t, 25.3, 30.3)
    if a > 0:
        cr.save(); geo_path(cr, GEO['India'], cam, True)
        cr.set_source_rgba(0.3, 0.75, 1.0, 0.28 * a); cr.fill_preserve()
        cr.set_source_rgba(1, 1, 1, a); cr.set_line_width(3); cr.set_dash([12, 8], -t * 30); cr.stroke(); cr.restore()
        w, h = tag(cr, 560, 560, "75 % des pluies de l'Inde", a, size=34)
        pie(cr, 560 - w / 2 - 50, 560, 40, 0.75 * ease((t - 25.6) / 1.0), a)
    # models panel
    bar_panel(cr, t, life(t, 30.6, 35.4))
    # glaciers / 3rd pole
    a = life(t, 37.5, 42.8)
    if a > 0:
        fade = ramp(t, 40.8, 1.5)
        for i in range(60):
            u = i / 59
            j = u * (len(CENTER) - 1); k = int(min(j, len(CENTER) - 2)); f = j - k
            lo = CENTER[k][0] + (CENTER[k + 1][0] - CENTER[k][0]) * f + math.sin(i * 7.1) * 0.8
            la = CENTER[k][1] + (CENTER[k + 1][1] - CENTER[k][1]) * f + math.cos(i * 3.3) * 0.7
            x, y = geo2s(lo, la, cam)
            tw = 0.6 + 0.4 * math.sin(t * 6 + i)
            rr = 9 * tw * (1 - fade)
            if rr > 0.5:
                cr.arc(x, y, rr, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, a * 0.9 * (1 - fade)); cr.fill()
        tag(cr, 540, 560, "« 3e pôle » : 1re réserve de glace", a, ic='1f9ca', size=31)
        tag(cr, 540, 650, "hors Arctique et Antarctique", a, size=26)
        tag(cr, 540, 740, "glaciers : effacés", ramp(t, 40.6, 0.4) * a, size=30, strike=ramp(t, 41.2, 0.5))
    # rivers
    ra = life(t, 42.6, 58.8, 0.4)
    prog = ease((t - 42.8) / 3.5)
    dry = ramp(t, 54.0, 1.6)
    draw_rivers(cr, cam, prog, ra * (1 - 0.35 * dry), dry, t)
    for i, (name, (lo, la)) in enumerate(RIV_LABEL.items()):
        x, y = geo2s(lo, la, cam)
        tag(cr, x, y, name, life(t, 45.0 + i * 0.25, 53.6), size=26)
    tag(cr, 540, 520, "10 grands fleuves", life(t, 42.8, 49.0), ic='1f30a', size=34)
    # 1.65 billion
    a = life(t, 49.0, 53.7)
    if a > 0:
        v = 1.65 * ease((t - 49.1) / 1.4)
        tag(cr, 540, 560, ("%.2f milliard" % v).replace('.', ','), a, ic='1f465', size=48)
        tag(cr, 540, 670, "de personnes en aval", a, size=30)
    a = life(t, 53.8, 58.8)
    if a > 0:
        draw_icon(cr, '2600', 860, 480, 130, a)
        tag(cr, 540, 600, "réserve d'eau saison sèche", a, ic='1f4a7', size=30, strike=ramp(t, 54.6, 0.6))
    # Nepal
    a = life(t, 59.4, 63.4)
    if a > 0:
        cr.save(); geo_path(cr, GEO['Nepal'], cam, True)
        cr.set_source_rgba(0.95, 0.55, 0.2, 0.12 * a); cr.fill_preserve()
        cr.set_source_rgba(1, 1, 1, a); cr.set_line_width(4); cr.set_dash([14, 10], -t * 40); cr.stroke(); cr.restore()
        nx, ny = geo2s(84.1, 28.4, cam)
        pin(cr, nx, ny, a); tag(cr, nx, ny - 90, "Népal", a, size=34)
        tag(cr, 540, 470, "≈ 85 % du pays sous l'eau", life(t, 60.3, 63.4), ic='1f30a', size=34)
        items = [("montagnes", '1f3d4'), ("tourisme", '1f3d5')]
        for i, (lab, ic) in enumerate(items):
            t0 = 60.9 + i * 0.45
            tag(cr, 540, 570 + i * 95, lab, life(t, t0, 63.4), ic=ic, size=32, strike=ramp(t, t0 + 0.35, 0.4))
    # India pushing north
    a = life(t, 64.0, 68.2)
    if a > 0:
        push = 0.25 * math.sin((t - 64) * 4) ** 2 if t > 65 else 0
        cr.save(); cr.translate(0, -push * 20)
        geo_path(cr, GEO['India'], cam, True)
        cr.set_source_rgba(0.95, 0.55, 0.2, 0.33 * a); cr.fill_preserve()
        cr.set_source_rgba(1, 1, 1, a); cr.set_line_width(3); cr.set_dash([12, 8], -t * 30); cr.stroke(); cr.restore()
        for k, lo in enumerate((75, 80, 85)):
            arrow(cr, [(lo, 18), (lo, 22), (lo + 0.3, 26.5)], cam, ease((t - 65.2 - k * 0.15) / 0.8), a, (0.98, 0.6, 0.25), 16)
        tag(cr, 540, 560, "≈ quelques cm par an", ramp(t, 65.4) * a, ic='1f9ed', size=34)
    # regrowth
    a = life(t, 68.4, 71.6)
    if a > 0:
        yrs = ease((t - 68.6) / 2.2)
        tag(cr, 540, 560, "+ %s ans" % format(int(yrs * 5_000_000), ',').replace(',', ' '), a, ic='23f3', size=40)
        tag(cr, 540, 660, "quelques millions d'années (ordre de grandeur)", a, size=24)
    # ctrl+z
    kx, ky = 540, 1130
    key(cr, kx, ky, "CTRL + Z", life(t, 71.8, 75.2, 0.25), pressed=life(t, 73.1, 73.5, 0.1))
    if t > 72.0:
        u = ease((t - 72.0) / 0.9)
        cursor(cr, 920 + (kx + 60 - 920) * u, 1560 + (ky + 10 - 1560) * u, ramp(t, 72.0, 0.2))
    a = ramp(t, 73.4, 0.3)
    dashed_outline(cr, POLY, cam, a * (1 - ramp(t, 74.3, 0.5)), t, (0.3, 0.9, 0.4, 0.3))

def render(t):
    cam = camera(t)
    img = map_frame(t, cam)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf)
    cr.set_antialias(cairo.ANTIALIAS_BEST)
    overlay(cr, t, cam)
    draw_caption(cr, t)
    ov = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    a = ov[..., 3:4].astype(np.uint16)
    out = ((img.astype(np.uint16) * (255 - a)) // 255 + ov[..., :3]).astype(np.uint8)
    return out

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for ts in sys.argv[2:]:
            cv2.imwrite('still_%s.jpg' % ts, render(float(ts)), [cv2.IMWRITE_JPEG_QUALITY, 88])
    else:
        t0, t1, outf = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', outf], stdin=subprocess.PIPE)
        n0, n1 = round(t0 * FPS), round(t1 * FPS)
        for n in range(n0, n1):
            p.stdin.write(render(n / FPS).tobytes())
        p.stdin.close(); sys.exit(p.wait())
