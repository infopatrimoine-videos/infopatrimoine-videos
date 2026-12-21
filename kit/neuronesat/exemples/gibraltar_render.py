import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
L0, B1 = -20, 80

exec(open('helpers.py').read())

def grade(im):
    b, g, r = [c.astype(np.int16) for c in cv2.split(im)]
    water = np.clip((b - r - 15) * 6, 0, 255).astype(np.uint8)
    water = cv2.GaussianBlur(water, (0, 0), 2)[..., None].astype(np.uint16)
    dark = im.astype(np.uint16)
    dark = np.dstack([dark[..., 0] * 62 // 100, dark[..., 1] * 66 // 100, dark[..., 2] * 45 // 100])
    return ((im.astype(np.uint16) * (255 - water) + dark * water) // 255).astype(np.uint8)

RANK0 = np.load('rank.npy').astype(np.float32)
LEV = {}
for p, suf, f in ((60, '', 1), (30, '_h', 0.5), (15, '_q', 0.25)):
    ims = tuple(grade(cv2.imread('%s%s.png' % (n, suf))) for n in ('base_open', 'base_closed', 'dry'))
    rk = RANK0 if f == 1 else cv2.resize(RANK0, (ims[0].shape[1], ims[0].shape[0]), interpolation=cv2.INTER_AREA)
    LEV[p] = ims + (rk,)
del RANK0

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG3 = (np.dstack([np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

G = (-5.6, 35.97)
CAM = [
    (0.0, -5.55, 36.0, 130), (2.4, -5.55, 36.0, 150),
    (4.0, 14, 37.5, 24), (24.0, 14.5, 37.5, 25),
    (25.0, 14, 38.5, 30), (29.0, 14, 38.5, 31),
    (30.0, 20.6, 36.4, 62), (33.5, 20.6, 36.4, 66),
    (34.5, 15, 37.5, 23), (48.5, 15, 37.5, 25),
    (49.6, -5.55, 36.0, 120), (51.4, -5.55, 36.0, 125),
    (54.0, 14, 37.5, 24), (58.5, 14, 37.5, 25),
]

def warp(img, p, cam, interp=cv2.INTER_LINEAR, border=(40, 22, 8)):
    clon, clat, z = cam
    s = z / p
    M = np.float32([[s, 0, 540 + (L0 - clon) * z], [0, s, 960 - (B1 - clat) * z]])
    return cv2.warpAffine(img, M, (W, H), flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=border)

def closed_amt(t):
    if t < 2.0: return 0.0
    if t < 2.6: return ease((t - 2.0) / 0.6)
    if t < 50.5: return 1.0
    if t < 51.0: return 1 - ease((t - 50.5) / 0.5)
    return 0.0

LMAX = 0.965
def dry_level(t):
    if t < 10.4: return 0.0
    if t < 24.0: return LMAX * ((t - 10.4) / 13.6) ** 0.85
    if t < 51.2: return LMAX
    if t < 55.6: return LMAX * (1 - ease((t - 51.2) / 4.4))
    return 0.0

def map_frame(t, cam):
    z = cam[2]
    p = 60 if z > 40 else (30 if z > 19 else 15)
    op, cl, dr, rk = LEV[p]
    c = closed_amt(t)
    if c <= 0.001: img = warp(op, p, cam)
    elif c >= 0.999: img = warp(cl, p, cam)
    else: img = cv2.addWeighted(warp(op, p, cam), 1 - c, warp(cl, p, cam), c, 0)
    L = dry_level(t)
    if L > 0.0005:
        R = warp(rk, p, cam, border=2.0)
        a = np.clip((L - R) / 0.012, 0, 1)
        D = warp(dr, p, cam)
        # hypersaline tint of remaining water
        salty = ramp(L, 0.55, 0.4) * 0.45
        wmask = ((R >= L) & (R <= 1.0)).astype(np.float32) * salty
        tint = np.array([120, 150, 60], np.float32)
        img = img.astype(np.float32)
        img = img * (1 - wmask[..., None]) + tint * wmask[..., None]
        img = (img * (1 - a[..., None]) + D.astype(np.float32) * a[..., None]).astype(np.uint8)
    return cv2.multiply(img, VIG3, scale=1 / 255)

CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.7, "*SUPPRIMER* LE DÉTROIT|DE *GIBRALTAR*"),
 (2.7, 5.6, "LA MÉDITERRANÉE EST|*COUPÉE* DE L'ATLANTIQUE"),
 (5.6, 8.0, "PROBLÈME : ELLE *S'ÉVAPORE*"), (8.0, 10.4, "2 À 3 FOIS PLUS QU'ELLE|NE *REÇOIT* D'EAU"),
 (10.4, 13.6, "EN *1 000 ANS* ENVIRON…"), (13.6, 17.0, "ELLE SERAIT|PRESQUE *À SEC*"),
 (17.0, 19.3, "MARSEILLE, VENISE,|ALEXANDRIE…"), (19.3, 21.6, "À DES *KILOMÈTRES*|DE L'EAU"),
 (21.6, 23.6, "CORSE, SICILE, CRÈTE…"), (23.6, 25.6, "DEVIENNENT|DES *MONTAGNES*"),
 (25.6, 28.0, "AU FOND : UN|*DÉSERT DE SEL*"), (28.0, 30.5, "À *5 KM* SOUS LE|NIVEAU DE LA MER"),
 (30.5, 32.6, "ET TOUTE|CETTE *EAU* ?"), (32.6, 35.0, "LES OCÉANS MONTERAIENT|D'ENVIRON *10 M*"),
 (35.0, 37.2, "LE BASSIN DEVIENT"), (37.2, 39.5, "UNE *FOURNAISE*"),
 (39.5, 41.6, "LE PLUS *FOU* ?"), (41.6, 44.0, "C'EST *DÉJÀ ARRIVÉ*"),
 (44.0, 46.3, "IL Y A *5,96 MILLIONS*|D'ANNÉES"), (46.3, 48.5, "SEL : JUSQU'À *1 KM*|D'ÉPAISSEUR"),
 (48.5, 50.6, "BON… JE LE|*REMETS* ?"),
 (50.6, 53.0, "L'*ATLANTIQUE*|SE DÉVERSE…"), (53.0, 56.0, "TOUT SE REMPLIT EN|*QUELQUES MOIS À 2 ANS*"),
 (56.0, 58.5, "COMME IL Y A|*5,33 MILLIONS D'ANNÉES*"),
]

PORTS = [("Marseille", 5.37, 43.30), ("Venise", 12.33, 45.44), ("Barcelone", 2.17, 41.39), ("Alexandrie", 29.92, 31.20), ("Athènes", 23.64, 37.94)]
ISLES = [("Corse", 9.05, 42.15), ("Sardaigne", 9.0, 40.0), ("Sicile", 14.1, 37.55), ("Crète", 24.9, 35.25), ("Chypre", 33.1, 35.05), ("Majorque", 2.95, 39.6)]
ORANGE = (1.0, 0.58, 0.2)

def wavy_up(cr, x, y, h, ph, a):
    if a <= 0: return
    cr.save(); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for lw, c in ((10, (0.03, 0.05, 0.15, 0.5 * a)), (5, (0.85, 0.95, 1.0, a))):
        cr.set_line_width(lw); cr.set_source_rgba(*c)
        for k in range(21):
            u = k / 20
            px = x + math.sin(u * 9 + ph) * 9; py = y - u * h
            (cr.move_to if k == 0 else cr.line_to)(px, py)
        cr.stroke()
        cr.move_to(x - 14, y - h + 14); cr.line_to(x + math.sin(9 + ph) * 9, y - h - 4); cr.line_to(x + 14, y - h + 14); cr.stroke()
    cr.restore()

def overlay(cr, t, cam):
    a = life(t, 0.0, 2.7, 0.3)
    if a > 0:
        big_text(cr, 540, 300, parse("ET SI ON *SUPPRIMAIT*"), 64, a)
        big_text(cr, 540, 380, parse("*LE DÉTROIT DE GIBRALTAR* ?"), 64, a)
    # highlight strait
    a = life(t, 0.25, 2.5, 0.3)
    strait = [(-5.95, 36.12), (-5.3, 36.12), (-5.2, 35.92), (-5.32, 35.78), (-5.95, 35.82)]
    dashed_outline(cr, strait, cam, a, t, (0.95, 0.55, 0.2, 0.45))
    kx, ky = 540, 1130
    key(cr, kx, ky, "SUPPR", life(t, 0.6, 2.5, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.5:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1500 + (ky + 10 - 1500) * u, life(t, 0.9, 2.5, 0.2))
    gx, gy = geo2s(-5.6, 36.0, cam)
    tag(cr, gx, gy - 110, "détroit : 14 km de large", life(t, 0.4, 2.0), size=30)
    # cut-off
    a = life(t, 3.4, 5.8)
    if a > 0:
        cross(cr, gx, gy, a, 26)
        tag(cr, gx + 30, gy - 80, "Atlantique", a, ic='1f30a', size=28, anchor='l')
    # evaporation
    a = life(t, 5.6, 13.0, 0.4)
    if a > 0:
        draw_icon(cr, '2600', 860, 470, 150, a)
        spots = [(4, 39), (8, 37.5), (17, 35), (22, 34), (28, 33.5), (14, 41.5), (33, 34.0), (0, 37.0), (19, 38.5)]
        for k, (lo, la) in enumerate(spots):
            x, y = geo2s(lo, la, cam)
            ph = (t * 1.2 + k * 0.37) % 1.0
            wavy_up(cr, x, y - ph * 60, 70, t * 4 + k, a * math.sin(ph * math.pi))
        tag(cr, 540, 600, "évaporation > pluie + fleuves (×2 à 3)", life(t, 7.8, 13.0), size=28)
    # year counter
    a = life(t, 10.6, 24.6)
    if a > 0:
        yrs = int(round(1000 * dry_level(t) / LMAX / 10) * 10)
        tag(cr, 540, 520, "an %s" % format(yrs, ',').replace(',', ' '), a, ic='23f3', size=44)
    # ports
    for k, (n, lo, la) in enumerate(PORTS):
        x, y = geo2s(lo, la, cam)
        aa = life(t, 17.0 + k * 0.2, 21.8)
        pin(cr, x, y, aa); tag(cr, x, y - 80, n, aa, ic='2693', size=26)
    # islands
    for k, (n, lo, la) in enumerate(ISLES):
        x, y = geo2s(lo, la, cam)
        aa = life(t, 21.8 + k * 0.18, 25.8)
        draw_icon(cr, '1f3d4', x, y, 56, aa); tag(cr, x, y + 58, n, aa, size=26)
    # calypso
    a = life(t, 25.8, 30.8)
    if a > 0:
        x, y = geo2s(21.13, 36.57, cam)
        pin(cr, x, y, a); tag(cr, x, y - 90, "Fosse Calypso · −5 109 m", a, ic='1f9c2', size=30)
        tag(cr, 540, 520, "désert de sel", life(t, 26.0, 30.8), ic='1f9c2', size=36)
    # sea level
    a = life(t, 30.7, 35.2)
    if a > 0:
        tag(cr, 540, 500, "3,75 millions de km³ d'eau", a, ic='1f4a7', size=32)
        tag(cr, 540, 600, "≈ +10 m pour les océans (calcul)", ramp(t, 32.7) * a, ic='1f30a', size=30)
    # furnace
    a = life(t, 35.2, 39.7)
    if a > 0:
        x, y = geo2s(18, 34.5, cam)
        draw_icon(cr, '1f321', x, y, 120 + 10 * math.sin(t * 6), a)
        draw_icon(cr, '2600', x + 120, y - 60, 90, a)
        tag(cr, 540, 520, "désert brûlant, très bas sous le niveau de la mer", a, size=24)
    # history
    a = life(t, 41.7, 48.6)
    if a > 0:
        tag(cr, 540, 500, "crise messinienne", a, ic='23f3', size=36)
        tag(cr, 540, 600, "≈ 5,96 → 5,33 millions d'années", ramp(t, 44.0) * a, size=28)
        tag(cr, 540, 690, "couches de sel jusqu'à 1 km", ramp(t, 46.4) * a, ic='1f9c2', size=28)
    # ctrl+z
    key(cr, kx, ky, "CTRL + Z", life(t, 48.8, 51.4, 0.25), pressed=life(t, 50.2, 50.6, 0.1))
    if 49.0 < t < 51.4:
        u = ease((t - 49.0) / 0.9)
        cursor(cr, 920 + (kx + 60 - 920) * u, 1560 + (ky + 10 - 1560) * u, life(t, 49.0, 51.4, 0.2))
    # flood
    a = life(t, 50.6, 56.2)
    if a > 0:
        arrow(cr, [(-12, 36.2), (-8, 36.0), (-5.4, 35.98), (-2, 36.4), (3, 37.5)], cam, ease((t - 50.7) / 1.4), a, CYAN, 26)
        tag(cr, 540, 520, "jusqu'à +10 m par jour", life(t, 52.8, 56.2), ic='1f30a', size=34)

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
