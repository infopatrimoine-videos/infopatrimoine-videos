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

def draw_caption(cr, t):
    for t0, t1, s in CAPS:
        if t0 <= t < t1:
            k = t - t0
            sc = 1.0 + 0.18 * (1 - ease(k / 0.14))
            lines = s.split('|')
            y0 = 1400 - (len(lines) - 1) * 40
            for i, ln in enumerate(lines):
                big_text(cr, 540, y0 + i * 84, parse(ln), 70, 1.0, sc)

