# NeuroneSat — Et si on supprimait Hawaï ? (matin 24/12/2026)
# Fenêtre Blue Marble 180°O-135°O, 0°-40°N, 60 px/° (latitude 20° : pas de correction en latitude).
import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
L0, B1 = -180, 40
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
ISL = json.load(open('hawaii.json'))

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG3 = (np.dstack([np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

# ---------- photos ----------
PHOTO_SPECS = {}  # Unsplash indisponible le 24/12/2026 au matin : icônes seules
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

T_CZ = 47.6   # appui CTRL + Z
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
        sx, _ = geo2s(-160.6 + u * 6.2, 20, cam)
        rx = np.clip((sx - np.arange(W, dtype=np.float32)) / 140.0 + 0.5, 0, 1)[None, :]
        al = (m * rx)[..., None]
        img = (a * (1 - al) + b * al).astype(np.uint8)
    elif f <= 0.001: img = warp(base, p, cam)
    elif f >= 0.999: img = warp(sea, p, cam)
    else: img = cv2.addWeighted(warp(base, p, cam), 1 - f, warp(sea, p, cam), f, 0)
    return cv2.multiply(img, VIG3, scale=1 / 255)

C0 = (-157.4, 19.9)
CAM = [
    (0.0, C0[0], C0[1], 140), (2.4, C0[0], C0[1], 146), (10.4, C0[0], C0[1], 150),
    (11.6, -155.5, 19.55, 250), (18.4, -155.5, 19.55, 260),
    (19.4, C0[0], C0[1], 148), (24.2, C0[0], C0[1], 150),
    (25.4, -155.5, 19.55, 250), (31.8, -155.5, 19.55, 258),
    (33.0, -155.4, 19.15, 250), (45.4, -155.4, 19.15, 262),
    (46.6, C0[0], C0[1], 140), (53.5, C0[0], C0[1], 146),
]
DUR = 53.5

CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.4, "*SUPPRIMER*|HAWAÏ"),
 (2.4, 4.6, "*~16 600 KM²*…"), (4.6, 7.0, "D'ÎLES *VOLCANIQUES*…|DISPARUS"),
 (7.0, 10.4, "ET *1 455 271*|HABITANTS À RELOGER"),
 (10.4, 11.4, "*PREMIER* PROBLÈME"), (11.4, 12.8, "L'OBSERVATOIRE|DU *MAUNA LOA*"),
 (12.8, 16.2, "LE *CO2* DE L'AIR|MESURÉ DEPUIS *1958*"),
 (16.2, 18.6, "LE PLUS LONG|RELEVÉ *DIRECT* DU MONDE"),
 (18.6, 19.6, "*DEUXIÈME* PROBLÈME"),
 (19.6, 22.0, "*PRÈS DE 90 %*|DES PLANTES INDIGÈNES"), (22.0, 24.4, "N'EXISTENT|*NULLE PART AILLEURS*"),
 (24.4, 25.4, "*TROISIÈME* PROBLÈME"), (25.4, 26.6, "LE *MAUNA KEA*"),
 (26.6, 29.0, "DEPUIS LE FOND|DE L'OCÉAN…"), (29.0, 32.0, "*10 211 M*…|PLUS QUE L'*EVEREST*"),
 (32.0, 33.0, "LE *PLUS FOU* ?"), (33.0, 36.6, "UN VOLCAN *SOUS-MARIN*|GRANDIT DÉJÀ"),
 (36.6, 40.2, "SON SOMMET :|*975 M* SOUS LA MER"), (40.2, 43.4, "IL PERCERAIT|D'ICI *200 000 ANS* ?"),
 (43.4, 45.7, "HAWAÏ|*REPOUSSERAIT* ?"),
 (45.7, 53.5, "BON… JE LA|*REMETS* ?"),
]

HNL = (-157.86, 21.31); HILO = (-155.09, 19.72)
MLO = (-155.576, 19.536); MKEA = (-155.468, 19.821)
KAMA = (-155.27, 18.92)   # Kamaʻehuakanaloa (USGS) : ≈ 30 km au sud-est de l'île d'Hawaï
PLANTS = [(-159.5, 22.07), (-157.97, 21.45), (-156.33, 20.8), (-155.6, 19.9), (-156.95, 21.13), (-155.3, 19.4)]
TY = 1240

def bars(cr, t, a):
    if a <= 0: return
    u = ease(ramp(t, 29.2, 1.0)); k = 0.046   # px par mètre
    X = [(150, 10211, "Mauna Kea", "base → sommet", 6000), (300, 8849, "Everest", "au-dessus de la mer", 0)]
    yb = 1140
    for x, h, nm, sb, under in X:
        hh = h * k * u
        rrect(cr, x - 45, yb - hh, 90, hh, 8); cr.set_source_rgba(0.2, 0.75, 0.35, 0.9 * a) if nm == "Mauna Kea" else cr.set_source_rgba(0.85, 0.85, 0.9, 0.85 * a); cr.fill()
        if under:
            uh = min(hh, under * k)
            cr.rectangle(x - 45, yb - uh, 90, uh); cr.set_source_rgba(0.1, 0.3, 0.75, 0.75 * a); cr.fill()
        tag(cr, x, yb - h * k - 40, "%s m" % format(h, ',').replace(',', ' '), a * ramp(t, 29.8, 0.3), size=22)
        tag(cr, x, yb + 32, nm, a, size=20)
    tag(cr, 150, yb - 6000 * k / 2, "sous la mer", a * ramp(t, 30.0, 0.3), size=16)

def overlay(cr, t, cam):
    a = life(t, 0.0, 2.7, 0.3)
    if a > 0:
        big_text(cr, 540, 290, parse("ET SI ON *SUPPRIMAIT*"), 66, a)
        big_text(cr, 540, 372, parse("*HAWAÏ* ?"), 66, a)
    a = life(t, 0.25, 2.9, 0.3)
    for p in ISL: dashed_outline(cr, p, cam, a, t, (0.95, 0.55, 0.2, 0.5))
    kx, ky = 540, 1250
    key(cr, kx, ky, "SUPPR", life(t, 0.6, 2.6, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.6:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1560 + (ky + 10 - 1560) * u, life(t, 0.9, 2.6, 0.2))
    ga = life(t, 3.0, 45.6, 0.5) * 0.45
    for p in ISL: dashed_outline(cr, p, cam, ga, t, None)
    # ampleur
    tag(cr, 540, TY, "≈ 16 600 km² de terres (État d'Hawaï)", life(t, 2.8, 7.0), ic='1f30b', size=28)
    tag(cr, 540, TY, "1 455 271 habitants (recensement 2020)", life(t, 7.1, 10.4), ic='1f465', size=28)
    for (lo, la), nm, t0, an in ((HNL, "Honolulu", 7.3, 'r'), (HILO, "Hilo", 7.6, 'l')):
        x, y = geo2s(lo, la, cam); pin(cr, x, y, life(t, t0, 10.4))
        tag(cr, x - 26 if an == 'r' else x + 26, y - 30, nm, life(t, t0 + 0.2, 10.4), size=24, anchor=an)
    # Mauna Loa
    a = life(t, 11.6, 18.6)
    if a > 0:
        x, y = geo2s(*MLO, cam); pin(cr, x, y, a)
        tag(cr, x - 30, y - 34, "observatoire du Mauna Loa", a, ic='1f52d', size=24, anchor='r')
        draw_icon(cr, '1f4c8', 820, 640 - 8 * math.sin(t * 3), 130, life(t, 12.9, 18.6))
    tag(cr, 540, TY, "CO2 mesuré depuis mars 1958 (NOAA)", life(t, 12.9, 16.2), ic='1f4c8', size=28)
    tag(cr, 540, TY, "le plus long relevé direct du CO2 de l'air", life(t, 16.3, 18.6), ic='1f30d', size=26)
    # plantes
    a = life(t, 19.6, 24.4)
    if a > 0:
        for i, (lo, la) in enumerate(PLANTS):
            x, y = geo2s(lo, la, cam)
            draw_icon(cr, '1f33a' if i % 2 == 0 else '1f33f', x, y - 6 * math.sin(t * 4 + i), 76, a * life(t, 19.7 + 0.12 * i, 24.4))
    tag(cr, 540, TY, "près de 90 % des ≈ 1 400 plantes indigènes (DLNR)", life(t, 19.8, 24.4), ic='1f33a', size=24)
    # Mauna Kea
    a = life(t, 25.5, 32.0)
    if a > 0:
        x, y = geo2s(*MKEA, cam); pin(cr, x, y, a)
        tag(cr, x + 30, y - 34, "Mauna Kea (4 205 m)", a, ic='1f3d4', size=24, anchor='l')
    bars(cr, t, life(t, 26.7, 32.0))
    tag(cr, 540, TY, "10 211 m de la base au sommet (USGS)", life(t, 26.8, 32.0), ic='1f3d4', size=28)
    # le plus fou : Kamaʻehuakanaloa
    a = life(t, 33.0, 45.6, 0.5)
    if a > 0:
        x, y = geo2s(*KAMA, cam)
        rr = 40 + 6 * math.sin(t * 2)
        cr.arc(x, y, rr, 0, 2 * math.pi); cr.set_source_rgba(0.3, 0.9, 0.95, 0.8 * a); cr.set_line_width(5); cr.set_dash([14, 10]); cr.stroke(); cr.set_dash([])
        draw_icon(cr, '1f30b', x, y - 6 * math.sin(t * 3), 70, a * life(t, 33.2, 45.6))
        tag(cr, x + 60, y + 70, "Kamaʻehuakanaloa", life(t, 33.3, 45.6), size=26, anchor='l')
        tag(cr, x + 60, y + 128, "volcan sous-marin (USGS)", life(t, 33.6, 45.6), size=20, anchor='l')
        draw_icon(cr, '2b07', x - 110, y + 10 * math.sin(t * 3), 80, life(t, 36.7, 40.2))
        xs, ys = geo2s(-155.5, 19.6, cam); tag(cr, xs, ys - 60, "île d'Hawaï (supprimée)", life(t, 33.0, 45.6), size=22)
    tag(cr, 540, TY, "≈ 30 km au sud-est de l'île d'Hawaï", life(t, 33.6, 36.6), ic='1f30b', size=26)
    tag(cr, 540, TY, "sommet à 975 m sous la mer (USGS)", life(t, 36.7, 40.2), ic='1f30a', size=28)
    tag(cr, 540, TY, "émergence : jusqu'à 200 000 ans ? (USGS)", life(t, 40.3, 43.4), ic='23f3', size=26)
    a = life(t, 43.5, 45.6)
    if a > 0:
        x, y = geo2s(*KAMA, cam); r = 40 + 50 * ease(ramp(t, 43.5, 1.6))
        cr.arc(x, y, r, 0, 2 * math.pi); cr.set_source_rgba(0.35, 0.8, 0.35, 0.35 * a); cr.fill()
        tag(cr, x, y - r - 40, "?", a, size=40)
    # ctrl+z
    key(cr, kx, ky, "CTRL + Z", life(t, 46.0, 53.7, 0.25), pressed=life(t, T_CZ - 0.1, T_CZ + 0.3, 0.1))
    if t > 46.2:
        u = ease((t - 46.2) / 0.9)
        cursor(cr, 920 + (kx + 60 - 920) * u, 1600 + (ky + 10 - 1600) * u, ramp(t, 46.2, 0.2))
    a = ramp(t, T_CZ + 0.5, 0.3) * (1 - ramp(t, 52.4, 0.5))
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
