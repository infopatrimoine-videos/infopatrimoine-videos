import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess
cv2.setNumThreads(2)
W, H, FPS = 1080, 1920, 30
L0, B1 = -90, 75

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
    LEV[p] = tuple(grade(cv2.imread('%s%s.png' % (n, suf))) for n in ('base', 'sea', 'green'))
MASK = cv2.imread('mask.png', 0)
REG = json.load(open('regions_sel.json'))
SAH, AMZ = REG['SAHARA'], REG['AMAZON BASIN']

yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
VIG3 = (np.dstack([np.clip(1.0 - 0.55 * r ** 2.2, 0.35, 1.0)] * 3) * 255 * 0.93).astype(np.uint8)
del yy, xx, r

CAM = [
    (0.0, 8, 22, 18), (2.6, 10, 22, 21), (9.3, 10, 22, 22),
    (10.6, -26, 6, 12.5), (26.2, -26, 6, 13),
    (27.2, -52, 17, 17), (36.6, -50, 17, 18),
    (37.6, 10, 21, 21), (45.6, 10, 21, 22),
    (46.6, 17.8, 16.8, 55), (50.0, 17.8, 16.8, 60),
    (50.8, 10, 22, 21), (55.0, 10, 22, 22),
]

def warp(img, p, cam):
    clon, clat, z = cam
    s = z / p
    M = np.float32([[s, 0, 540 + (L0 - clon) * z], [0, s, 960 - (B1 - clat) * z]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(40, 22, 8))

def state(t):
    """returns list of (layer_index, weight) or ('sweep', u)"""
    if t < 2.0: return [(0, 1)]
    if t < 2.9: return ('sweep', (t - 2.0) / 0.9)
    if t < 38.0: return [(1, 1)]
    if t < 38.8: u = ease((t - 38.0) / 0.8); return [(1, 1 - u), (2, u)]
    if t < 50.0: return [(2, 1)]
    if t < 50.6: u = ease((t - 50.0) / 0.6); return [(2, 1 - u), (1, u)]
    if t < 52.6: return [(1, 1)]
    if t < 53.0: u = ease((t - 52.6) / 0.4); return [(1, 1 - u), (0, u)]
    return [(0, 1)]

MASKS = {}
def map_frame(t, cam):
    z = cam[2]
    p = 60 if z > 40 else (30 if z > 19 else (15 if z > 9.5 else 7.5))
    L = LEV[p]
    st = state(t)
    if isinstance(st, tuple):
        u = st[1]
        a = warp(L[0], p, cam); b = warp(L[1], p, cam)
        if p not in MASKS: MASKS[p] = MASK if p == 60 else cv2.resize(MASK, (L[0].shape[1], L[0].shape[0]), interpolation=cv2.INTER_AREA)
        m = warp(MASKS[p], p, cam).astype(np.float32) / 255
        sx, _ = geo2s(-17 + u * 52, 0, cam)
        rx = np.clip((sx - np.arange(W, dtype=np.float32)) / 140.0 + 0.5, 0, 1)[None, :]
        al = (m * rx)[..., None]
        img = (a * (1 - al) + b * al).astype(np.uint8)
    elif len(st) == 1:
        img = warp(L[st[0][0]], p, cam)
    else:
        (i, wi), (j, wj) = st
        img = cv2.addWeighted(warp(L[i], p, cam), wi, warp(L[j], p, cam), wj, 0)
    return cv2.multiply(img, VIG3, scale=1 / 255)

CAPS = [
 (0.2, 1.3, "JE VIENS DE"), (1.3, 2.7, "*SUPPRIMER* LE SAHARA"),
 (2.7, 5.0, "À LA PLACE : UNE MER DE|*9,2 MILLIONS DE KM²*"), (5.0, 7.2, "LA TAILLE DES|*ÉTATS-UNIS*"),
 (7.2, 9.5, "*2,5 À 4 MILLIONS*|D'HABITANTS À DÉMÉNAGER"),
 (9.5, 11.3, "*PREMIER* PROBLÈME"), (11.3, 13.8, "CHAQUE ANNÉE, LE VENT EMPORTE|*182 MILLIONS DE TONNES*"),
 (13.8, 16.6, "DE POUSSIÈRE AU-DESSUS|DE L'*ATLANTIQUE*"),
 (16.6, 19.2, "*27,7 MILLIONS DE TONNES*|RETOMBENT SUR L'AMAZONIE"), (19.2, 22.0, "AVEC *22 000 TONNES*|DE PHOSPHORE"),
 (22.0, 24.2, "UN *ENGRAIS* NATUREL"), (24.2, 26.6, "SANS SAHARA,|L'AMAZONIE *S'APPAUVRIT*"),
 (26.6, 28.2, "*DEUXIÈME* PROBLÈME"), (28.2, 30.8, "CETTE POUSSIÈRE SÈCHE|*FREINE* LES OURAGANS"),
 (30.8, 33.6, "ANNÉES POUSSIÉREUSES =|*MOINS* D'OURAGANS"), (33.6, 36.0, "SANS ELLE…|*PLUS* D'OURAGANS ?"),
 (36.0, 38.0, "LE PLUS *FOU* ?"), (38.0, 40.6, "LE SAHARA ÉTAIT|*VERT*"), (40.6, 43.4, "IL Y A *11 000*|À *5 000 ANS*"),
 (43.4, 46.0, "AVEC LE *MÉGA-TCHAD*,|LE PLUS GRAND LAC D'AFRIQUE"),
 (46.0, 48.4, "ET LA POUSSIÈRE QUI|NOURRIT L'AMAZONIE…"), (48.4, 50.8, "VIENT D'UN *ANCIEN*|*FOND DE LAC*"),
 (50.8, 55.0, "BON… JE LE|*REMETS* ?"),
]

DUST = [(9, 19), (0, 19), (-12, 16), (-25, 13), (-40, 8), (-52, 2), (-60, -3)]
TAN = (0.93, 0.76, 0.50)
rng = np.random.default_rng(7)
PART = [(rng.random(), rng.normal(0, 1.6), rng.normal(0, 1.2), rng.uniform(3, 7)) for _ in range(260)]

def path_pt(pts, u):
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    L = sum(seg) * u; acc = 0
    for i, s in enumerate(seg):
        if acc + s >= L:
            k = (L - acc) / s
            return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k)
        acc += s
    return pts[-1]

