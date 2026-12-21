import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
DUR = 58.5
L0, B1 = -130, 82

exec(open('helpers.py').read())

def grade(im):
    b, g, r = [c.astype(np.int16) for c in cv2.split(im)]
    water = np.clip((b - r - 15) * 6, 0, 255).astype(np.uint8)
    water = cv2.GaussianBlur(water, (0, 0), 2)[..., None].astype(np.uint16)
    dark = im.astype(np.uint16)
    dark = np.dstack([dark[..., 0] * 62 // 100, dark[..., 1] * 66 // 100, dark[..., 2] * 45 // 100])
    return ((im.astype(np.uint16) * (255 - water) + dark * water) // 255).astype(np.uint8)

LEV = {}
for p, suf in ((60, ''), (30, '_h'), (15, '_q'), (7.5, '_e')):
    LEV[p] = (grade(cv2.imread('base%s.png' % suf)), grade(cv2.imread('flat%s.png' % suf)))
MASK = cv2.imread('mask.png', 0)
PAN = json.load(open('panama.json'))
PAN_MAIN = max(PAN, key=len)

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG3 = (np.dstack([np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

CAM = [
    (0.0, -80, 8.6, 60), (2.6, -80, 8.7, 78), (5.4, -80, 8.8, 70),
    (6.4, -79.75, 9.15, 125), (10.0, -79.75, 9.15, 135),
    (11.0, -80, 8.7, 85), (14.4, -80, 8.7, 88),
    (15.6, -78, 11.5, 28), (21.2, -78, 11.5, 30),
    (22.0, -70, 28, 20), (25.0, -10, 37, 20), (27.3, -8, 37, 21),
    (28.2, -80, 9, 45), (31.6, -80, 9, 48),
    (32.6, -80, 12, 16), (44.3, -80, 12, 17),
    (45.2, -80, 8.7, 62), (49.8, -80, 8.7, 66),
    (50.6, -80, 9.5, 36), (58.5, -80, 9.2, 52),
]

def warp(img, p, cam, interp=cv2.INTER_LINEAR):
    clon, clat, z = cam
    s = z / p
    M = np.float32([[s, 0, 540 + (L0 - clon) * z], [0, s, 960 - (B1 - clat) * z]])
    return cv2.warpAffine(img, M, (W, H), flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=(40, 22, 8))

def flat_amount(t):
    if t < 2.0: return 0.0
    if t < 2.9: return ('sweep', (t - 2.0) / 0.9)
    if t < 56.4: return 1.0
    if t < 56.8: return 1 - ease((t - 56.4) / 0.4)
    return 0.0

MASKS = {}
def map_frame(t, cam):
    z = cam[2]
    p = 60 if z > 40 else (30 if z > 19 else (15 if z > 9.5 else 7.5))
    base, flat = LEV[p]
    f = flat_amount(t)
    if isinstance(f, tuple):
        u = f[1]
        a = warp(base, p, cam); b = warp(flat, p, cam)
        if p not in MASKS: MASKS[p] = MASK if p == 60 else cv2.resize(MASK, (base.shape[1], base.shape[0]), interpolation=cv2.INTER_AREA)
        m = warp(MASKS[p], p, cam).astype(np.float32) / 255
        sx, _ = geo2s(-83.2 + u * 6.4, 0, cam)
        ramp_x = np.clip((sx - np.arange(W, dtype=np.float32)) / 120.0 + 0.5, 0, 1)[None, :]
        al = (m * ramp_x)[..., None]
        img = (a * (1 - al) + b * al).astype(np.uint8)
    elif f <= 0.001: img = warp(base, p, cam)
    elif f >= 0.999: img = warp(flat, p, cam)
    else: img = cv2.addWeighted(warp(base, p, cam), 1 - f, warp(flat, p, cam), f, 0)
    return cv2.multiply(img, VIG3, scale=1 / 255)

CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.6, "*SUPPRIMER* LE PANAMA"),
 (2.6, 4.0, "RÉSULTAT :"), (4.0, 5.6, "L'*ATLANTIQUE* TOUCHE|LE *PACIFIQUE*"),
 (5.6, 7.6, "LE *CANAL* ?"), (7.6, 10.4, "PLUS BESOIN : LES|BATEAUX PASSENT *PARTOUT*"),
 (10.4, 12.4, "MAIS *4,6 MILLIONS*|DE PANAMÉENS"), (12.4, 14.6, "SONT À *RELOGER*"),
 (14.6, 16.2, "*PREMIER* PROBLÈME"), (16.2, 18.7, "L'EAU DU *PACIFIQUE*,|MOINS SALÉE…"),
 (18.7, 21.4, "SE DÉVERSE DANS|L'*ATLANTIQUE*"),
 (21.4, 24.4, "D'APRÈS LES MODÈLES, LE|*GULF STREAM* S'AFFAIBLIT"), (24.4, 27.5, "ET L'*EUROPE* POURRAIT|AVOIR *PLUS FROID*"),
 (27.5, 29.7, "IL Y A *3 MILLIONS*|D'ANNÉES"), (29.7, 31.8, "LA FERMETURE DE L'ISTHME|L'AVAIT *RENFORCÉ*"),
 (31.8, 33.4, "*DEUXIÈME* PROBLÈME"), (33.4, 35.6, "CE PONT DE TERRE A PERMIS|LE *GRAND ÉCHANGE*"),
 (35.6, 38.6, "OURS, LAMAS, JAGUARS|SONT *DESCENDUS*"), (38.6, 41.5, "PARESSEUX ET TATOUS|SONT *MONTÉS*"),
 (41.5, 44.5, "AUJOURD'HUI :|PLUS DE *PONT*"),
 (44.5, 47.2, "SOUS L'EAU, DES ESPÈCES|*JUMELLES*…"), (47.2, 50.0, "SÉPARÉES DEPUIS 3 MILLIONS|D'ANNÉES SE *RETROUVENT*"),
 (50.0, 52.2, "EN FAIT…"), (52.2, 54.5, "LA TERRE A DÉJÀ|*RESSEMBLÉ À ÇA*"),
 (54.5, 58.5, "BON… JE LE|*REMETS* ?"),
]

CANAL = [(-79.92, 9.36), (-79.88, 9.22), (-79.75, 9.12), (-79.65, 9.03), (-79.58, 8.95), (-79.55, 8.90)]
GULF = [(-81, 24.5), (-79.8, 28), (-77, 33), (-72, 36.5), (-62, 39.5), (-48, 42), (-35, 45), (-22, 48), (-10, 50)]
ORANGE = (1.0, 0.58, 0.2)

def ship(cr, x, y, a, s=56):
    draw_icon(cr, '1f6a2', x, y, s, a)

def overlay(cr, t, cam):
    a = life(t, 0.0, 2.6, 0.3)
    if a > 0:
        big_text(cr, 540, 300, parse("ET SI ON *SUPPRIMAIT*"), 66, a)
        big_text(cr, 540, 382, parse("*LE PANAMA* ?"), 66, a)
    # highlight + SUPPR
    a = life(t, 0.25, 2.9, 0.3)
    for p in PAN:
        if len(p) > 20: dashed_outline(cr, p, cam, a, t, (0.95, 0.55, 0.2, 0.5))
    kx, ky = 540, 1130
    key(cr, kx, ky, "SUPPR", life(t, 0.7, 2.6, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.6:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1500 + (ky + 10 - 1500) * u, life(t, 0.9, 2.6, 0.2))
    # oceans touch
    a = life(t, 3.2, 5.8)
    if a > 0:
        tag(cr, 300, 560, "Pacifique", a, ic='1f30a', size=32)
        tag(cr, 780, 470, "Atlantique", a, ic='1f30a', size=32)
        arrow(cr, [(-83.5, 6.5), (-81, 8.2), (-79, 9.8), (-77.5, 11)], cam, ease((t - 3.4) / 1.0), a, CYAN, 16)
        arrow(cr, [(-77, 11.4), (-78.6, 10.2), (-80.6, 8.6), (-82.6, 7.2)], cam, ease((t - 3.8) / 1.0), a, (0.55, 0.95, 0.85), 12)
    # canal
    a = life(t, 6.0, 10.6)
    if a > 0:
        cr.save(); geo_path(cr, CANAL, cam)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_source_rgba(1, 1, 1, a * (1 - 0.6 * ramp(t, 7.4, 0.5))); cr.set_line_width(9); cr.set_dash([16, 10]); cr.stroke(); cr.restore()
        cx, cy = geo2s(-79.72, 9.12, cam)
        tag(cr, cx + 40, cy - 110, "canal de Panama (82 km)", life(t, 6.2, 9.0), size=30, strike=ramp(t, 7.5, 0.5))
        tag(cr, 540, 520, "3 à 5 % du commerce maritime", life(t, 8.0, 10.6), ic='1f6a2', size=31)
        tag(cr, 540, 610, "≈ 13 000 passages par an", life(t, 8.3, 10.6), size=28)
        for k in range(5):
            u = ((t - 7.6) * 0.18 + k * 0.2) % 1.0
            lo = -78.6 - u * 2.6 + (k - 2) * 0.25
            la = 10.0 - u * 2.0 + (k % 2) * 0.25
            x, y = geo2s(lo, la, cam)
            ship(cr, x, y, ramp(t, 7.7 + k * 0.1, 0.3) * a, 64)
    # people
    a = life(t, 10.6, 14.8)
    if a > 0:
        for name, lo, la in (("Panama City", -79.52, 8.98), ("Colón", -79.90, 9.36), ("David", -82.43, 8.43)):
            x, y = geo2s(lo, la, cam)
            pin(cr, x, y, a); tag(cr, x, y - 85, name, a, size=26)
        tag(cr, 540, 520, "4,6 millions d'habitants", a, ic='1f465', size=38)
    # pacific water
    a = life(t, 16.2, 21.6)
    if a > 0:
        for k, pth in enumerate([[(-88, 2), (-84, 5.5), (-80.5, 8.3), (-77.5, 11.5), (-73, 15)],
                                 [(-86, 0), (-82, 4.5), (-79.5, 8.0), (-76, 12.5), (-70, 17.5)]]):
            arrow(cr, pth, cam, ease((t - 16.4 - k * 0.25) / 1.6), a, CYAN, 18)
        x, y = geo2s(-87, 4, cam)
        tag(cr, x + 40, y + 70, "eau du Pacifique : moins salée", life(t, 16.6, 21.6), ic='1f4a7', size=28)
        x, y = geo2s(-71, 17, cam)
        tag(cr, x, y - 70, "mer des Caraïbes", life(t, 19.0, 21.6), size=28)
    # gulf stream
    a = life(t, 21.6, 27.6)
    if a > 0:
        weak = ramp(t, 23.0, 1.6)
        arrow(cr, GULF, cam, ease((t - 21.8) / 3.0), a * (1 - 0.45 * weak), ORANGE, 22 - 10 * weak)
        x, y = geo2s(-66, 35, cam)
        tag(cr, x, y + 80, "Gulf Stream", life(t, 22.0, 27.6), size=32, strike=0)
        tag(cr, x, y + 170, "plus faible (modèles)", ramp(t, 23.2) * a, ic='1f4c9', size=28)
        ex, ey = geo2s(2, 47, cam)
        aa = life(t, 24.6, 27.6)
        if aa > 0:
            draw_icon(cr, '2744', ex - 60, ey, 90, aa); draw_icon(cr, '1f321', ex + 50, ey, 80, aa)
            tag(cr, ex, ey + 110, "Europe : hivers plus froids ?", aa, size=28)
    # 3 Ma closure
    a = life(t, 27.8, 32.0)
    if a > 0:
        for p in PAN:
            if len(p) > 20: dashed_outline(cr, p, cam, a, t, (0.4, 0.9, 0.45, 0.35))
        tag(cr, 540, 520, "isthme fermé il y a ≈ 3 millions d'années", a, ic='23f3', size=27)
        tag(cr, 540, 610, "→ Gulf Stream renforcé", ramp(t, 29.9) * a, size=30)
    # great interchange
    a = life(t, 33.4, 44.6)
    if a > 0:
        down = [((-100, 30), (-90, 18), (-80.5, 8.6), (-74, 3), (-68, -2))]
        up = [((-64, -3), (-72, 2), (-79.5, 8.4), (-88, 16), (-99, 26))]
        arrow(cr, list(down[0]), cam, ease((t - 35.7) / 1.4), life(t, 35.6, 44.6), ORANGE, 18)
        arrow(cr, list(up[0]), cam, ease((t - 38.7) / 1.4), life(t, 38.6, 44.6), (0.55, 0.95, 0.45), 18)
        for k, ic in enumerate(('1f43b', '1f999', '1f406')):
            x, y = geo2s(-66 + k * 5, 1 + k * 3.5, cam)
            draw_icon(cr, ic, x, y, 92, life(t, 36.4 + k * 0.3, 44.6))
        for k, ic in enumerate(('1f9a5',)):
            x, y = geo2s(-101, 24, cam)
            draw_icon(cr, ic, x, y, 100, life(t, 39.4, 44.6))
        tag(cr, 540, 470, "« grand échange interaméricain »", life(t, 33.6, 44.6), size=30)
        x, y = geo2s(-80, 8.6, cam)
        tag(cr, x + 10, y + 120, "route panaméricaine", life(t, 41.6, 44.6), ic='1f6e3', size=28, strike=ramp(t, 42.2, 0.5))
        cross(cr, x, y, ramp(t, 41.9, 0.4) * a, 34)
    # twin species
    a = life(t, 44.8, 50.2)
    if a > 0:
        u = ease((t - 46.4) / 2.2)
        x1, y1 = geo2s(-82.5 + u * 1.9, 7.3 + u * 1.0, cam)
        x2, y2 = geo2s(-77.6 - u * 1.9, 10.0 - u * 0.8, cam)
        draw_icon(cr, '1f990', x1, y1, 100, a); draw_icon(cr, '1f990', x2, y2, 100, a)
        tag(cr, x1, y1 + 85, "Pacifique", a, size=26); tag(cr, x2, y2 - 85, "Caraïbes", a, size=26)
        tag(cr, 540, 500, "ex : crevettes-pistolets « jumelles »", life(t, 45.0, 50.2), size=28)
    # world looked like this
    a = life(t, 52.0, 56.0)
    if a > 0:
        tag(cr, 540, 520, "avant ≈ 3 millions d'années", a, ic='23f3', size=34)
        tag(cr, 540, 615, "les deux océans communiquaient", a, size=28)
    # ctrl+z
    key(cr, kx, ky, "CTRL + Z", life(t, 54.7, 58.8, 0.25), pressed=life(t, 56.2, 56.6, 0.1))
    if t > 55.0:
        u = ease((t - 55.0) / 0.9)
        cursor(cr, 920 + (kx + 60 - 920) * u, 1560 + (ky + 10 - 1560) * u, ramp(t, 55.0, 0.2))
    a = ramp(t, 56.5, 0.3) * (1 - ramp(t, 57.8, 0.5))
    for p in PAN:
        if len(p) > 20: dashed_outline(cr, p, cam, a, t, (0.3, 0.9, 0.4, 0.3))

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
