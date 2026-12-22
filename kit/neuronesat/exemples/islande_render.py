# NeuroneSat — Et si on supprimait l'Islande ? (soir 22/12/2026)
# Carte corrigée en latitude : x = longitude × cos(65°) (voir prep.py), 142 px/° à pleine résolution.
import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
L0, B1 = -50, 84
K = math.cos(math.radians(65)); PF = 60 / K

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
ISL = json.load(open('islande.json'))

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG3 = (np.dstack([np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

# ---------- photos ----------
PHOTO_SPECS = {  # name: (w, h, credit)
    'glace': (560, 360, 'Sammy Schuckert'), 'macareux': (380, 500, 'Yanshu Lee'),
    'lave': (560, 340, 'Tetiana GRY'), 'vapeur': (560, 360, 'Yves Alarie'),
}
PHOTOS = {}
for n, (w, h, cred) in PHOTO_SPECS.items():
    im = cv2.imread('photos/%s.jpg' % n)
    ih, iw = im.shape[:2]
    sc = max(w / iw, h / ih)
    im = cv2.resize(im, (int(iw * sc + 1), int(ih * sc + 1)), interpolation=cv2.INTER_AREA)
    oy = (im.shape[0] - h) // 2; ox = (im.shape[1] - w) // 2
    if n == 'macareux': oy = int((im.shape[0] - h) * 0.40)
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

T_CZ = 50.0   # appui CTRL + Z
def state(t):
    if t < 2.0: return 0.0
    if t < 2.9: return ('sweep', (t - 2.0) / 0.9)
    if t < 44.8: return 1.0
    if t < 45.8: return 1 - 0.35 * ease((t - 44.8) / 1.0)
    if t < 48.0: return 0.65
    if t < 48.6: return 0.65 + 0.35 * ease((t - 48.0) / 0.6)
    if t < T_CZ + 0.3: return 1.0
    if t < T_CZ + 0.6: return 1 - ease((t - T_CZ - 0.3) / 0.3)
    return 0.0

MASKS = {}
def map_frame(t, cam):
    z = cam[2]
    p = PF if z > 100 else (PF / 2 if z > 48 else PF / 4)
    base, sea = LEV[p]
    f = state(t)
    if isinstance(f, tuple):
        u = f[1]
        a = warp(base, p, cam); b = warp(sea, p, cam)
        if p not in MASKS: MASKS[p] = MASK if p == PF else cv2.resize(MASK, (base.shape[1], base.shape[0]), interpolation=cv2.INTER_AREA)
        m = warp(MASKS[p], p, cam).astype(np.float32) / 255
        sx, _ = geo2s(-24.8 + u * 12.0, 65, cam)
        rx = np.clip((sx - np.arange(W, dtype=np.float32)) / 140.0 + 0.5, 0, 1)[None, :]
        al = (m * rx)[..., None]
        img = (a * (1 - al) + b * al).astype(np.uint8)
    elif f <= 0.001: img = warp(base, p, cam)
    elif f >= 0.999: img = warp(sea, p, cam)
    else: img = cv2.addWeighted(warp(base, p, cam), 1 - f, warp(sea, p, cam), f, 0)
    return cv2.multiply(img, VIG3, scale=1 / 255)

CAM = [
    (0.0, -19, 65.2, 150), (2.6, -19, 65.3, 165), (7.0, -19, 65.4, 172),
    (7.8, -19.3, 65.75, 165), (17.6, -19.3, 65.75, 168),
    (18.6, -19, 64.0, 62), (29.0, -19, 64.0, 66),
    (29.8, -19, 65.3, 172), (36.2, -19, 65.3, 176),
    (37.2, -20.4, 63.9, 330), (43.8, -20.4, 63.9, 345),
    (44.8, -19, 65.2, 160), (48.6, -19, 65.2, 165),
    (49.2, -19, 65.3, 165), (53.5, -19, 65.3, 168),
]
DUR = 53.5

CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.7, "*SUPPRIMER* L'ISLANDE"),
 (2.7, 4.9, "*103 000 KM²*|DE GLACE ET DE LAVE…"), (4.9, 7.2, "ET *393 000 HABITANTS*|À RELOGER"),
 (7.2, 8.6, "*PREMIER* PROBLÈME"), (8.6, 11.4, "LES *MACAREUX*…"),
 (11.4, 14.6, "AU MOINS *40 %* DE CEUX|DU MONDE NICHENT ICI"), (14.6, 18.0, "ILS PERDENT|*LEURS FALAISES*"),
 (18.0, 19.4, "*DEUXIÈME* PROBLÈME"), (19.4, 22.6, "L'ISLANDE EST POSÉE|SUR UNE *FRACTURE*"),
 (22.6, 25.8, "DEUX PLAQUES S'Y ÉCARTENT|DE *~2 CM PAR AN*"), (25.8, 29.4, "SANS L'ÎLE, LES VOLCANS|CONTINUENT *SOUS LA MER*"),
 (29.4, 30.8, "*TROISIÈME* PROBLÈME"), (30.8, 33.6, "*90 %* DU CHAUFFAGE|DES MAISONS…"),
 (33.6, 36.4, "VENAIT DE LA *CHALEUR*|DU SOUS-SOL"),
 (36.4, 37.8, "LE *PLUS FOU* ?"), (37.8, 40.8, "EN *1963*, UNE ÎLE|EST SORTIE DE LA MER"),
 (40.8, 44.0, "*SURTSEY*, À 32 KM|DE LA CÔTE"), (44.0, 48.6, "ALORS L'ISLANDE|POURRAIT *REPOUSSER* ?"),
 (48.6, 53.5, "BON… JE LA|*REMETS* ?"),
]

RIDGE = [(-33, 55), (-28, 59.5), (-24.5, 62.3), (-22.7, 63.8), (-21, 64.2), (-18.6, 64.6), (-16.9, 65.6),
         (-17.8, 66.6), (-17.5, 68.5), (-14, 70.4), (-8, 71.4), (-2, 72.8)]
REYK = (-21.94, 64.15); LATR = (-24.53, 65.50); SURT = (-20.60, 63.30)

def ridge(cr, cam, prog, a, t):
    if a <= 0 or prog <= 0: return
    sp = [geo2s(*p, cam) for p in RIDGE]
    n = max(2, int(len(sp) * prog + 1)); pts = sp[:n]
    cr.save(); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    for lw, c, dash in ((14, (0.05, 0.02, 0.0, 0.6 * a), None), (7, (1.0, 0.35, 0.15, a), [22, 12])):
        cr.set_source_rgba(*c); cr.set_line_width(lw)
        if dash: cr.set_dash(dash, -t * 30)
        cr.move_to(*pts[0])
        for q in pts[1:]: cr.line_to(*q)
        cr.stroke()
    cr.restore()

def overlay(cr, t, cam):
    a = life(t, 0.0, 2.7, 0.3)
    if a > 0:
        big_text(cr, 540, 300, parse("ET SI ON *SUPPRIMAIT*"), 66, a)
        big_text(cr, 540, 382, parse("*L'ISLANDE* ?"), 66, a)
    a = life(t, 0.25, 2.9, 0.3)
    for p in ISL: dashed_outline(cr, p, cam, a, t, (0.95, 0.55, 0.2, 0.5))
    kx, ky = 540, 1130
    key(cr, kx, ky, "SUPPR", life(t, 0.6, 2.6, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.6:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1500 + (ky + 10 - 1500) * u, life(t, 0.9, 2.6, 0.2))
    # fantôme de l'île
    ga = life(t, 3.0, 48.8, 0.5) * 0.45
    for p in ISL: dashed_outline(cr, p, cam, ga, t, None)
    # ampleur
    photo(cr, 'glace', 540, 430, life(t, 2.8, 7.2, 0.3), -2.5)
    tag(cr, 540, 720, "103 000 km² · glaciers et volcans", life(t, 3.0, 4.9), ic='1f3d4', size=28)
    tag(cr, 540, 720, "393 000 habitants (sept. 2025)", life(t, 4.9, 7.2), ic='1f465', size=30)
    x, y = geo2s(*REYK, cam); pin(cr, x, y, life(t, 5.0, 7.2)); tag(cr, x + 26, y - 30, "Reykjavik", life(t, 5.2, 7.2), size=24, anchor='l')
    # macareux
    photo(cr, 'macareux', 250, 420, life(t, 8.4, 18.0, 0.3), -4)
    tag(cr, 790, 300, "≥ 40 % des macareux", life(t, 11.4, 18.0), ic='1f426', size=28)
    tag(cr, 790, 390, "de l'Atlantique nichent ici", life(t, 11.6, 18.0), size=24)
    x, y = geo2s(*LATR, cam)
    pin(cr, x, y, life(t, 9.0, 18.0)); tag(cr, x - 10, y + 50, "falaises de Látrabjarg", life(t, 9.3, 18.0), size=22, anchor='l')
    cross(cr, x, y - 34, ramp(t, 15.0, 0.6) * (1 - ramp(t, 17.7, 0.3)))
    a = life(t, 15.2, 18.0)
    if a > 0:
        for i, (dx, dy) in enumerate(((60, -40), (120, 10), (40, 70))):
            u = ramp(t, 15.2 + i * 0.25, 2.2)
            draw_icon(cr, '1f426', x + 40 + dx + 260 * u, y + dy - 140 * u, 64, a * (1 - 0.6 * u))
    # dorsale
    ridge(cr, cam, ramp(t, 19.4, 2.2), life(t, 19.2, 29.6), t)
    a = life(t, 19.8, 29.4)
    if a > 0:
        x, y = geo2s(-31, 67.6, cam); tag(cr, x, y, "Plaque nord-américaine", a, size=24)
        x, y = geo2s(-6.5, 61.5, cam); tag(cr, x, y, "Plaque eurasienne", a, size=24)
        x, y = geo2s(-26, 60.5, cam); tag(cr, x + 10, y, "dorsale médio-atlantique", life(t, 20.4, 29.4), size=22, anchor='l')
    a = life(t, 22.6, 29.4)
    if a > 0:
        u = ramp(t, 22.8, 1.2)
        arrow(cr, [(-20.5, 66.0), (-25, 66.0), (-30, 66.0)], cam, u, a, GREEN)
        arrow(cr, [(-16.5, 63.6), (-12, 63.6), (-7, 63.6)], cam, u, a, GREEN)
        tag(cr, 540, 420, "~2 cm par an", life(t, 23.0, 25.8), ic='23f3', size=32)
    photo(cr, 'lave', 540, 430, life(t, 25.8, 29.4, 0.3), 2.5)
    a = life(t, 26.4, 29.4)
    if a > 0:
        for i, (lo, la) in enumerate(((-28, 59.5), (-24.5, 62.3), (-21, 64.2))):
            x, y = geo2s(lo, la, cam); draw_icon(cr, '1f30b', x, y - 10 - 6 * math.sin(t * 4 + i), 60, a * life(t, 26.4 + i * 0.2, 29.4))
    # géothermie
    photo(cr, 'vapeur', 540, 430, life(t, 30.6, 36.4, 0.3), -2.5)
    tag(cr, 540, 720, "≈ 90 % du chauffage des maisons", life(t, 31.0, 36.4), ic='2668', size=28)
    tag(cr, 540, 810, "géothermie · chiffre 2020", life(t, 31.6, 36.4), size=22)
    a = life(t, 33.8, 36.4)
    if a > 0:
        for i, (lo, la) in enumerate(((-21.9, 64.15), (-18.1, 65.68), (-14.4, 65.26))):
            x, y = geo2s(lo, la, cam); draw_icon(cr, '1f3e0', x, y, 58, a); draw_icon(cr, '2668', x + 34, y - 30, 40, a)
    # le plus fou : Surtsey
    a = life(t, 37.8, 44.0)
    if a > 0:
        x, y = geo2s(*SURT, cam)
        g = ramp(t, 38.2, 1.6)
        draw_icon(cr, '1f30b', x, y - 20 - 40 * g, 40 + 80 * g, a)
        tag(cr, x, y + 70, "Surtsey · éruptions 1963-1967", life(t, 38.6, 44.0), size=24)
        x2, y2 = geo2s(-20.27, 63.43, cam)
        tag(cr, 540, 460, "32 km de la côte sud", life(t, 40.8, 44.0), ic='1f4cd', size=28)
        tag(cr, 540, 550, "Patrimoine mondial UNESCO", life(t, 41.4, 44.0), size=24)
    a = life(t, 44.4, 48.6)
    if a > 0:
        for p in ISL: dashed_outline(cr, p, cam, a * (0.7 + 0.3 * math.sin(t * 5)), t, None)
        x, y = geo2s(*SURT, cam); draw_icon(cr, '1f30b', x, y - 20, 70, a)
        tag(cr, 540, 420, "dans des millions d'années ? (hypothèse)", life(t, 45.0, 48.6), ic='23f3', size=24)
    # ctrl+z
    key(cr, kx, ky, "CTRL + Z", life(t, 48.8, 53.7, 0.25), pressed=life(t, T_CZ - 0.1, T_CZ + 0.3, 0.1))
    if t > 49.0:
        u = ease((t - 49.0) / 0.9)
        cursor(cr, 920 + (kx + 60 - 920) * u, 1560 + (ky + 10 - 1560) * u, ramp(t, 49.0, 0.2))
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