def dust_cloud(cr, t, cam, a, reach=1.0):
    if a <= 0: return
    for (ph, ox, oy, rad) in PART:
        u = (ph + t * 0.09) % 1.0
        if u > reach: continue
        lo, la = path_pt(DUST, u)
        x, y = geo2s(lo + ox * (0.4 + u), la + oy * (0.4 + u), cam)
        fade = math.sin(min(1, u / max(reach, 1e-3)) * math.pi) ** 0.5
        cr.arc(x, y, rad * (0.8 + u), 0, 2 * math.pi)
        cr.set_source_rgba(*TAN, 0.55 * a * fade); cr.fill()

def spin_icon(cr, name, x, y, size, ang, a):
    if a <= 0: return
    cr.save(); cr.translate(x, y); cr.rotate(ang); draw_icon(cr, name, 0, 0, size, a); cr.restore()

def overlay(cr, t, cam):
    a = life(t, 0.0, 2.7, 0.3)
    if a > 0:
        big_text(cr, 540, 300, parse("ET SI ON *SUPPRIMAIT*"), 66, a)
        big_text(cr, 540, 382, parse("*LE SAHARA* ?"), 66, a)
    a = life(t, 0.25, 2.9, 0.3)
    dashed_outline(cr, SAH, cam, a, t, (0.95, 0.55, 0.2, 0.45))
    kx, ky = 540, 1130
    key(cr, kx, ky, "SUPPR", life(t, 0.6, 2.6, 0.25), pressed=life(t, 1.75, 2.15, 0.1))
    if 0.9 < t < 2.6:
        u = ease((t - 0.9) / 0.8)
        cursor(cr, 900 + (kx + 30 - 900) * u, 1500 + (ky + 10 - 1500) * u, life(t, 0.9, 2.6, 0.2))
    # size + people
    tag(cr, 540, 540, "≈ la taille des États-Unis", life(t, 3.0, 7.4), ic='1f30a', size=34)
    a = life(t, 7.2, 9.7)
    tag(cr, 540, 540, "2,5 à 4 millions d'habitants", a, ic='1f465', size=34)
    tag(cr, 540, 635, "11 pays touchés", a, size=28)
    # dust
    a = life(t, 11.0, 26.8, 0.5)
    if a > 0:
        reach = ease((t - 11.2) / 3.0) if t < 24.2 else 1.0
        fade = 1 - 0.75 * ramp(t, 24.4, 1.0)
        dust_cloud(cr, t, cam, a * fade, reach)
        arrow(cr, DUST, cam, reach, a * fade * 0.9, TAN, 16)
        x, y = geo2s(2, 24, cam)
        tag(cr, x - 60, y - 70, "182 Mt de poussière / an", life(t, 11.6, 16.8), ic='1f32a', size=28)
        aa = life(t, 16.4, 26.8)
        if aa > 0:
            cr.save(); geo_path(cr, AMZ, cam, True)
            cr.set_source_rgba(0.3, 0.85, 0.4, 0.25 * aa * (1 - 0.6 * ramp(t, 24.4, 1.0))); cr.fill_preserve()
            cr.set_source_rgba(1, 1, 1, aa); cr.set_line_width(3); cr.set_dash([12, 8], -t * 30); cr.stroke(); cr.restore()
            x, y = geo2s(-62, -4, cam)
            draw_icon(cr, '1f333', x, y, 90, aa)
            tag(cr, x - 70, y + 95, "Amazonie : 27,7 Mt / an", aa, size=28, anchor='l')
        tag(cr, 540, 470, "22 000 t de phosphore / an", life(t, 19.2, 24.4), ic='1f4a7', size=32)
        tag(cr, 540, 565, "≈ ce que la pluie emporte du sol", life(t, 20.3, 24.4), size=26)
        if t > 24.2:
            x, y = geo2s(-62, -4, cam)
            cross(cr, x, y, ramp(t, 24.6, 0.4) * a, 40)
    # hurricanes
    a = life(t, 27.0, 37.0, 0.4)
    if a > 0:
        more = ramp(t, 33.6, 1.2)
        dust_cloud(cr, t + 3, cam, a * (1 - more) * 0.9, 1.0)
        spots = [(-45, 14, 0), (-60, 19, 0.2), (-72, 24, 0.4), (-38, 11, 0.6), (-55, 26, 0.8), (-80, 28, 1.0)]
        for k, (lo, la, d) in enumerate(spots):
            x, y = geo2s(lo, la, cam)
            n_on = 2 if t < 33.6 else 6
            if k < n_on:
                aa = ramp(t, 28.4 + d if k < 2 else 33.8 + d * 0.8, 0.4) * a
                sz = (70 if k < 2 else 70 + 40 * more) * (0.75 if t < 33.6 else 1)
                spin_icon(cr, '1f300', x, y, sz, -t * 3 - k, aa)
        tag(cr, 540, 470, "85 % des grands ouragans", life(t, 28.6, 33.4), ic='1f300', size=31)
        tag(cr, 540, 565, "naissent d'ondes venues d'Afrique", life(t, 28.9, 33.4), size=27)
        tag(cr, 540, 470, "hypothèse : saisons plus actives", life(t, 33.8, 37.0), ic='1f300', size=29)
    # green sahara
    a = life(t, 38.2, 46.2)
    if a > 0:
        tag(cr, 540, 470, "Sahara vert · 11 000 → 5 000 ans", a, ic='23f3', size=31)
        for k, (ic, lo, la) in enumerate((('1f99b', 22, 19), ('1f992', 3, 18), ('1f333', -5, 22), ('1f333', 12, 25))):
            x, y = geo2s(lo, la, cam)
            draw_icon(cr, ic, x, y, 80, life(t, 39.0 + k * 0.25, 46.2))
        x, y = geo2s(17, 15.5, cam)
        aa = life(t, 43.4, 46.2)
        pin(cr, x, y, aa); tag(cr, x, y - 85, "lac Méga-Tchad", aa, size=28)
    # bodele
    a = life(t, 46.6, 50.8)
    if a > 0:
        x, y = geo2s(17.8, 16.9, cam)
        pin(cr, x, y, a); tag(cr, x, y - 90, "dépression du Bodélé (Tchad)", a, size=28)
        tag(cr, 540, 470, "1re source de poussière au monde", life(t, 47.0, 50.8), ic='1f32a', size=30)
    # ctrl+z
    key(cr, kx, ky, "CTRL + Z", life(t, 51.0, 55.2, 0.25), pressed=life(t, 52.4, 52.8, 0.1))
    if t > 51.2:
        u = ease((t - 51.2) / 0.9)
        cursor(cr, 920 + (kx + 60 - 920) * u, 1560 + (ky + 10 - 1560) * u, ramp(t, 51.2, 0.2))
    a = ramp(t, 52.8, 0.3) * (1 - ramp(t, 54.2, 0.5))
    dashed_outline(cr, SAH, cam, a, t, (0.3, 0.9, 0.4, 0.25))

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
