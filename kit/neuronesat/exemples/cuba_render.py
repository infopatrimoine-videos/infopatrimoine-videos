# NeuroneSat — Et si on supprimait la Cuba ? (matin 27/12/2026)
# Carte corrigée en latitude : x = longitude × cos(42°) (voir prep.py), 80,7 px/° de latitude à pleine résolution.
import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
L0, B1 = -100, 46
K = math.cos(math.radians(21.5)); PF = 60 / K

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
ISL = json.load(open('cuba.json'))

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG3 = (np.dstack([np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

def warp(img, p, cam):
    clon, clat, z = cam
    s = z / p
    M = np.float32([[s, 0, 540 + (L0 - clon) * K * z], [0, s, 960 - (B1 - clat) * z]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(40, 22, 8))

T_CZ = 44.6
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
        sx, _ = geo2s(-85.2 + u * 11.2, 21.5, cam)
        rx = np.clip((sx - np.arange(W, dtype=np.float32)) / 160.0 + 0.5, 0, 1)[None, :]
        al = (m * rx)[..., None]
        img = (a * (1 - al) + b * al).astype(np.uint8)
    elif f <= 0.001: img = warp(base, p, cam)
    elif f >= 0.999: img = warp(sea, p, cam)
    else: img = cv2.addWeighted(warp(base, p, cam), 1 - f, warp(sea, p, cam), f, 0)
    return cv2.multiply(img, VIG3, scale=1 / 255)

CAM = [
    (0.0, -79.6, 21.7, 92), (2.4, -79.6, 21.7, 96), (10.2, -79.6, 21.6, 100),
    (20.4, -79.6, 21.6, 100), (22.0, -81.3, 22.25, 230), (30.6, -81.3, 22.25, 240),
    (32.4, -79.6, 21.6, 100), (42.6, -79.6, 21.7, 96), (52.0, -79.6, 21.7, 98),
]
DUR = 52.0

CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.4, "*SUPPRIMER*|CUBA"),
 (2.4, 4.6, "LA PLUS GRANDE ÎLE|DES *CARAÏBES*"), (4.6, 7.0, "*≈ 1 250 KM*|DE LONG… DISPARUS"),
 (7.0, 10.2, "ET *PRÈS DE 10 MILLIONS*|D'HABITANTS À RELOGER"),
 (10.2, 11.2, "*PREMIER* PROBLÈME"), (11.2, 12.4, "LE *COLIBRI D'ELENA*"),
 (12.4, 14.6, "LE *PLUS PETIT*|OISEAU DU MONDE"), (14.6, 17.0, "*5 À 6 CM*|MOINS DE *2 G*"),
 (17.0, 18.8, "IL NE VIT|*QU'À CUBA*…"), (18.8, 20.4, "… ET PLUS DE|*MAISON*"),
 (20.4, 21.4, "*DEUXIÈME* PROBLÈME"), (21.4, 22.6, "LE *CROCODILE DE CUBA*"),
 (22.6, 25.4, "UN DES CROCODILES|LES PLUS *MENACÉS*"), (25.4, 28.0, "PRESQUE PLUS QU'UN|SEUL *MARAIS*"),
 (28.0, 31.0, "LA *ZAPATA*, PLUS GRANDE|ZONE HUMIDE DES CARAÏBES"),
 (31.0, 32.0, "LE *PLUS FOU* ?"), (32.0, 34.8, "UNE *CHOUETTE*|*GÉANTE*"),
 (34.8, 37.2, "*+ D'1 MÈTRE*|DE HAUT"), (37.2, 39.6, "SANS DOUTE INCAPABLE|DE VOLER… ELLE *MARCHAIT*"),
 (39.6, 42.6, "PLUS GRANDE QUE TOUTES|LES *CHOUETTES* ACTUELLES"),
 (42.6, 52.0, "BON… JE LA|*REMETS* ?"),
]

HAVANE = (-82.38, 23.13); SANTIAGO = (-75.82, 20.02); ZAPATA = (-81.35, 22.3)
COLIB = [(-83.6, 22.5), (-82.0, 22.75), (-80.2, 22.3), (-78.6, 21.7), (-77.0, 21.2), (-75.6, 20.3)]
TY = 1235

def overlay(cr, t, cam):
    a = life(t, 0.0, 2.7, 0.3)
    if a > 0:
        big_text(cr, 540, 290, parse("ET SI ON *SUPPRIMAIT*"), 66, a)
        big_text(cr, 540, 372, parse("*CUBA* ?"), 66, a)
    a = life(t, 0.25, 2.9, 0.3)
    for p in ISL: dashed_outline(cr, p, cam, a, t, (0.95, 0.55, 0.2, 0.5))
    kx, ky = 540, 1260
    key(cr, kx, ky, "SUPPR", life(t, 0.6, 2.6, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.6:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1580 + (ky + 10 - 1580) * u, life(t, 0.9, 2.6, 0.2))
    ga = life(t, 3.0, 31.0, 0.5) * 0.45 + life(t, 42.8, 44.8, 0.4) * 0.45
    for p in ISL: dashed_outline(cr, p, cam, ga, t, None)
    # ampleur
    if 2.8 < t < 7.0:
        u = ease(ramp(t, 3.0, 1.6))
        arrow(cr, [(-84.95, 21.6), (-74.13, 20.2)], cam, u, life(t, 2.8, 7.0), (0.78, 0.98, 0.25), 12)
    tag(cr, 540, TY, "plus grande île des Caraïbes", life(t, 2.6, 4.6), ic='1f3dd', size=30)
    tag(cr, 540, TY, "≈ 1 250 km de long (CIA World Factbook)", life(t, 4.7, 7.0), ic='1f4cf', size=27)
    tag(cr, 540, TY, "≈ 9,7 millions d'habitants (ONEI, fin 2024)", life(t, 7.1, 10.2), ic='1f465', size=26)
    for (lo, la), nm, t0, side in ((HAVANE, "La Havane", 7.4, 'r'), (SANTIAGO, "Santiago de Cuba", 7.7, 'l')):
        x, y = geo2s(lo, la, cam); pin(cr, x, y, life(t, t0, 10.2))
        tag(cr, x + 30 if side == 'r' else x - 30, y - 40, nm, life(t, t0 + 0.2, 10.2), size=24, anchor='l' if side == 'r' else 'r')
    # colibri
    a = life(t, 11.3, 20.6)
    if a > 0:
        for i, (lo, la) in enumerate(COLIB):
            x, y = geo2s(lo, la, cam)
            draw_icon(cr, '1f33f', x, y + 12, 50, a * life(t, 12.4 + 0.1 * i, 20.6))
            u = ramp(t, 18.9 + 0.12 * i, 1.4)
            draw_icon(cr, '1f426', x + 10 + 260 * u * (1 if i % 2 else -1), y - 30 - 6 * math.sin(t * 9 + i) - 220 * u, 34 if i % 2 else 30, a * life(t, 11.5 + 0.12 * i, 20.6) * (1 - 0.7 * u))
    tag(cr, 540, TY, "colibri d'Elena (Mellisuga helenae)", life(t, 11.4, 14.6), ic='1f426', size=28)
    tag(cr, 540, TY, "≈ 5 à 6 cm, moins de 2 g", life(t, 14.7, 17.0), ic='1f4cf', size=30, sub="Audubon, Guinness World Records")
    tag(cr, 540, TY, "espèce endémique de Cuba", life(t, 17.1, 20.4), ic='1f426', size=30)
    # crocodile / Zapata
    x, y = geo2s(*ZAPATA, cam)
    a = life(t, 21.6, 31.0)
    if a > 0:
        cr.save(); cr.set_source_rgba(0.3, 0.9, 0.5, 0.22 * a * life(t, 25.6, 31.0)); cr.arc(x, y, 150, 0, 6.2832); cr.fill(); cr.restore()
        pin(cr, x, y, a)
        draw_icon(cr, '1f40a', x - 40, y - 110 - 5 * math.sin(t * 3), 120, a)
        tag(cr, x + 150, y - 210, "marais de Zapata", life(t, 25.6, 31.0), size=26, anchor='l')
    tag(cr, 540, TY, "crocodile de Cuba (Crocodylus rhombifer)", life(t, 21.5, 25.4), ic='1f40a', size=26)
    tag(cr, 540, TY, "« en danger critique » (UICN)", life(t, 25.5, 28.0), ic='1f40a', size=28, sub="+ un petit noyau sur l'île de la Jeunesse")
    tag(cr, 540, TY, "plus grande zone humide des Caraïbes", life(t, 28.1, 31.0), ic='1f33f', size=27, sub="Ramsar, Zapata")
    # le plus fou : chouette géante
    a = life(t, 32.0, 42.6, 0.5)
    if a > 0:
        cx, cy = 540, 760
        sc = 1 + 0.08 * ramp(t, 34.8, 0.6)
        h = 300 * sc
        draw_icon(cr, '1f989', cx - 90, cy, h, a)
        # règle 1 m
        bx = cx + 120
        cr.save(); cr.set_line_width(8); cr.set_source_rgba(0.78, 0.98, 0.25, a * life(t, 34.9, 42.6))
        cr.move_to(bx, cy + h / 2); cr.line_to(bx, cy - h / 2); cr.stroke()
        for yy in (cy + h / 2, cy - h / 2): cr.move_to(bx - 22, yy); cr.line_to(bx + 22, yy); cr.stroke()
        cr.restore()
        tag(cr, bx + 40, cy, "≈ 1,1 m", life(t, 34.9, 42.6), size=30, anchor='l')
        tag(cr, 540, 1235, "Ornimegalonyx (fossiles, Cuba)", life(t, 32.2, 42.6), ic='1f989', size=28, sub="plus grande chouette connue (Guinness World Records)")
        tag(cr, 540, 500, "probablement incapable de voler", life(t, 37.3, 42.6), size=24)
    # ctrl+z
    key(cr, kx, ky, "CTRL + Z", life(t, 43.0, 52.2, 0.25), pressed=life(t, T_CZ - 0.1, T_CZ + 0.3, 0.1))
    if t > 43.2:
        u = ease((t - 43.2) / 0.9)
        cursor(cr, 920 + (kx + 60 - 920) * u, 1600 + (ky + 10 - 1600) * u, ramp(t, 43.2, 0.2))
    a = ramp(t, T_CZ + 0.5, 0.3) * (1 - ramp(t, 50.6, 0.5))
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
