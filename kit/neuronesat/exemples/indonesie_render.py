import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
L0, B1 = 80, 50

exec(open('helpers.py').read())

def grade(im):
    b, g, r = [c.astype(np.int16) for c in cv2.split(im)]
    water = np.clip((b - r - 15) * 6, 0, 255).astype(np.uint8)
    water = cv2.GaussianBlur(water, (0, 0), 2)[..., None].astype(np.uint16)
    dark = im.astype(np.uint16)
    dark = np.dstack([dark[..., 0] * 62 // 100, dark[..., 1] * 66 // 100, dark[..., 2] * 45 // 100])
    return ((im.astype(np.uint16) * (255 - water) + dark * water) // 255).astype(np.uint8)

LEV = {}
for p, suf in ((60, ''), (30, '_h'), (15, '_q')):
    LEV[p] = tuple(grade(cv2.imread('%s%s.png' % (n, suf))) for n in ('base', 'sea'))
MASK = cv2.imread('mask.png', 0)
IND = json.load(open('indonesia.json'))
IND_BIG = [p for p in IND if len(p) > 25]

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG3 = (np.dstack([np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

# ---------- photos ----------
PHOTO_SPECS = {  # name: (w, h, credit)
    'jakarta': (600, 400, 'Eko Herwantoro'), 'orang': (430, 560, 'Sies Kranen'), 'komodo': (600, 400, 'Mitch Hodiono'),
    'volcan': (600, 400, 'Spenser Sembrat'), 'muscade': (400, 520, '@xerophiite'), 'manhattan': (600, 400, 'Luca Bravo'),
}
PHOTOS = {}
for n, (w, h, cred) in PHOTO_SPECS.items():
    im = cv2.imread('photos/%s.jpg' % n)
    ih, iw = im.shape[:2]
    sc = max(w / iw, h / ih)
    im = cv2.resize(im, (int(iw * sc + 1), int(ih * sc + 1)), interpolation=cv2.INTER_AREA)
    oy = (im.shape[0] - h) // 2; ox = (im.shape[1] - w) // 2
    if n == 'orang': oy = int((im.shape[0] - h) * 0.35)
    im = im[oy:oy + h, ox:ox + w]
    cv2.imwrite('photos/_%s.png' % n, im)
    PHOTOS[n] = (cairo.ImageSurface.create_from_png('photos/_%s.png' % n), w, h, cred)

def photo(cr, name, cx, cy, a, rot=0.0, scale=1.0):
    if a <= 0: return
    surf, w, h, cred = PHOTOS[name]
    k = ease(min(1, a * 1.25))
    pop = 0.6 + 0.4 * k + 0.06 * math.sin(k * math.pi)
    b = 14; bb = 44
    cr.save(); cr.translate(cx, cy + (1 - k) * 60); cr.rotate(math.radians(rot) * (0.4 + 0.6 * k)); cr.scale(pop * scale, pop * scale)
    cr.push_group()
    for i in range(7, 0, -1):
        rrect(cr, -w / 2 - b - i * 2 + 4, -h / 2 - b - i * 2 + 12, w + 2 * b + i * 4, h + b + bb + i * 4, 16 + i * 2)
        cr.set_source_rgba(0, 0, 0.05, 0.06); cr.fill()
    rrect(cr, -w / 2 - b, -h / 2 - b, w + 2 * b, h + b + bb, 16); cr.set_source_rgb(0.98, 0.98, 0.97); cr.fill()
    cr.save(); rrect(cr, -w / 2, -h / 2, w, h, 8); cr.clip()
    cr.set_source_surface(surf, -w / 2, -h / 2); cr.paint(); cr.restore()
    font(cr, 20, cairo.FONT_WEIGHT_NORMAL); cr.set_source_rgba(0.25, 0.27, 0.35, 1)
    txt = "Photo : %s / Unsplash" % cred
    e = cr.text_extents(txt); cr.move_to(w / 2 - e[4], h / 2 + 30); cr.show_text(txt)
    cr.pop_group_to_source(); cr.paint_with_alpha(min(1, a * 1.6)); cr.restore()

def swap_arrows(cr, x1, x2, y, a):
    if a <= 0: return
    for k, (xa, xb, dy) in enumerate(((x1, x2, -26), (x2, x1, 26))):
        u = ease(min(1, a * 1.4 - k * 0.2))
        if u <= 0: continue
        cr.save(); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        xe = xa + (xb - xa) * u
        for lw, c in ((16, (0.03, 0.05, 0.15)), (9, GREEN)):
            cr.set_source_rgb(*c); cr.set_line_width(lw)
            cr.move_to(xa, y + dy); cr.line_to(xe, y + dy); cr.stroke()
            d = 1 if xb > xa else -1
            cr.move_to(xe - d * 22, y + dy - 16); cr.line_to(xe, y + dy); cr.line_to(xe - d * 22, y + dy + 16); cr.stroke()
        cr.restore()

CAM = [
    (0.0, 118, -1, 17), (2.6, 118, -2, 20), (6.6, 118, -2, 20.5),
    (7.4, 106, 1.0, 26), (12.3, 106, 1.0, 27),
    (13.2, 119.5, -5.4, 60), (16.4, 119.5, -5.4, 63),
    (17.2, 118, -2, 20), (18.0, 118, -2, 20),
    (18.8, 118.0, -4.9, 55), (23.2, 118.0, -4.9, 58),
    (24.2, 118, -2, 18), (35.0, 118, -2, 19),
    (36.0, 129.9, -1.9, 70), (48.4, 129.9, -1.9, 74),
    (49.4, 118, -2, 20), (53.0, 118, -2, 21),
]
DUR = 53.0

def warp(img, p, cam):
    clon, clat, z = cam
    s = z / p
    M = np.float32([[s, 0, 540 + (L0 - clon) * z], [0, s, 960 - (B1 - clat) * z]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(40, 22, 8))

def state(t):
    if t < 2.0: return 0.0
    if t < 2.9: return ('sweep', (t - 2.0) / 0.9)
    if t < 50.3: return 1.0
    if t < 50.7: return 1 - ease((t - 50.3) / 0.4)
    return 0.0

MASKS = {}
def map_frame(t, cam):
    z = cam[2]
    p = 60 if z > 40 else (30 if z > 19 else 15)
    base, sea = LEV[p]
    f = state(t)
    if isinstance(f, tuple):
        u = f[1]
        a = warp(base, p, cam); b = warp(sea, p, cam)
        if p not in MASKS: MASKS[p] = MASK if p == 60 else cv2.resize(MASK, (base.shape[1], base.shape[0]), interpolation=cv2.INTER_AREA)
        m = warp(MASKS[p], p, cam).astype(np.float32) / 255
        sx, _ = geo2s(94 + u * 48, 0, cam)
        rx = np.clip((sx - np.arange(W, dtype=np.float32)) / 140.0 + 0.5, 0, 1)[None, :]
        al = (m * rx)[..., None]
        img = (a * (1 - al) + b * al).astype(np.uint8)
    elif f <= 0.001: img = warp(base, p, cam)
    elif f >= 0.999: img = warp(sea, p, cam)
    else: img = cv2.addWeighted(warp(base, p, cam), 1 - f, warp(sea, p, cam), f, 0)
    return cv2.multiply(img, VIG3, scale=1 / 255)

CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.7, "*SUPPRIMER* L'INDONÉSIE"),
 (2.7, 4.6, "*17 000 ÎLES*…"), (4.6, 6.6, "ET *285 MILLIONS*|D'HABITANTS"),
 (6.6, 8.0, "*PREMIER* PROBLÈME"), (8.0, 10.3, "LES ORANGS-OUTANS|DE *SUMATRA* : DISPARUS"),
 (10.3, 12.5, "À BORNÉO, IL NE RESTE|QUE LA PARTIE *MALAISIENNE*"),
 (12.5, 14.5, "ET LE *DRAGON DE KOMODO*…"), (14.5, 16.5, "N'EXISTE *NULLE PART*|AILLEURS"),
 (16.5, 18.0, "*DEUXIÈME* PROBLÈME"), (18.0, 20.6, "EN 1815, LE *TAMBORA*|EXPLOSE"),
 (20.6, 23.4, "LA PLUS GROSSE ÉRUPTION|*JAMAIS ENREGISTRÉE*"),
 (23.4, 26.4, "1816 : *L'ANNÉE*|*SANS ÉTÉ*"), (26.4, 29.6, "EN SUISSE, IL PLEUT|*TOUT L'ÉTÉ*"),
 (29.6, 32.6, "ENFERMÉE, MARY SHELLEY|IMAGINE *FRANKENSTEIN*"), (32.6, 35.0, "SANS INDONÉSIE…|PAS DE *FRANKENSTEIN* ?"),
 (35.0, 36.6, "*TROISIÈME* PROBLÈME"), (36.6, 39.6, "LA MUSCADE NE POUSSAIT|QU'AUX *ÎLES BANDA*"),
 (39.6, 42.6, "EN 1667, LES NÉERLANDAIS|CÈDENT *MANHATTAN*…"), (42.6, 45.6, "POUR GARDER *RUN*,|UNE ÎLE DE 3 KM"),
 (45.6, 48.6, "SANS INDONÉSIE, NEW YORK|SERAIT-ELLE *NÉERLANDAISE* ?"),
 (48.6, 53.0, "BON… JE LA|*REMETS* ?"),
]

def overlay(cr, t, cam):
    a = life(t, 0.0, 2.7, 0.3)
    if a > 0:
        big_text(cr, 540, 300, parse("ET SI ON *SUPPRIMAIT*"), 66, a)
        big_text(cr, 540, 382, parse("*L'INDONÉSIE* ?"), 66, a)
    a = life(t, 0.25, 2.9, 0.3)
    for p in IND_BIG: dashed_outline(cr, p, cam, a, t, (0.95, 0.55, 0.2, 0.5))
    kx, ky = 540, 1130
    key(cr, kx, ky, "SUPPR", life(t, 0.6, 2.6, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.6:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1500 + (ky + 10 - 1500) * u, life(t, 0.9, 2.6, 0.2))
    # islands / people
    tag(cr, 540, 760, "4e pays le plus peuplé du monde", life(t, 4.8, 6.8), ic='1f465', size=30)
    photo(cr, 'jakarta', 540, 470, life(t, 4.6, 6.8, 0.3), -3)
    tag(cr, 540, 520, "17 000+ îles effacées", life(t, 2.9, 4.6), ic='1f30a', size=34)
    # orangutans
    a = life(t, 8.0, 12.6)
    if a > 0:
        for n, lo, la in (("Sumatra", 99.5, 1.0), ("Bornéo (Kalimantan)", 113.5, -0.5)):
            x, y = geo2s(lo, la, cam); pin(cr, x, y, a); tag(cr, x, y + 50, n, a, size=26)
        x, y = geo2s(99.5, 1.0, cam); cross(cr, x, y - 35, ramp(t, 9.0, 0.4) * a, 24)
        x, y = geo2s(115.5, 4.5, cam)
        tag(cr, x, y - 60, "Sabah & Sarawak (Malaisie) : restent", life(t, 10.4, 12.6), size=24)
    photo(cr, 'orang', 300, 560, life(t, 8.0, 12.6, 0.3), -4)
    # komodo
    a = life(t, 13.2, 16.6)
    if a > 0:
        x, y = geo2s(119.5, -8.55, cam); pin(cr, x, y, a); tag(cr, x, y + 55, "île de Komodo", a, size=28)
        tag(cr, 540, 790, "plus grand lézard du monde", life(t, 14.6, 16.6), size=28)
    photo(cr, 'komodo', 540, 460, life(t, 12.6, 16.6, 0.3), 3)
    # tambora
    a = life(t, 18.8, 23.6)
    if a > 0:
        x, y = geo2s(118.0, -8.25, cam); pin(cr, x, y, a); tag(cr, x, y + 55, "Tambora · avril 1815", a, size=28)
    photo(cr, 'volcan', 540, 460, life(t, 18.4, 23.5, 0.3), -3)
    # 1816
    a = life(t, 23.6, 35.0)
    if a > 0:
        tag(cr, 540, 450, "1816 : « l'année sans été »", life(t, 23.6, 29.8), ic='2744', size=34)
        draw_icon(cr, '1f327', 380, 600, 120, life(t, 24.0, 29.8)); draw_icon(cr, '2744', 540, 600, 100, life(t, 24.3, 29.8)); draw_icon(cr, '1f321', 690, 600, 110, life(t, 24.6, 29.8))
        tag(cr, 540, 740, "pluie et froid en Europe et en Amérique du Nord", life(t, 26.4, 29.8), size=24)
        aa = life(t, 29.6, 35.0)
        if aa > 0:
            draw_icon(cr, '1f4d6', 540, 560, 170 + 8 * math.sin(t * 4), aa)
            tag(cr, 540, 720, "Frankenstein · écrit en 1816, publié en 1818", aa, size=26)
            tag(cr, 540, 810, "lac Léman (Suisse)", aa, size=26)
    # nutmeg / Manhattan
    a = life(t, 36.6, 48.8)
    if a > 0:
        x, y = geo2s(129.9, -4.53, cam); pin(cr, x, y, a); tag(cr, x, y + 55, "îles Banda", a, size=28)
        x2, y2 = geo2s(129.73, -4.55, cam)
        tag(cr, x2 - 40, y2 - 25, "île de Run", life(t, 42.6, 48.8), size=26, anchor='r')
    photo(cr, 'muscade', 290, 560, life(t, 36.6, 48.8, 0.3), -4, 0.92)
    photo(cr, 'manhattan', 770, 520, life(t, 39.6, 48.8, 0.3), 4, 0.62)
    swap_arrows(cr, 480, 600, 730, ramp(t, 42.8, 0.8) * life(t, 36.6, 48.8))
    tag(cr, 540, 900, "traité de Breda · 1667", life(t, 40.0, 48.8), size=28)
    # ctrl+z
    key(cr, kx, ky, "CTRL + Z", life(t, 48.8, 53.2, 0.25), pressed=life(t, 50.0, 50.4, 0.1))
    if t > 49.0:
        u = ease((t - 49.0) / 0.9)
        cursor(cr, 920 + (kx + 60 - 920) * u, 1560 + (ky + 10 - 1560) * u, ramp(t, 49.0, 0.2))
    a = ramp(t, 50.5, 0.3) * (1 - ramp(t, 52.0, 0.5))
    for p in IND_BIG: dashed_outline(cr, p, cam, a, t, (0.3, 0.9, 0.4, 0.3))

def render(t):
    cam = camera(t)
    img = map_frame(t, cam)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    cr = cairo.Context(surf); cr.set_antialias(cairo.ANTIALIAS_BEST)
    overlay(cr, t, cam); draw_caption(cr, t)
    ov = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    a = ov[..., 3:4].astype(np.uint16)
    return ((img.astype(np.uint16) * (255 - a)) // 255 + ov[..., :3]).astype(np.uint8)

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for ts in sys.argv[2:]:
            cv2.imwrite('still_%s.jpg' % ts, render(float(ts)), [cv2.IMWRITE_JPEG_QUALITY, 88])
    else:
        t0, t1, outf = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', outf], stdin=subprocess.PIPE)
        for n in range(round(t0 * FPS), round(t1 * FPS)):
            p.stdin.write(render(n / FPS).tobytes())
        p.stdin.close(); sys.exit(p.wait())
