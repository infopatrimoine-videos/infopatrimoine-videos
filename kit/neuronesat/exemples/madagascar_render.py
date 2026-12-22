import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
L0, B1 = 10, 25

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
MDG = json.load(open('madagascar.json'))
MDG_BIG = [p for p in MDG if len(p) > 25]

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG3 = (np.dstack([np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

# ---------- photos ----------
PHOTO_SPECS = {  # name: (w, h, credit)
    'lemur': (400, 500, 'Zdeněk Macháček'), 'cameleon': (520, 350, 'Pierre Bamin'),
    'baobab': (560, 370, 'Graphic Node'), 'vanille': (400, 500, 'Jocelyn Morales'),
}
PHOTOS = {}
for n, (w, h, cred) in PHOTO_SPECS.items():
    im = cv2.imread('photos/%s.jpg' % n)
    ih, iw = im.shape[:2]
    sc = max(w / iw, h / ih)
    im = cv2.resize(im, (int(iw * sc + 1), int(ih * sc + 1)), interpolation=cv2.INTER_AREA)
    oy = (im.shape[0] - h) // 2; ox = (im.shape[1] - w) // 2
    if n == 'lemur': oy = int((im.shape[0] - h) * 0.45)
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

def warp(img, p, cam):
    clon, clat, z = cam
    s = z / p
    M = np.float32([[s, 0, 540 + (L0 - clon) * z], [0, s, 960 - (B1 - clat) * z]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(40, 22, 8))

def state(t):
    if t < 2.0: return 0.0
    if t < 2.9: return ('sweep', (t - 2.0) / 0.9)
    if t < 50.4: return 1.0
    if t < 50.7: return 1 - ease((t - 50.4) / 0.4)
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
        sx, _ = geo2s(42.5 + u * 9, -19, cam)
        rx = np.clip((sx - np.arange(W, dtype=np.float32)) / 140.0 + 0.5, 0, 1)[None, :]
        al = (m * rx)[..., None]
        img = (a * (1 - al) + b * al).astype(np.uint8)
    elif f <= 0.001: img = warp(base, p, cam)
    elif f >= 0.999: img = warp(sea, p, cam)
    else: img = cv2.addWeighted(warp(base, p, cam), 1 - f, warp(sea, p, cam), f, 0)
    return cv2.multiply(img, VIG3, scale=1 / 255)

CAM = [
    (0.0, 47, -19.5, 30), (2.6, 47, -19.5, 34), (6.6, 47, -20, 36),
    (7.4, 47, -21, 44), (16.4, 47, -21, 46),
    (17.2, 47, -21, 44), (24.0, 47, -21, 44), (25.0, 52, -21, 22), (28.0, 52, -21, 22),
    (28.8, 47, -21, 44), (34.6, 47, -21, 46),
    (35.6, 42, -19, 30), (48.4, 42, -19, 32),
    (49.4, 47, -19.5, 34), (53.0, 47, -19.5, 35),
]
DUR = 53.0

CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.7, "*SUPPRIMER* MADAGASCAR"),
 (2.7, 4.7, "*587 000 KM²*…"), (4.7, 6.8, "ET *30 MILLIONS*|D'HABITANTS À RELOGER"),
 (6.8, 8.2, "*PREMIER* PROBLÈME"), (8.2, 11.2, "PLUS DE *100 ESPÈCES*|DE LÉMURIENS…"),
 (11.2, 14.0, "QUI NE VIVENT|*NULLE PART* AILLEURS"), (14.0, 16.8, "ET PRESQUE TOUS SES *REPTILES*|SONT UNIQUES AU MONDE"),
 (16.8, 18.2, "*DEUXIÈME* PROBLÈME"), (18.2, 21.2, "LES *BAOBABS*|SONT NÉS ICI"),
 (21.2, 24.2, "*6 ESPÈCES SUR 8*|POUSSENT À MADAGASCAR"), (24.2, 28.0, "DEUX ONT TRAVERSÉ LA MER|VERS L'*AFRIQUE* ET L'*AUSTRALIE*"),
 (28.0, 29.4, "*TROISIÈME* PROBLÈME"), (29.4, 32.0, "TA GLACE À LA *VANILLE*…"),
 (32.0, 34.8, "MADAGASCAR EN EST|LE *1ER PRODUCTEUR MONDIAL*"),
 (34.8, 36.4, "LE *PLUS FOU* ?"), (36.4, 39.4, "L'ÎLE EST ISOLÉE DEPUIS|*~90 MILLIONS* D'ANNÉES"),
 (39.4, 42.4, "LES ANCÊTRES DES LÉMURIENS|SONT VENUS D'*AFRIQUE*…"), (42.4, 45.4, "SUR DES *RADEAUX*|DE VÉGÉTATION !"),
 (45.4, 48.6, "LES COURANTS ALLAIENT|*VERS L'ÎLE* (MODÈLES)"),
 (48.6, 53.0, "BON… JE LA|*REMETS* ?"),
]

def overlay(cr, t, cam):
    a = life(t, 0.0, 2.7, 0.3)
    if a > 0:
        big_text(cr, 540, 300, parse("ET SI ON *SUPPRIMAIT*"), 66, a)
        big_text(cr, 540, 382, parse("*MADAGASCAR* ?"), 66, a)
    a = life(t, 0.25, 2.9, 0.3)
    for p in MDG_BIG: dashed_outline(cr, p, cam, a, t, (0.95, 0.55, 0.2, 0.5))
    kx, ky = 540, 1130
    key(cr, kx, ky, "SUPPR", life(t, 0.6, 2.6, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.6:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1500 + (ky + 10 - 1500) * u, life(t, 0.9, 2.6, 0.2))
    # fantôme de l'île
    ga = life(t, 3.0, 48.8, 0.5) * 0.45
    for p in MDG_BIG: dashed_outline(cr, p, cam, ga, t, None)
    # ampleur
    tag(cr, 540, 420, "4e plus grande île du monde", life(t, 2.9, 4.8), ic='1f30a', size=34)
    tag(cr, 540, 420, "30,3 millions d'habitants (2023)", life(t, 4.8, 6.8), ic='1f465', size=32)
    # lémuriens
    photo(cr, 'lemur', 250, 520, life(t, 8.0, 14.0, 0.3), -4)
    tag(cr, 800, 330, "100+ espèces", life(t, 8.4, 14.0), ic='1f412', size=30)
    tag(cr, 800, 420, "95 % menacées", life(t, 11.4, 14.0), size=28)
    photo(cr, 'cameleon', 540, 470, life(t, 14.0, 16.8, 0.3), 3)
    tag(cr, 540, 760, "mammifères, reptiles, amphibiens : presque tous endémiques", life(t, 14.4, 16.8), ic='1f98e', size=22)
    # baobabs
    photo(cr, 'baobab', 540, 450, life(t, 18.2, 24.2, 0.3), -3)
    a = life(t, 18.4, 24.2)
    if a > 0:
        tag(cr, 540, 740, "berceau des baobabs · ~21 millions d'années", a, ic='1f333', size=24)
        tag(cr, 540, 830, "6 des 8 espèces de baobab", life(t, 21.2, 24.2), size=28)
    a = life(t, 24.6, 28.0)
    if a > 0:
        u = ramp(t, 25.0, 1.4)
        arrow(cr, [(45.5, -20), (41, -19), (36, -17)], cam, u, a, GREEN)
        arrow(cr, [(49.5, -21), (62, -22), (74, -24)], cam, u, a, GREEN)
        x, y = geo2s(33.5, -12.5, cam); tag(cr, x, y, "Afrique", life(t, 25.6, 28.0), size=28)
        x, y = geo2s(73, -28.5, cam); tag(cr, x, y, "→ Australie", life(t, 25.6, 28.0), size=28, anchor='r')
        tag(cr, 540, 560, "graines portées par la mer ? (hypothèse)", life(t, 26.0, 28.0), size=24)
    # vanille
    photo(cr, 'vanille', 260, 520, life(t, 29.2, 34.8, 0.3), -4)
    tag(cr, 790, 400, "1er producteur", life(t, 32.0, 34.8), ic='1f33f', size=30)
    tag(cr, 790, 490, "mondial de vanille", life(t, 32.0, 34.8), size=28)
    # le plus fou
    a = life(t, 36.4, 39.6)
    if a > 0:
        tag(cr, 540, 470, "séparée de l'Inde depuis plus de 80 Ma", a, ic='23f3', size=26)
    a = life(t, 39.4, 48.8)
    if a > 0:
        x, y = geo2s(37.5, -12, cam); tag(cr, x, y, "Afrique", a, size=30)
        u = ramp(t, 42.6, 3.0)
        arrow(cr, [(40.8, -15.5), (42.5, -17.5), (43.8, -18.5)], cam, ramp(t, 42.4, 1.0), life(t, 42.4, 48.8), GREEN)
        lon = 40.6 + 3.0 * ease(u); lat = -15.3 - 3.0 * ease(u) + 0.15 * math.sin(t * 3)
        x, y = geo2s(lon, lat, cam)
        aa = life(t, 42.4, 48.8)
        draw_icon(cr, '1fab5', x, y + 10, 90, aa); draw_icon(cr, '1f334', x + 10, y - 40, 80, aa); draw_icon(cr, '1f412', x - 25, y - 25, 60, aa)
        tag(cr, 540, 470, "il y a 20 à 60 millions d'années", life(t, 45.4, 48.8), size=28)
        tag(cr, 540, 560, "aujourd'hui : courants vers le sud-ouest", life(t, 46.2, 48.8), size=24)
    # ctrl+z
    key(cr, kx, ky, "CTRL + Z", life(t, 48.8, 53.2, 0.25), pressed=life(t, 50.1, 50.5, 0.1))
    if t > 49.0:
        u = ease((t - 49.0) / 0.9)
        cursor(cr, 920 + (kx + 60 - 920) * u, 1560 + (ky + 10 - 1560) * u, ramp(t, 49.0, 0.2))
    a = ramp(t, 50.6, 0.3) * (1 - ramp(t, 52.0, 0.5))
    for p in MDG_BIG: dashed_outline(cr, p, cam, a, t, (0.3, 0.9, 0.4, 0.3))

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
