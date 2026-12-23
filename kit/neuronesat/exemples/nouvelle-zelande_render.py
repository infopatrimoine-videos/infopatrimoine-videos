# NeuroneSat — Et si on supprimait la Nouvelle-Zélande ? (matin 23/12/2026)
# Carte corrigée en latitude : x = longitude × cos(41°) (voir prep.py), 79,5 px/° ; fenêtre 150°E-195°E (antiméridien recollé).
import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
L0, B1 = 150, -14
K = math.cos(math.radians(41)); PF = 60 / K

exec(open('helpers.py').read())
from voix import tmap, duree   # la voix commande le tempo (sans tempo.json : durée nominale)

def geo2s(lon, lat, cam):
    clon, clat, z = cam
    return 540 + (lon - clon) * K * z, 960 - (lat - clat) * z

def grade(im):
    b, g, r = [c.astype(np.int16) for c in cv2.split(im)]
    water = np.clip((b - r - 15) * 6, 0, 255).astype(np.uint8)
    water = cv2.GaussianBlur(water, (0, 0), 2)[..., None].astype(np.uint16)
    dark = im.astype(np.uint16)
    dark = np.dstack([dark[..., 0] * 62 // 100, dark[..., 1] * 66 // 100, dark[..., 2] * 45 // 100])
    return ((im.astype(np.uint16) * (255 - water) + dark * water) // 255).astype(np.uint8)

LEV = {}
for p, suf in ((PF, ''), (PF / 2, '_h'), (PF / 4, '_q')):
    LEV[p] = tuple(grade(cv2.imread('%s%s.png' % (n, suf))) for n in ('base', 'sea'))
MASK = cv2.imread('mask.png', 0)
ISL = json.load(open('nz.json'))

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG3 = (np.dstack([np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

# ---------- photos ----------
PHOTO_SPECS = {  # name: (w, h, credit)
    'fjord': (440, 300, 'Sébastien Goldberg'), 'kiwi': (440, 300, 'Smithsonian'),
    'moutons': (440, 290, 'Andrea Lightfoot'),
}
PHOTOS = {}
for n, (w, h, cred) in PHOTO_SPECS.items():
    im = cv2.imread('photos/%s.jpg' % n)
    ih, iw = im.shape[:2]
    sc = max(w / iw, h / ih)
    im = cv2.resize(im, (int(iw * sc + 1), int(ih * sc + 1)), interpolation=cv2.INTER_AREA)
    oy = (im.shape[0] - h) // 2; ox = (im.shape[1] - w) // 2
    pass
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
    M = np.float32([[s, 0, 540 + (L0 - clon) * K * z], [0, s, 960 - (B1 - clat) * z]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(40, 22, 8))

T_CZ = 45.6   # appui CTRL + Z
def state(t):
    if t < 2.0: return 0.0
    if t < 2.9: return ('sweep', (t - 2.0) / 0.9)
    if t < T_CZ + 0.3: return 1.0
    if t < T_CZ + 0.6: return 1 - ease((t - T_CZ - 0.3) / 0.3)
    return 0.0

MASKS = {}
def map_frame(t, cam):
    z = cam[2]
    p = PF if z > 70 else (PF / 2 if z > 36 else PF / 4)
    base, sea = LEV[p]
    f = state(t)
    if isinstance(f, tuple):
        u = f[1]
        a = warp(base, p, cam); b = warp(sea, p, cam)
        if p not in MASKS: MASKS[p] = MASK if p == PF else cv2.resize(MASK, (base.shape[1], base.shape[0]), interpolation=cv2.INTER_AREA)
        m = warp(MASKS[p], p, cam).astype(np.float32) / 255
        sx, _ = geo2s(166.0 + u * 13.5, -41, cam)
        rx = np.clip((sx - np.arange(W, dtype=np.float32)) / 140.0 + 0.5, 0, 1)[None, :]
        al = (m * rx)[..., None]
        img = (a * (1 - al) + b * al).astype(np.uint8)
    elif f <= 0.001: img = warp(base, p, cam)
    elif f >= 0.999: img = warp(sea, p, cam)
    else: img = cv2.addWeighted(warp(base, p, cam), 1 - f, warp(sea, p, cam), f, 0)
    return cv2.multiply(img, VIG3, scale=1 / 255)

CAM = [
    (0.0, 173.0, -41.0, 104), (2.4, 173.0, -41.0, 108), (11.0, 173.0, -41.0, 112),
    (28.9, 173.2, -41.0, 116), (30.4, 172.0, -36.2, 48), (42.6, 172.0, -36.2, 50),
    (43.9, 173.0, -41.0, 106), (51.5, 173.0, -41.0, 110),
]
DUR = 51.5

CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.4, "*SUPPRIMER* LA|NOUVELLE-ZÉLANDE"),
 (2.4, 5.0, "*~268 000 KM²*…"), (5.0, 7.8, "DE MONTAGNES ET|DE *FJORDS*… DISPARUS"),
 (7.8, 10.7, "ET *5,3 MILLIONS*|D'HABITANTS À RELOGER"),
 (10.7, 11.9, "*PREMIER* PROBLÈME"), (11.9, 13.0, "LE *KIWI*…"),
 (13.0, 16.1, "IL *NE VOLE PAS*|ET NE VIT *QU'ICI*"),
 (16.1, 18.0, "AVANT LES HUMAINS…"), (18.0, 20.5, "SEULS MAMMIFÈRES TERRESTRES :|DES *CHAUVES-SOURIS*"),
 (20.5, 21.6, "*DEUXIÈME* PROBLÈME"), (21.6, 24.3, "LES MOUTONS :|*23,6 MILLIONS*"),
 (24.3, 26.9, "*~4,5 MOUTONS*|PAR HABITANT"), (26.9, 28.9, "IL FAUT LEUR|TROUVER DES *PRÉS*"),
 (28.9, 29.8, "LE *PLUS FOU* ?"), (29.8, 31.5, "LA NOUVELLE-ZÉLANDE…"),
 (31.5, 32.8, "LE SOMMET D'UN|*CONTINENT CACHÉ*"), (32.8, 34.0, "*ZEALANDIA*"),
 (34.0, 36.7, "*4,9 MILLIONS* DE KM²…"), (36.7, 39.4, "DÉJÀ *94 %*|SOUS LA MER"),
 (39.4, 43.7, "IL NE RESTERAIT PRESQUE|QUE LA *NOUVELLE-CALÉDONIE* ?"),
 (43.7, 51.5, "BON… JE LA|*REMETS* ?"),
]

# Zealandia : contour APPROXIMATIF (dessiné à la main d'après les cartes GNS Science)
ZEAL = [(158.5, -26), (161.5, -21.5), (163.0, -18.8), (166.5, -20.2), (167.5, -23.0), (170.5, -28.5), (173.5, -33.0),
        (176.0, -35.5), (179.0, -37.5), (179.5, -41.0), (183.5, -42.6), (184.5, -44.4), (181.0, -45.4), (176.5, -46.3),
        (175.0, -49.5), (173.0, -52.5), (169.0, -53.8), (165.5, -51.5), (165.8, -48.0), (166.0, -46.2), (163.5, -43.0),
        (160.5, -38.5), (158.0, -33.0), (157.5, -29.0)]
WELL = (174.78, -41.29); AUCK = (174.76, -36.85); NCAL = (165.6, -21.3)
SHEEP = [(175.4, -39.3), (176.3, -38.4), (174.6, -40.0), (175.9, -40.6), (173.6, -36.0), (171.6, -42.2), (170.6, -42.8), (173.0, -41.7), (177.2, -38.9)]

def overlay(cr, t, cam):
    a = life(t, 0.0, 2.7, 0.3)
    if a > 0:
        big_text(cr, 540, 290, parse("ET SI ON *SUPPRIMAIT*"), 66, a)
        big_text(cr, 540, 372, parse("*LA NOUVELLE-ZÉLANDE* ?"), 62, a)
    a = life(t, 0.25, 2.9, 0.3)
    for p in ISL: dashed_outline(cr, p, cam, a, t, (0.95, 0.55, 0.2, 0.5))
    kx, ky = 540, 1130
    key(cr, kx, ky, "SUPPR", life(t, 0.6, 2.6, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.6:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1500 + (ky + 10 - 1500) * u, life(t, 0.9, 2.6, 0.2))
    ga = life(t, 3.0, 29.6, 0.5) * 0.45 + life(t, 43.8, 45.9, 0.4) * 0.45
    for p in ISL: dashed_outline(cr, p, cam, ga, t, None)
    # ampleur
    photo(cr, 'fjord', 300, 520, life(t, 2.6, 7.8, 0.3), -3)
    tag(cr, 800, 1180, "≈ 268 000 km²", life(t, 2.8, 7.8), ic='1f3d4', size=30)
    tag(cr, 300, 760, "Milford Sound", life(t, 3.2, 7.8), size=22)
    tag(cr, 540, 1180, "5,3 millions d'habitants (sept. 2025)", life(t, 7.9, 10.7), ic='1f465', size=28)
    for (lo, la), nm, t0 in ((AUCK, "Auckland", 8.1), (WELL, "Wellington", 8.4)):
        x, y = geo2s(lo, la, cam); pin(cr, x, y, life(t, t0, 10.7)); tag(cr, x - 26, y - 30, nm, life(t, t0 + 0.2, 10.7), size=24, anchor='r')
    # kiwi
    photo(cr, 'kiwi', 300, 520, life(t, 11.8, 16.1, 0.3), -3.5)
    tag(cr, 540, 1180, "le kiwi ne vole pas · endémique", life(t, 13.0, 16.1), ic='1f426', size=28)
    # chauves-souris
    a = life(t, 16.2, 20.5)
    if a > 0:
        for i, (lo, la) in enumerate(((175.5, -38.8), (172.5, -42.0), (170.4, -43.2))):
            x, y = geo2s(lo, la, cam); draw_icon(cr, '1f987', x, y - 8 * math.sin(t * 5 + i), 84, a * life(t, 16.4 + i * 0.25, 20.5))
        tag(cr, 540, 300, "seuls mammifères terrestres natifs", life(t, 18.0, 20.5), ic='1f987', size=28)
        tag(cr, 540, 390, "des chauves-souris (DOC)", life(t, 18.3, 20.5), size=24)
    # moutons
    photo(cr, 'moutons', 300, 520, life(t, 21.5, 28.9, 0.3), 3)
    tag(cr, 540, 1180, "23,6 millions de moutons (juin 2024)", life(t, 21.8, 24.3), ic='1f411', size=28)
    tag(cr, 540, 1180, "≈ 4,5 moutons par habitant", life(t, 24.3, 28.9), ic='1f411', size=30)
    a = life(t, 22.2, 28.9)
    if a > 0:
        for i, (lo, la) in enumerate(SHEEP):
            x, y = geo2s(lo, la, cam); u = ramp(t, 26.9 + 0.08 * i, 2.0)
            draw_icon(cr, '1f411', x + 40 * u * math.sin(i), y + 6 * math.sin(t * 3 + i) + 30 * u, 62, a * life(t, 22.2 + 0.12 * i, 28.9) * (1 - 0.5 * u))
    # le plus fou : Zealandia
    a = life(t, 31.0, 43.6, 0.5)
    if a > 0:
        dashed_outline(cr, ZEAL + [ZEAL[0]], cam, a, t, (0.3, 0.9, 0.95, 0.22 * ramp(t, 32.6, 0.8)))
        x, y = geo2s(166.5, -33.5, cam); tag(cr, x, y, "ZEALANDIA", life(t, 32.7, 43.6), size=34)
        tag(cr, 540, 1180, "contour approximatif", life(t, 32.9, 34.0), size=22)
        tag(cr, 540, 1180, "4,9 millions de km²", life(t, 34.0, 36.7), ic='1f5fa', size=30)
        tag(cr, 540, 1180, "94 % sous la mer (GSA Today, 2017)", life(t, 36.7, 39.4), ic='1f30a', size=26)
        for p in ISL: dashed_outline(cr, p, cam, a * 0.5, t, None)
        x, y = geo2s(*NCAL, cam); pin(cr, x, y, life(t, 39.4, 43.6))
        tag(cr, x + 30, y + 40, "Nouvelle-Calédonie", life(t, 39.6, 43.6), size=26, anchor='l')
        tag(cr, 540, 1180, "hypothèse : il ne resterait que des îlots ?", life(t, 40.0, 43.6), size=24)
    # ctrl+z
    key(cr, kx, ky, "CTRL + Z", life(t, 44.0, 51.7, 0.25), pressed=life(t, T_CZ - 0.1, T_CZ + 0.3, 0.1))
    if t > 44.2:
        u = ease((t - 44.2) / 0.9)
        cursor(cr, 920 + (kx + 60 - 920) * u, 1560 + (ky + 10 - 1560) * u, ramp(t, 44.2, 0.2))
    a = ramp(t, T_CZ + 0.5, 0.3) * (1 - ramp(t, 50.0, 0.5))
    for p in ISL: dashed_outline(cr, p, cam, a, t, (0.3, 0.9, 0.4, 0.3))

def render(t):
    t = tmap(t)          # t = temps de la vidéo -> temps nominal des scènes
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
        T = duree(DUR); t0, t1 = (0, T / 2) if sys.argv[2] == '0' else (T / 2, T); outf = sys.argv[3]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', outf], stdin=subprocess.PIPE)
        for n in range(round(t0 * FPS), round(t1 * FPS)):
            p.stdin.write(render(n / FPS).tobytes())
        p.stdin.close(); sys.exit(p.wait())
