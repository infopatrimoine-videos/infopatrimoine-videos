# NeuroneSat — Et si on supprimait le Sri Lanka ? (soir 23/12/2026)
# Fenêtre Blue Marble 50°E-105°E, 25°S-32°N, 60 px/° (près de l'équateur : pas de correction en latitude).
import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
L0, B1 = 50, 32
K = 1.0; PF = 60.0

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
ISL = json.load(open('srilanka.json'))

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG3 = (np.dstack([np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

# ---------- photos ----------
PHOTO_SPECS = {  # name: (w, h, credit)
    'plage': (380, 420, 'Oliver Sjöström'), 'the': (440, 300, 'Jerry Kavan'),
    'cannelle': (440, 300, 'Marta Matyszczyk'), 'elephant': (440, 290, 'Tom Paisley'),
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
    p = PF if z > 70 else (PF / 2 if z > 32 else PF / 4)
    base, sea = LEV[p]
    f = state(t)
    if isinstance(f, tuple):
        u = f[1]
        a = warp(base, p, cam); b = warp(sea, p, cam)
        if p not in MASKS: MASKS[p] = MASK if p == PF else cv2.resize(MASK, (base.shape[1], base.shape[0]), interpolation=cv2.INTER_AREA)
        m = warp(MASKS[p], p, cam).astype(np.float32) / 255
        sx, _ = geo2s(79.4 + u * 2.6, 8, cam)
        rx = np.clip((sx - np.arange(W, dtype=np.float32)) / 140.0 + 0.5, 0, 1)[None, :]
        al = (m * rx)[..., None]
        img = (a * (1 - al) + b * al).astype(np.uint8)
    elif f <= 0.001: img = warp(base, p, cam)
    elif f >= 0.999: img = warp(sea, p, cam)
    else: img = cv2.addWeighted(warp(base, p, cam), 1 - f, warp(sea, p, cam), f, 0)
    return cv2.multiply(img, VIG3, scale=1 / 255)

CAM = [
    (0.0, 80.7, 7.4, 118), (2.4, 80.7, 7.6, 122), (10.6, 80.7, 7.6, 126),
    (31.0, 80.7, 7.6, 128), (32.6, 75.5, 4.0, 34), (43.0, 75.5, 4.0, 36),
    (44.3, 80.7, 7.4, 118), (51.5, 80.7, 7.4, 122),
]
DUR = 51.5

CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.4, "*SUPPRIMER*|LE SRI LANKA"),
 (2.4, 5.0, "*~65 600 KM²*…"), (5.0, 7.6, "DE PLAGES ET DE|*MONTAGNES*… DISPARUS"),
 (7.6, 10.6, "ET *21,8 MILLIONS*|D'HABITANTS À RELOGER"),
 (10.6, 11.6, "*PREMIER* PROBLÈME"), (11.6, 12.8, "LE *THÉ DE CEYLAN*"),
 (12.8, 16.4, "*262 MILLIONS* DE KILOS|DE THÉ EN 2024"),
 (16.4, 18.4, "*4E EXPORTATEUR*|DU MONDE…"), (18.4, 20.0, "IL FAUDRA CHANGER|D'*INFUSION*"),
 (20.0, 21.0, "*DEUXIÈME* PROBLÈME"), (21.0, 22.2, "LA *VRAIE CANNELLE*"),
 (22.2, 26.0, "*+ DE 85 %*|DU MARCHÉ MONDIAL"),
 (26.0, 27.0, "*TROISIÈME* PROBLÈME"), (27.0, 29.2, "AU MOINS *7 451*|ÉLÉPHANTS SAUVAGES…"),
 (29.2, 31.0, "… À *DÉMÉNAGER*"),
 (31.0, 31.9, "LE *PLUS FOU* ?"), (31.9, 34.0, "L'OCÉAN A|UN *TROU*"),
 (34.0, 36.6, "*+ DE 3 MILLIONS*|DE KM²…"), (36.6, 39.6, "LA MER JUSQU'À|*106 M* PLUS BASSE"),
 (39.6, 41.8, "GRAVITÉ PLUS *FAIBLE*…"), (41.8, 43.7, "MANTEAU *MOINS DENSE*|EN DESSOUS"),
 (43.7, 51.5, "BON… JE LE|*REMETS* ?"),
]

COLOMBO = (79.86, 6.93); KANDY = (80.63, 7.29)
TEA = [(80.78, 6.95), (80.95, 6.85), (80.6, 7.05), (80.45, 6.6), (81.05, 7.1), (80.7, 6.75)]
ELEPH = [(80.85, 8.03), (81.3, 6.45), (80.0, 8.45), (81.5, 7.7), (80.55, 8.35)]
IOGL = (73.0, 2.0)   # minimum du géoïde : ≈ 1 200 km au sud-ouest de la pointe de l'Inde (Scientific American, 2023)

def ellipse_pts(c, rx, ry, n=64):
    return [(c[0] + rx * math.cos(2 * math.pi * i / n), c[1] + ry * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
IOGL_E = ellipse_pts(IOGL, 9.5, 8.0)

def overlay(cr, t, cam):
    a = life(t, 0.0, 2.7, 0.3)
    if a > 0:
        big_text(cr, 540, 290, parse("ET SI ON *SUPPRIMAIT*"), 66, a)
        big_text(cr, 540, 372, parse("*LE SRI LANKA* ?"), 66, a)
    a = life(t, 0.25, 2.9, 0.3)
    for p in ISL: dashed_outline(cr, p, cam, a, t, (0.95, 0.55, 0.2, 0.5))
    kx, ky = 540, 1130
    key(cr, kx, ky, "SUPPR", life(t, 0.6, 2.6, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.6:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1500 + (ky + 10 - 1500) * u, life(t, 0.9, 2.6, 0.2))
    ga = life(t, 3.0, 31.6, 0.5) * 0.45 + life(t, 44.0, 45.9, 0.4) * 0.45
    for p in ISL: dashed_outline(cr, p, cam, ga, t, None)
    # ampleur
    photo(cr, 'plage', 290, 560, life(t, 2.6, 7.6, 0.3), -3)
    tag(cr, 790, 1180, "≈ 65 600 km²", life(t, 2.8, 7.6), ic='1f3dd', size=30)
    tag(cr, 540, 1180, "21,8 millions d'habitants (recensement 2024)", life(t, 7.7, 10.6), ic='1f465', size=26)
    for (lo, la), nm, t0 in ((COLOMBO, "Colombo", 7.9), (KANDY, "Kandy", 8.2)):
        x, y = geo2s(lo, la, cam); pin(cr, x, y, life(t, t0, 10.6))
        tag(cr, x - 26 if nm == "Colombo" else x + 26, y - 30, nm, life(t, t0 + 0.2, 10.6), size=24, anchor='r' if nm == "Colombo" else 'l')
    # thé
    photo(cr, 'the', 300, 540, life(t, 11.5, 20.0, 0.3), -3.5)
    a = life(t, 11.8, 20.0)
    if a > 0:
        for i, (lo, la) in enumerate(TEA):
            x, y = geo2s(lo, la, cam); draw_icon(cr, '1f375', x, y - 6 * math.sin(t * 4 + i), 70, a * life(t, 11.9 + 0.12 * i, 20.0))
    tag(cr, 540, 1180, "262 millions de kg de thé (2024)", life(t, 12.9, 16.4), ic='1f375', size=28)
    tag(cr, 540, 1180, "4e exportateur mondial de thé (2024)", life(t, 16.5, 20.0), ic='1f6a2', size=28)
    # cannelle
    photo(cr, 'cannelle', 300, 540, life(t, 20.9, 26.0, 0.3), 3)
    tag(cr, 540, 1180, "« vraie » cannelle de Ceylan", life(t, 21.1, 22.2), ic='1f33f', size=28)
    tag(cr, 540, 1180, "+ de 85 % du marché mondial (EDB Sri Lanka)", life(t, 22.3, 26.0), ic='1f33f', size=24)
    # éléphants
    photo(cr, 'elephant', 300, 540, life(t, 26.9, 31.0, 0.3), -2.5)
    a = life(t, 27.1, 31.0)
    if a > 0:
        for i, (lo, la) in enumerate(ELEPH):
            x, y = geo2s(lo, la, cam); u = ramp(t, 29.2 + 0.1 * i, 1.6)
            draw_icon(cr, '1f418', x - 260 * u, y + 4 * math.sin(t * 3 + i), 80, a * life(t, 27.2 + 0.15 * i, 31.0) * (1 - 0.6 * u))
    tag(cr, 540, 1180, "au moins 7 451 éléphants sauvages (recensement 2024)", life(t, 27.3, 31.0), ic='1f418', size=24)
    # le plus fou : le « trou » du géoïde
    a = life(t, 32.4, 43.6, 0.5)
    if a > 0:
        dashed_outline(cr, IOGL_E, cam, a, t, (0.3, 0.9, 0.95, 0.20 * ramp(t, 33.6, 0.8)))
        x, y = geo2s(*IOGL, cam)
        draw_icon(cr, '2b07', x, y - 10 + 10 * math.sin(t * 3), 110, a * life(t, 33.0, 43.6))
        tag(cr, x, y - 115, "le « trou » de l'océan Indien", life(t, 33.2, 43.6), size=26)
        tag(cr, x, y + 95, "contour approximatif", life(t, 33.4, 43.6), size=20)
        tag(cr, 540, 330, "+ de 3 millions de km²", life(t, 34.0, 36.6), ic='1f30d', size=30)
        tag(cr, 540, 330, "jusqu'à −106 m sous la normale (IISc, 2023)", life(t, 36.6, 39.6), ic='1f30a', size=24)
        tag(cr, 540, 330, "gravité plus faible", life(t, 39.6, 41.8), ic='1f9f2', size=30)
        tag(cr, 540, 330, "manteau moins dense (Geophys. Res. Lett.)", life(t, 41.8, 43.6), size=24)
        for p in ISL: dashed_outline(cr, p, cam, a * 0.6, t, None)
        xs, ys = geo2s(80.7, 7.6, cam); tag(cr, xs + 30, ys - 95, "Sri Lanka (supprimé)", life(t, 33.0, 43.6), size=22, anchor="l")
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
