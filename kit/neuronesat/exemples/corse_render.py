# NeuroneSat — Et si on supprimait la Corse ? (matin 25/12/2026)
# Carte corrigée en latitude : x = longitude × cos(42°) (voir prep.py), 80,7 px/° de latitude à pleine résolution.
import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
L0, B1 = -12, 66
K = math.cos(math.radians(42)); PF = 60 / K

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
ISL = json.load(open('corse.json'))

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG3 = (np.dstack([np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

def warp(img, p, cam):
    clon, clat, z = cam
    s = z / p
    M = np.float32([[s, 0, 540 + (L0 - clon) * K * z], [0, s, 960 - (B1 - clat) * z]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(40, 22, 8))

T_CZ = 44.1
def state(t):
    if t < 2.0: return 0.0
    if t < 2.9: return ('sweep', (t - 2.0) / 0.9)
    if t < T_CZ + 0.3: return 1.0
    if t < T_CZ + 0.6: return 1 - ease((t - T_CZ - 0.3) / 0.3)
    return 0.0

MASKS = {}
def map_frame(t, cam):
    z = cam[2]
    p = PF if z > 140 else (PF / 2 if z > 60 else PF / 4)
    base, sea = LEV[p]
    f = state(t)
    if isinstance(f, tuple):
        u = f[1]
        a = warp(base, p, cam); b = warp(sea, p, cam)
        if p not in MASKS: MASKS[p] = MASK if p == PF else cv2.resize(MASK, (base.shape[1], base.shape[0]), interpolation=cv2.INTER_AREA)
        m = warp(MASKS[p], p, cam).astype(np.float32) / 255
        sx, _ = geo2s(8.5 + u * 1.2, 42, cam)
        rx = np.clip((sx - np.arange(W, dtype=np.float32)) / 120.0 + 0.5, 0, 1)[None, :]
        al = (m * rx)[..., None]
        img = (a * (1 - al) + b * al).astype(np.uint8)
    elif f <= 0.001: img = warp(base, p, cam)
    elif f >= 0.999: img = warp(sea, p, cam)
    else: img = cv2.addWeighted(warp(base, p, cam), 1 - f, warp(sea, p, cam), f, 0)
    return cv2.multiply(img, VIG3, scale=1 / 255)

CAM = [
    (0.0, 9.1, 41.75, 320), (2.4, 9.1, 41.75, 340), (10.2, 9.1, 41.62, 375),
    (29.4, 9.1, 41.62, 385), (31.2, 7.6, 42.6, 165), (41.4, 7.6, 42.6, 172),
    (42.8, 9.1, 41.7, 340), (51.6, 9.1, 41.7, 350),
]
DUR = 51.6

CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.4, "*SUPPRIMER*|LA CORSE"),
 (2.4, 4.6, "*8 680 KM²*…"), (4.6, 7.0, "DE *MONTAGNES*|ET DE MAQUIS… DISPARUS"),
 (7.0, 10.2, "ET *+ DE 355 000*|HABITANTS À RELOGER"),
 (10.2, 11.2, "*PREMIER* PROBLÈME"), (11.2, 12.4, "LA *SITTELLE CORSE*"),
 (12.4, 14.4, "ELLE NE VIT|*QU'EN CORSE*"), (14.4, 16.2, "DANS LES VIEUX|*PINS LARICIO*"),
 (16.2, 19.0, "SEULE ESPÈCE D'OISEAU|*ENDÉMIQUE* DE FRANCE"), (19.0, 21.0, "… ET PLUS DE|*MAISON*"),
 (21.0, 22.0, "*DEUXIÈME* PROBLÈME"), (22.0, 23.2, "LE *MONTE CINTO*"),
 (23.2, 26.6, "*2 706 M*|AU MILIEU DE LA MER"), (26.6, 29.4, "*1 000 KM*|DE CÔTES… ENVOLÉS"),
 (29.4, 30.4, "LE *PLUS FOU* ?"), (30.4, 32.4, "ELLE N'A PAS|TOUJOURS ÉTÉ *LÀ*"),
 (32.4, 34.4, "IL Y A *~30 MILLIONS*|D'ANNÉES…"), (34.4, 36.4, "COLLÉE À LA|*PROVENCE*"),
 (36.4, 38.6, "PUIS *DÉTACHÉE*…"), (38.6, 40.4, "ELLE PIVOTE|D'AU MOINS *50°*"),
 (40.4, 42.2, "COMME UNE *PORTE*|QUI S'OUVRE"),
 (42.2, 51.6, "BON… JE LA|*REMETS* ?"),
]

AJACCIO = (8.74, 41.92); BASTIA = (9.45, 42.70); CINTO = (8.946, 42.38)
LARICIO = [(8.80, 42.22), (8.90, 42.30), (9.13, 42.12), (9.20, 41.68), (9.00, 42.52), (9.10, 41.95)]
PIVOT = (9.0, 44.5)
def rot_poly(poly, deg):
    th = math.radians(deg); c, s = math.cos(th), math.sin(th); out = []
    for lo, la in poly:
        x = (lo - PIVOT[0]) * K; y = la - PIVOT[1]
        x2 = x * c + y * s; y2 = -x * s + y * c
        out.append((PIVOT[0] + x2 / K, PIVOT[1] + y2))
    return out
def rot_pt(pt, deg): return rot_poly([pt], deg)[0]

def overlay(cr, t, cam):
    a = life(t, 0.0, 2.7, 0.3)
    if a > 0:
        big_text(cr, 540, 290, parse("ET SI ON *SUPPRIMAIT*"), 66, a)
        big_text(cr, 540, 372, parse("*LA CORSE* ?"), 66, a)
    a = life(t, 0.25, 2.9, 0.3)
    for p in ISL: dashed_outline(cr, p, cam, a, t, (0.95, 0.55, 0.2, 0.5))
    kx, ky = 540, 1130
    key(cr, kx, ky, "SUPPR", life(t, 0.6, 2.6, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.6:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1500 + (ky + 10 - 1500) * u, life(t, 0.9, 2.6, 0.2))
    ga = life(t, 3.0, 30.4, 0.5) * 0.45 + life(t, 42.4, 44.4, 0.4) * 0.45
    for p in ISL: dashed_outline(cr, p, cam, ga, t, None)
    # ampleur
    tag(cr, 540, 1180, "8 680 km² (CNES)", life(t, 2.8, 7.0), ic='26f0', size=32)
    tag(cr, 540, 1180, "355 486 habitants (Insee, 2023)", life(t, 7.1, 10.2), ic='1f465', size=28)
    for (lo, la), nm, t0, side in ((AJACCIO, "Ajaccio", 7.4, 'r'), (BASTIA, "Bastia", 7.7, 'l')):
        x, y = geo2s(lo, la, cam); pin(cr, x, y, life(t, t0, 10.2))
        tag(cr, x - 26 if side == 'r' else x + 26, y - 30, nm, life(t, t0 + 0.2, 10.2), size=24, anchor=side)
    # sittelle
    a = life(t, 11.3, 21.0)
    if a > 0:
        for i, (lo, la) in enumerate(LARICIO):
            x, y = geo2s(lo, la, cam)
            draw_icon(cr, '1f332', x, y + 10, 62, a * life(t, 12.5 + 0.1 * i, 21.0))
            u = ramp(t, 19.0 + 0.12 * i, 1.4)
            draw_icon(cr, '1f426', x + 20 + 300 * u * (1 if i % 2 else -1), y - 40 - 8 * math.sin(t * 5 + i) - 200 * u, 58, a * life(t, 11.4 + 0.12 * i, 21.0) * (1 - 0.7 * u))
    tag(cr, 540, 1180, "sittelle corse : ne vit qu'en Corse", life(t, 11.4, 14.4), ic='1f426', size=28)
    tag(cr, 540, 1180, "vieux peuplements de pin laricio", life(t, 14.5, 16.2), ic='1f332', size=28)
    tag(cr, 540, 1180, "seul oiseau endémique de France métropolitaine", life(t, 16.3, 21.0), ic='1f426', size=24, sub="Plan national d'actions sittelle corse")
    # Monte Cinto
    x, y = geo2s(*CINTO, cam)
    a = life(t, 22.1, 26.6)
    pin(cr, x, y, a)
    draw_icon(cr, '1f3d4', x, y - 95 - 6 * math.sin(t * 3), 90, a)
    tag(cr, x + 60, y - 150, "Monte Cinto", life(t, 22.3, 26.6), size=26, anchor='l')
    tag(cr, 540, 1180, "2 706 m : point culminant de la Corse", life(t, 23.3, 26.6), ic='26f0', size=26)
    a = life(t, 26.7, 29.6)
    if a > 0:
        for p in ISL: dashed_outline(cr, p, cam, a, t, (0.3, 0.8, 1.0, 0.25 + 0.1 * math.sin(t * 6)))
    tag(cr, 540, 1180, "≈ 1 000 km de côtes (CNES)", life(t, 26.8, 29.4), ic='1f30a', size=30)
    # le plus fou : la Corse collée à la Provence, puis la rotation
    a = life(t, 30.8, 41.6, 0.5)
    if a > 0:
        xp, yp = geo2s(5.4, 43.3, cam); pin(cr, xp, yp, a)
        tag(cr, xp, yp - 70, "Provence", a, size=26)
        u = ease(ramp(t, 36.6, 3.6)); ang = 50 * (1 - u)
        ghost = [rot_poly(p, ang) for p in ISL]
        ga2 = a * ramp(t, 32.6, 0.5)
        for p in ghost: dashed_outline(cr, p, cam, ga2, t, (0.95, 0.55, 0.2, 0.55))
        if t > 36.6:
            arc = [rot_pt((9.1, 42.15), 50 * (1 - k / 10)) for k in range(11)]
            arrow(cr, arc, cam, ramp(t, 36.6, 3.6), a, (0.78, 0.98, 0.25), 14)
        xs, ys = geo2s(*rot_pt((9.1, 42.15), ang), cam)
        tag(cr, 540, 330, "il y a ≈ 30 millions d'années", life(t, 32.6, 36.4), ic='23f3', size=28)
        tag(cr, 540, 330, "rotation d'au moins 50° (bloc corso-sarde)", life(t, 36.5, 41.6), ic='1f504', size=24, sub="entre 21 et 15 millions d'années (EGU 2025)")
        tag(cr, 540, 1180, "schéma simplifié", life(t, 32.8, 41.6), size=20)
    # ctrl+z
    key(cr, kx, ky, "CTRL + Z", life(t, 42.6, 51.8, 0.25), pressed=life(t, T_CZ - 0.1, T_CZ + 0.3, 0.1))
    if t > 42.8:
        u = ease((t - 42.8) / 0.9)
        cursor(cr, 920 + (kx + 60 - 920) * u, 1560 + (ky + 10 - 1560) * u, ramp(t, 42.8, 0.2))
    a = ramp(t, T_CZ + 0.5, 0.3) * (1 - ramp(t, 50.0, 0.5))
    for p in ISL: dashed_outline(cr, p, cam, a, t, (0.3, 0.9, 0.4, 0.3))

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
