# NeuroneSat — Et si on supprimait la Grande-Bretagne ? (soir 01/01/2027)
# Carte corrigée en latitude : x = longitude × cos(54,5°) (voir prep.py). Sans photos (connecteur Unsplash absent).
import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
L0, B1 = -22, 71
K = math.cos(math.radians(54.5)); PF = 60 / K

exec(open('helpers.py').read())
from voix import tmap, duree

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
GB = json.load(open('gb.json'))

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG3 = (np.dstack([np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

def warp(img, p, cam):
    clon, clat, z = cam
    s = z / p
    M = np.float32([[s, 0, 540 + (L0 - clon) * K * z], [0, s, 960 - (B1 - clat) * z]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(40, 22, 8))

T_CZ = 48.3
def state(t):
    if t < 2.0: return 0.0
    if t < 2.9: return ('sweep', (t - 2.0) / 0.9)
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
        sx, _ = geo2s(-7.0 + u * 9.5, 54, cam)
        rx = np.clip((sx - np.arange(W, dtype=np.float32)) / 140.0 + 0.5, 0, 1)[None, :]
        al = (m * rx)[..., None]
        img = (a * (1 - al) + b * al).astype(np.uint8)
    elif f <= 0.001: img = warp(base, p, cam)
    elif f >= 0.999: img = warp(sea, p, cam)
    else: img = cv2.addWeighted(warp(base, p, cam), 1 - f, warp(sea, p, cam), f, 0)
    return cv2.multiply(img, VIG3, scale=1 / 255)

CAM = [
    (0.0, -3.2, 54.1, 100), (2.6, -3.2, 54.0, 108), (7.6, -3.2, 54.0, 114),
    (8.6, -3.3, 51.5, 300), (16.8, -3.3, 51.5, 315),
    (17.8, 1.2, 51.0, 330), (25.2, 1.2, 51.0, 345),
    (26.2, -2.7, 50.55, 300), (34.4, -2.7, 50.55, 312),
    (35.4, 2.0, 54.2, 76), (46.0, 2.0, 54.2, 80),
    (46.8, -3.2, 54.5, 104), (51.8, -3.2, 54.5, 108),
]
DUR = 51.8

CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.7, "*SUPPRIMER* LA|GRANDE-BRETAGNE"),
 (2.7, 5.6, "*209 000 KM²* : LA PLUS|GRANDE ÎLE D'EUROPE"), (5.6, 8.2, "*~67 MILLIONS*|D'HABITANTS À RELOGER"),
 (8.2, 9.4, "*PREMIER* PROBLÈME"), (9.4, 11.0, "LES *MARÉES GÉANTES*"),
 (11.0, 14.4, "LA MER PEUT Y MONTER|DE *14 MÈTRES*"), (14.4, 17.4, "LA *2ᵉ PLUS FORTE*|MARÉE DU MONDE… EFFACÉE"),
 (17.4, 18.6, "*DEUXIÈME* PROBLÈME"), (18.6, 20.0, "LE *TUNNEL* SOUS LA MANCHE"),
 (20.0, 22.8, "*50 KM*, DONT|37 SOUS LA MER…"), (22.8, 25.8, "ET IL DÉBOUCHE…|*EN PLEINE MER*"),
 (25.8, 27.0, "*TROISIÈME* PROBLÈME"), (27.0, 28.4, "LA *CÔTE JURASSIQUE*"),
 (28.4, 31.4, "*155 KM* DE FALAISES|PLEINES DE *FOSSILES*"), (31.4, 35.0, "*185 MILLIONS D'ANNÉES*|D'HISTOIRE DE LA TERRE"),
 (35.0, 36.4, "LE *PLUS FOU* ?"), (36.4, 39.6, "IL Y A *10 000 ANS*, CE|N'ÉTAIT PAS UNE ÎLE"),
 (39.6, 43.4, "ON Y ALLAIT *À PIED* :|LE *DOGGERLAND*"), (43.4, 46.6, "ENGLOUTI IL Y A|*7 000 À 8 000 ANS*"),
 (46.6, 51.8, "BON… JE LA|*REMETS* ?"),
]

SEVERN = [(-4.2, 51.25), (-3.6, 51.38), (-3.15, 51.45), (-2.75, 51.58), (-2.45, 51.72)]
FOLK = (1.15, 51.09); COQ = (1.78, 50.93)
JUR = [(-3.41, 50.61), (-3.2, 50.68), (-2.94, 50.72), (-2.7, 50.70), (-2.45, 50.60), (-2.2, 50.62), (-1.95, 50.64)]
DOGGER = [(-0.3, 53.4), (0.2, 54.6), (1.2, 55.6), (3.2, 56.3), (5.8, 56.7), (8.0, 56.5), (8.6, 55.2), (8.0, 53.9),
          (6.8, 53.4), (4.8, 52.9), (3.6, 52.0), (2.4, 51.3), (1.5, 51.2), (1.2, 52.0), (0.4, 52.8)]

def polyline(cr, pts, cam, a, col, lw, dash=None, t=0):
    if a <= 0: return
    sp = [geo2s(*p, cam) for p in pts]
    cr.save(); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    for w_, c, d in ((lw + 7, (0.05, 0.02, 0.0, 0.6 * a), None), (lw, col + (a,), dash)):
        cr.set_source_rgba(*c); cr.set_line_width(w_)
        if d: cr.set_dash(d, -t * 30)
        cr.move_to(*sp[0])
        for q in sp[1:]: cr.line_to(*q)
        cr.stroke()
    cr.restore()

def overlay(cr, t, cam):
    a = life(t, 0.0, 2.7, 0.3)
    if a > 0:
        big_text(cr, 540, 300, parse("ET SI ON *SUPPRIMAIT*"), 66, a)
        big_text(cr, 540, 382, parse("*LA GRANDE-BRETAGNE* ?"), 62, a)
    a = life(t, 0.25, 2.9, 0.3)
    for p in GB: dashed_outline(cr, p, cam, a, t, (0.95, 0.55, 0.2, 0.5))
    kx, ky = 540, 1130
    key(cr, kx, ky, "SUPPR", life(t, 0.6, 2.6, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.6:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1500 + (ky + 10 - 1500) * u, life(t, 0.9, 2.6, 0.2))
    # fantôme de l'île
    ga = life(t, 3.0, 47.0, 0.5) * 0.45
    for p in GB: dashed_outline(cr, p, cam, ga, t, None)
    # ampleur
    tag(cr, 540, 300, "209 331 km² · 9ᵉ île du monde", life(t, 3.0, 5.6), ic='1f3d4', size=30)
    tag(cr, 540, 300, "≈ 67,6 millions d'habitants", life(t, 5.6, 8.2), ic='1f465', size=30)
    tag(cr, 540, 385, "Angleterre + Écosse + pays de Galles, 2025 (calcul)", life(t, 5.8, 8.2), size=22)
    for i, (n, lo, la) in enumerate((("Londres", -0.13, 51.51), ("Birmingham", -1.9, 52.48), ("Glasgow", -4.25, 55.86))):
        x, y = geo2s(lo, la, cam); aa = life(t, 5.8 + i * 0.2, 8.2)
        pin(cr, x, y, aa); tag(cr, x + 24, y - 30, n, aa, size=22, anchor='l')
    # 1. marées de la Severn
    polyline(cr, SEVERN, cam, life(t, 9.6, 17.4), (0.3, 0.82, 1.0), 9, [18, 10], t)
    x, y = geo2s(-2.6, 51.45, cam); aa = life(t, 9.8, 17.4)
    pin(cr, x, y, aa); tag(cr, x + 24, y - 34, "estuaire de la Severn", aa, size=24, anchor='l')
    a = life(t, 11.0, 17.4)
    if a > 0:
        x, y = geo2s(-3.4, 51.3, cam)
        for i in range(3):
            draw_icon(cr, '1f30a', x - 110 + i * 110, y + 40 + 14 * math.sin(t * 3 + i), 78, a)
        h = 0.5 + 0.5 * math.sin((t - 11.0) * 2.0)
        tag(cr, 540, 360, "jusqu'à 14 m de marnage", life(t, 11.2, 17.4), ic='1f30a', size=30)
        cr.save(); cr.set_source_rgba(0.3, 0.82, 1.0, 0.85 * a)
        rrect(cr, 920, 700 - 260 * h, 60, 30 + 260 * h, 10); cr.fill(); cr.restore()
        font(cr, 24); cr.set_source_rgba(1, 1, 1, a); cr.move_to(905, 770); cr.show_text("14 m")
    tag(cr, 540, 450, "2ᵉ plus forte marée du monde", life(t, 14.4, 17.4), ic='1f319', size=28)
    cross(cr, *geo2s(-3.15, 51.45, cam), ramp(t, 15.6, 0.5) * (1 - ramp(t, 17.1, 0.3)))
    # 2. tunnel sous la Manche
    a = life(t, 18.8, 25.8)
    if a > 0:
        prog = ramp(t, 19.0, 1.6)
        x1, y1 = geo2s(*COQ, cam); x0, y0 = geo2s(*FOLK, cam)
        polyline(cr, [COQ, (COQ[0] + (FOLK[0] - COQ[0]) * prog, COQ[1] + (FOLK[1] - COQ[1]) * prog)], cam, a, (0.95, 0.55, 0.2), 12, [20, 10], t)
        pin(cr, x1, y1, a); tag(cr, x1 + 10, y1 + 50, "Coquelles", a, size=22, anchor='l')
        aa = life(t, 20.4, 25.8)
        pin(cr, x0, y0, aa); tag(cr, x0 - 10, y0 - 46, "Folkestone… disparue", aa, size=22, anchor='r')
        u = (t - 19.0) / 6.0
        tx = x1 + (x0 - x1) * min(1, u * 1.4); ty = y1 + (y0 - y1) * min(1, u * 1.4)
        draw_icon(cr, '1f686', tx, ty - 50, 80, a)
        tag(cr, 540, 360, "50,5 km · dont 37 sous la mer", life(t, 20.0, 25.8), ic='1f686', size=30)
        tag(cr, 540, 450, "sortie… en pleine mer", life(t, 22.8, 25.8), ic='1f30a', size=28)
        cross(cr, x0, y0 - 80, ramp(t, 23.4, 0.5) * (1 - ramp(t, 25.5, 0.3)))
    # 3. Côte jurassique
    a = life(t, 27.0, 35.0)
    if a > 0:
        polyline(cr, JUR[:max(2, int(len(JUR) * ramp(t, 27.2, 1.4)) + 1)], cam, a, (0.95, 0.75, 0.3), 11, [20, 10], t)
        x, y = geo2s(-2.9, 50.9, cam)
        tag(cr, x, y, "Côte jurassique · UNESCO 2001", life(t, 27.4, 35.0), size=24)
        tag(cr, 540, 360, "155 km de falaises à fossiles", life(t, 28.4, 35.0), ic='1f41a', size=30)
        for i, (ic, lo, la) in enumerate((('1f41a', -3.2, 50.45), ('1f995', -2.7, 50.42), ('1f9b4', -2.2, 50.45))):
            x, y = geo2s(lo, la, cam); draw_icon(cr, ic, x, y - 6 * math.sin(t * 3 + i), 84, life(t, 29.0 + i * 0.3, 35.0))
        tag(cr, 540, 450, "≈ 185 millions d'années", life(t, 31.4, 35.0), ic='23f3', size=30)
        tag(cr, 540, 530, "trias, jurassique, crétacé", life(t, 32.0, 35.0), size=22)
    # le plus fou : Doggerland
    a = life(t, 36.6, 46.6)
    if a > 0:
        for p in GB: dashed_outline(cr, p, cam, a * 0.7, t, (0.3, 0.9, 0.4, 0.35 * life(t, 36.6, 43.6)))
        g = ramp(t, 39.6, 1.2) * (1 - 0.8 * ramp(t, 43.6, 1.6))
        dashed_outline(cr, DOGGER, cam, a * max(g, 0.01), t, (0.3, 0.9, 0.4, 0.45 * g))
        x, y = geo2s(4.6, 55.7, cam)
        tag(cr, x, y, "Doggerland", life(t, 40.0, 46.6), ic='1f9a3', size=28)
        tag(cr, x, y + 70, "contour approximatif", life(t, 40.4, 46.6), size=20)
        u = ramp(t, 40.6, 2.6)
        p0 = geo2s(6.0, 52.6, cam); p1 = geo2s(-0.8, 53.6, cam)
        draw_icon(cr, '1f6b6f', p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u - 8 * abs(math.sin(t * 8)), 96, life(t, 40.2, 43.6))
        tag(cr, 540, 360, "il y a 10 000 ans : pas une île", life(t, 36.6, 43.4), ic='23f3', size=28)
        tag(cr, 540, 360, "mer montée + tsunami de Storegga", life(t, 43.4, 46.6), ic='1f30a', size=26)
        tag(cr, 540, 445, "vers 8 200 ans avant aujourd'hui", life(t, 43.8, 46.6), size=22)
    # ctrl+z
    key(cr, kx, ky, "CTRL + Z", life(t, 46.8, 51.9, 0.25), pressed=life(t, T_CZ - 0.1, T_CZ + 0.3, 0.1))
    if t > 47.0:
        u = ease((t - 47.0) / 0.9)
        cursor(cr, 920 + (kx + 60 - 920) * u, 1560 + (ky + 10 - 1560) * u, ramp(t, 47.0, 0.2))
    a = ramp(t, T_CZ + 0.5, 0.3) * (1 - ramp(t, 50.6, 0.5))
    for p in GB: dashed_outline(cr, p, cam, a, t, (0.3, 0.9, 0.4, 0.3))

def render(t):
    t = tmap(t)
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
