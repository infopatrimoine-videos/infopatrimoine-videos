"""Formats courts NeuroneSat : python3 geo.py FORMAT N infos | planche | vid 0|1 out.mp4 | son v.mp4 out.mp4 S
FORMAT = zoom ville vraifaux grand intrus manquant trajet frontiere. Données : episodes.json"""
import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess, os
cv2.setNumThreads(1); W, H, FPS = 1080, 1920, 30
os.chdir(os.path.dirname(os.path.abspath(__file__)))
src = open('helpers.py').read(); _i = src.index('# ---------------- drawing helpers')
exec(src[:src.index('# camera keys')] + src[_i:src.index('def draw_caption')])
DATA = json.load(open('episodes.json')); F, N = sys.argv[1], int(sys.argv[2])
EP = next(e for e in DATA[F] if e['num'] == N); RECIT = F in ('trajet', 'frontiere'); IT = EP['items']; n = len(IT)
A = '/home/claude/assets/'; ROUGE, JAUNE, VERT, ORANGE = (1, .25, .28), (1, .82, .20), (.45, .92, .35), (1, .52, .15)
#            question, réponse, titre 1, titre 2, sous-titre, fin
CF = {'zoom': (11, 3.2, 'ZOOM', '*ARRIÈRE*', 'TROUVE LE PAYS LE PLUS TÔT POSSIBLE', 'QUEL EST *TON SCORE* ?'),
 'ville': (5, 3.6, 'DEVINE', '*LA VILLE*', '6 VILLES VUES DE L’ESPACE, LA NUIT', 'COMBIEN *DE VILLES* ?'),
 'vraifaux': (5.5, 4, 'VRAI OU', '*FAUX ?*', 'SPÉCIAL GÉOGRAPHIE', 'COMBIEN DE *BONNES RÉPONSES* ?'),
 'grand': (5, 5.5, 'LEQUEL EST', '*LE PLUS GRAND ?*', 'LES CARTES TE TROMPENT', 'COMBIEN DE *BONNES RÉPONSES* ?'),
 'intrus': (6, 3.8, 'TROUVE', "*L'INTRUS*", '4 PAYS, UN SEUL INTRUS', "COMBIEN *D'INTRUS* ?"),
 'manquant': (5, 2.8, 'QUEL PAYS', '*A DISPARU ?*', '6 PAYS  ·  5 SECONDES CHACUN', 'COMBIEN DE *PAYS* ?'),
 'trajet': (0, 0), 'frontiere': (0, 0)}[F]
Q, R = CF[:2]; RD = Q + R
# voix off : si voix/FORMAT-NN.json existe (voixgeo.py caler), les durées suivent la voix ; POSE = [morceau, instant dans la vidéo]
VX = json.load(open(f'voix/{F}-{N:02d}.json')) if os.path.exists(f'voix/{F}-{N:02d}.json') else None; POSE = []
def dv(c): return VX[c][1] - VX[c][0]
QS, RS = [Q] * n, [R] * n; FINALE = 4.5
if VX:
    FINALE = max(3.6, dv('fin') + .9)
    if RECIT:
        for q, s_ in enumerate(IT): s_['d'] = round(max(3.2, .3 + dv(str(q)) + (.45 if q else .25)), 2)
if RECIT:
    DEB = [0]
    for s in IT: DEB.append(DEB[-1] + s['d'])
    TF = DEB[-1]; T0 = 0
    if VX: POSE = [[str(q), DEB[q] + (.3 if q else .1)] for q in range(n)]
else:
    T0 = 2.4
    if VX:  # affirmation lue, puis PAUSE secondes pour réfléchir, puis réponse
        T0 = max(2.4, dv('intro') + .35); lu = sum(.15 + dv(f'{q}q') + .1 + dv(f'{q}r') + .75 for q in range(n)); PAUSE = min(3.5, (59.4 - T0 - FINALE - lu) / n); assert PAUSE > 2, ('texte trop long', PAUSE)
        QS = [.15 + dv(f'{q}q') + PAUSE for q in range(n)]; RS = [.1 + dv(f'{q}r') + .75 for q in range(n)]
    DEB = [T0]
    for q in range(n): DEB.append(DEB[-1] + QS[q] + RS[q])
    TF = DEB[-1]
    if VX: POSE = [['intro', .1]] + [p for q in range(n) for p in ([f'{q}q', DEB[q] + .15], [f'{q}r', DEB[q] + QS[q] + .1])]
if VX: POSE.append(['fin', TF + .25])
T = TF + FINALE
# ---------- image satellite : pyramide déjà étalonnée, faite une seule fois ----------
def grade(im):
    b, g, r = [c.astype(np.int16) for c in cv2.split(im)]
    w = np.clip((b - r - 15) * 6, 0, 255).astype(np.uint8); w = cv2.GaussianBlur(w, (0, 0), 2)[..., None].astype(np.uint16)
    d = im.astype(np.uint16); d = np.dstack([d[..., 0] * 62 // 100, d[..., 1] * 66 // 100, d[..., 2] * 45 // 100])
    return ((im.astype(np.uint16) * (255 - w) + d * w) // 255).astype(np.uint8)
def pyramide():
    if os.path.exists(A + 'bm.ok'): return
    s = cv2.imread('/home/claude/dl/9e8029.jpg'); o = np.empty_like(s)
    for y in range(0, 10800, 600):
        a, b = max(0, y - 10), min(10800, y + 610); o[y:y + 600] = grade(s[a:b])[y - a:y - a + 600]
    for st in (1, 2, 4, 8): np.save(f'{A}bm{st}.npy', o if st == 1 else cv2.resize(o, (21600 // st, 10800 // st), interpolation=cv2.INTER_AREA))
    open(A + 'bm.ok', 'w').close()
pyramide(); PY = {s: np.load(f'{A}bm{s}.npy', mmap_mode='r') for s in (1, 2, 4, 8)}
class Cam:
    def __init__(s, lon, lat, z, cx=540, cy=800, k=None):
        s.lon, s.lat, s.z, s.cx, s.cy = lon, lat, z, cx, cy; s.k = k or max(.35, math.cos(math.radians(lat)))
    def xy(s, lon, lat):
        d = np.asarray(lon, float) - s.lon; d = d - 360 * np.round(np.mean(d) / 360); return s.cx + d * s.z * s.k, s.cy - (np.asarray(lat, float) - s.lat) * s.z
def vue(c):
    st = next((q for q in (8, 4, 2) if 60 / q >= c.z * .95), 1); p = 60 / st; S = PY[st]; h, w = S.shape[:2]; zx = c.z * c.k
    c0 = math.floor((c.lon - c.cx / zx + 180) * p) - 2; r0 = math.floor((90 - c.lat - c.cy / c.z) * p) - 2
    nc = math.ceil(W / zx * p) + 5; nr = math.ceil(H / c.z * p) + 5; rr = np.arange(r0, r0 + nr); a, b = max(r0, 0), min(r0 + nr, h)
    m = c0 % w; sub = S[a:b, m:m + nc] if m + nc <= w else S[a:b][:, np.arange(c0, c0 + nc) % w]
    sub = np.ascontiguousarray(sub)
    if a > r0 or b < r0 + nr: sub = cv2.copyMakeBorder(sub, a - r0, r0 + nr - b, 0, 0, cv2.BORDER_CONSTANT, value=(34, 17, 5))
    fx, fy = zx / p, c.z / p; ox, oy = (c0 + .5) / p - 180, 90 - (r0 + .5) / p
    return cv2.warpAffine(sub, np.float32([[fx, 0, c.cx - (c.lon - ox) * zx], [0, fy, c.cy - (oy - c.lat) * c.z]]), (W, H), flags=cv2.INTER_LINEAR if fy < 1.3 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
# ---------- pays ----------
G = {f['properties']['ADM0_A3']: f for f in json.load(open(A + 'countries.geojson'))['features']}
def polys(c):
    g = G[c]['geometry']; P = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]; return [[np.array(r, float) for r in p] for p in P]
def ar(r): return abs(np.dot(r[:-1, 0], r[1:, 1]) - np.dot(r[1:, 0], r[:-1, 1])) / 2
LIM = {'JPN': 12, 'NOR': 10, 'PRT': 5, 'ESP': 7, 'PHL': 12, 'NZL': 9, 'CAN': 40, 'DNK': 5, 'GRL': 40, 'USA': 30, 'IDN': 40}; GA = {}
def garde(c):
    if c not in GA:
        P = polys(c); a = [ar(p[0]) for p in P]; m = P[int(np.argmax(a))][0]; c0 = (m.min(0) + m.max(0)) / 2
        GA[c] = [p for p, x in zip(P, a) if p[0] is m or np.hypot(*((p[0].min(0) + p[0].max(0)) / 2 - c0)) < LIM.get(c, 8) or (m.min(0) - 1 < p[0].mean(0)).all() and (p[0].mean(0) < m.max(0) + 1).all()]
    return GA[c]
def boite(c):
    P = garde(c); q = np.vstack([p[0] for p in P if ar(p[0]) > .004 * max(ar(k[0]) for k in P)]); return q.min(0), q.max(0)
def cadre(c, w, h, zmax=170, **k):
    a, b = boite(c); lo, la = (a + b) / 2; kk = max(.35, math.cos(math.radians(la))); d = b - a; return Cam(lo, la, min(w / (d[0] * kk), h / d[1], zmax), **k)
def nom(c): return {'CZE': 'Tchéquie', 'COD': 'RD Congo', 'COG': 'Congo', 'CAF': 'Centrafrique', 'BIH': 'Bosnie-Herz.', 'ARE': 'Émirats', 'MKD': 'Macédoine du N.', 'NLD': 'Pays-Bas', 'SSD': 'Soudan du Sud', 'IRL': 'Irlande', 'CHN': 'Chine'}.get(c, G[c]['properties']['NAME_FR'])
def masque(codes, c, tout=False):
    m = np.zeros((H, W), np.uint8)
    for k in codes:
        for p in (polys(k) if tout else garde(k)):
            cv2.fillPoly(m, [np.round(np.clip(np.column_stack(c.xy(r[:, 0], r[:, 1])), -8000, 8000) * 16).astype(np.int32) for r in p], 255, cv2.LINE_AA, 4)
    return m
def melange(a, b, m): m = cv2.cvtColor(m, cv2.COLOR_GRAY2BGR); return cv2.add(cv2.multiply(a, 255 - m, scale=1 / 255), cv2.multiply(b, m, scale=1 / 255))
GAIN = {}
def eclaire(im, codes, c, o=0, tout=False):
    """pays en couleur, le reste sombre ; o = ouverture du reste (0 à 1)"""
    m = masque(codes, c, tout); k = tuple(codes)
    if k not in GAIN: GAIN[k] = min(1.28, 175 / max(cv2.mean(im, m)[1], 1))
    g = cv2.cvtColor(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR); s = cv2.addWeighted(im, .22, g, .13, 4)
    if o > 0: s = cv2.addWeighted(s, 1 - o, im, o, 0)
    return melange(s, cv2.convertScaleAbs(im, alpha=GAIN[k], beta=12), m)
def contour(cr, codes, c, col, lw=5, fill=0, tout=False):
    cr.save(); cr.new_path()
    for k in codes:
        for p in (polys(k) if tout else garde(k)):
            for r in p:
                x, y = c.xy(r[:, 0], r[:, 1])
                if np.ptp(y) < 3 and np.ptp(x) < 3 or x.max() < -50 or x.min() > W + 50 or y.max() < -50 or y.min() > H + 50: continue
                for j in range(len(x)): (cr.move_to if j == 0 else cr.line_to)(x[j], y[j])
                cr.close_path()
    cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    if fill: cr.set_source_rgba(*col, fill); cr.fill_preserve()
    if lw > 2:
        for l, a in ((lw + 16, .10), (lw + 8, .20)): cr.set_source_rgba(*col, a); cr.set_line_width(l); cr.stroke_preserve()
    cr.set_source_rgba(*col, 1 if lw > 2 else .55); cr.set_line_width(lw); cr.stroke(); cr.restore()
class Decoupe:
    """pays découpé en projection équivalente (Lambert) : les surfaces sont justes entre elles"""
    def __init__(s, c, w, h, col=(1, 1, 1)):
        a, b = boite(c); l0, f0 = np.radians((a + b) / 2)
        def pr(q):
            l, f = np.radians(q[:, 0]) - l0, np.radians(q[:, 1]); k = np.sqrt(2 / (1 + math.sin(f0) * np.sin(f) + math.cos(f0) * np.cos(f) * np.cos(l)))
            return np.column_stack([6371 * k * np.cos(f) * np.sin(l), -6371 * k * (math.cos(f0) * np.sin(f) - math.sin(f0) * np.cos(f) * np.cos(l))])
        P = [[pr(r) for r in p] for p in garde(c)]; q = np.vstack([p[0] for p in P]); mn, mx = q.min(0), q.max(0); d = mx - mn; s.km = max(d[0] / w, d[1] / h); pad = 14
        s.w, s.h = [int(x / s.km) + 2 * pad for x in d]; X, Y = np.meshgrid((np.arange(s.w) - pad) * s.km + mn[0], (np.arange(s.h) - pad) * s.km + mn[1]); Y = -Y
        rho = np.hypot(X, Y) + 1e-9; cc = 2 * np.arcsin(np.clip(rho / 12742, 0, 1)); f = np.arcsin(np.clip(np.cos(cc) * math.sin(f0) + Y * np.sin(cc) * math.cos(f0) / rho, -1, 1))
        l = l0 + np.arctan2(X * np.sin(cc), rho * math.cos(f0) * np.cos(cc) - Y * math.sin(f0) * np.sin(cc)); st = 2 if s.km < 6 else 4; S = PY[st]; p = 60 / st
        u, v = (np.degrees(l) + 180) * p - .5, (90 - np.degrees(f)) * p - .5; x0, y0 = max(0, int(u.min()) - 2), max(0, int(v.min()) - 2)
        im = cv2.remap(np.ascontiguousarray(S[y0:int(v.max()) + 3, x0:int(u.max()) + 3]), (u - x0).astype(np.float32), (v - y0).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        m = np.zeros((s.h, s.w), np.uint8); I = [[np.round(((r - mn) / s.km + pad) * 16).astype(np.int32) for r in g] for g in P]
        for g in I: cv2.fillPoly(m, g, 255, cv2.LINE_AA, 4)
        im = cv2.convertScaleAbs(im, alpha=min(1.28, 175 / max(cv2.mean(im, m)[1], 1)), beta=12); s.im = im; s.m = m; s.I = I; s.col = col; s.fini(col)
    def fini(s, col):
        im, m = s.im.copy(), s.m.copy(); L = [r for g in s.I for r in g if np.ptp(r) > 60]
        cv2.polylines(im, L, True, tuple(int(255 * x) for x in col[::-1]), 5, cv2.LINE_AA, 4); cv2.polylines(m, L, True, 255, 5, cv2.LINE_AA, 4)
        s.a = cv2.cvtColor(m, cv2.COLOR_GRAY2BGR); s.pm = cv2.multiply(im, s.a, scale=1 / 255); s.col = col
    def pose(s, img, cx, cy, km=None, al=1, col=None):
        if al <= 0: return img
        if col and col != s.col: s.fini(col)
        e = s.km / (km or s.km); M = np.float32([[e, 0, cx - s.w * e / 2], [0, e, cy - s.h * e / 2]]); fl = cv2.INTER_AREA if e < .5 else cv2.INTER_LINEAR
        a, p = cv2.warpAffine(s.a, M, (W, H), flags=cv2.INTER_LINEAR), cv2.warpAffine(s.pm, M, (W, H), flags=cv2.INTER_LINEAR)
        if al < 1: a, p = cv2.convertScaleAbs(a, alpha=al), cv2.convertScaleAbs(p, alpha=al)
        return cv2.add(cv2.multiply(img, 255 - a, scale=1 / 255), p)
DC = {}
def dec(c, w, h):
    if (c, w, h) not in DC: DC[c, w, h] = Decoupe(c, w, h)
    return DC[c, w, h]
# ---------- habillage ----------
os.makedirs('flags', exist_ok=True); FLG = {}
def drapeau(c):
    if c not in FLG:
        a2 = G[c]['properties']['ISO_A2_EH'].lower(); f = f'flags/{a2}.png'
        if not os.path.exists(f):
            import cairosvg
            cairosvg.svg2png(bytestring=subprocess.check_output(['curl', '-sfL', 'https://raw.githubusercontent.com/jdecked/twemoji/main/assets/svg/' + '-'.join('%x' % (0x1f1e6 + ord(x) - 97) for x in a2) + '.svg']), write_to=f, output_width=256, output_height=256)
        FLG[c] = cairo.ImageSurface.create_from_png(f)
    return FLG[c]
def flag(cr, c, x, y, s, a=1):
    if a <= 0: return
    cr.save(); cr.translate(x - s / 2, y - s / 2); cr.scale(s / 256, s / 256); cr.set_source_surface(drapeau(c)); cr.paint_with_alpha(min(1, a)); cr.restore()
def titre(cr, y, s, size, t, t0, a=1, maxw=960, x=540):
    if t >= t0: big_text(cr, x, y, parse(s), size, a, 1 + .2 * (1 - ease((t - t0) / .15)), maxw)
def coul(cr, x, y, s, size, col, sc=1):
    font(cr, size); size *= min(1, 960 / cr.text_extents(s)[4])
    big_text(cr, x, y, [(s, False)], size, 1, sc); cr.save(); cr.translate(x, y); cr.scale(sc, sc); font(cr, size); w = cr.text_extents(s)[4]; cr.move_to(-w / 2, 0); cr.set_source_rgb(*col); cr.show_text(s); cr.restore()
def chrono(cr, x, y, r, t):
    k = max(1, math.ceil(Q - t - 1e-6)); f = max(0, 1 - t / Q); q = (t - Q) % 1; col = VERT if k > 3 else JAUNE if k > 1 else ROUGE; s = 1 + .13 * (1 - ease(q / .22))
    cr.save(); cr.translate(x, y); cr.scale(s, s); cr.arc(0, 0, r + 14, 0, 2 * math.pi); cr.set_source_rgba(.02, .04, .12, .82); cr.fill()
    cr.set_line_width(20); cr.arc(0, 0, r - 4, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, .16); cr.stroke(); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.arc_negative(0, 0, r - 4, -math.pi / 2, -math.pi / 2 - 2 * math.pi * f); cr.set_source_rgb(*col); cr.stroke(); cr.restore(); big_text(cr, x, y + r * .40, [(str(k), False)], r * 1.12, 1, s)
def pastilles(cr, i):
    for j in range(n):
        cr.arc(540 + (j - (n - 1) / 2) * 54, 1660, 17 if j == i else 13, 0, 2 * math.pi); cr.set_source_rgba(*(GREEN if j <= i else (1, 1, 1)), 1 if j <= i else .35); cr.fill()
def ombre(cr, y, a=.75):
    g = cairo.LinearGradient(0, y - 180, 0, y + 80); g.add_color_stop_rgba(0, .01, .03, .10, 0); g.add_color_stop_rgba(1, .01, .03, .10, a); cr.set_source(g); cr.rectangle(0, y - 180, W, H - y + 180); cr.fill()
def reponse(cr, c, s, sous, y):
    e = 1 + .35 * (1 - ease(y / .22)); cr.save(); cr.translate(540, 1300); cr.scale(e, e); flag(cr, c, 0, 0, 170); cr.restore(); titre(cr, 1475, f'*{s.upper()}*', 104, y, 0)
    if sous and y > .4: tag(cr, 540, 1565, sous, ramp(y, .4), size=38)
def punaise(cr, x, y, t, col=RED):
    cr.new_path()
    for q in (0, .5):
        f = (t * .9 + q) % 1; cr.new_sub_path(); cr.arc(x, y, 14 + 60 * f, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, .7 * (1 - f)); cr.set_line_width(5); cr.stroke()
    pin(cr, x, y, 1, col, 1.7)
yy, xx = np.mgrid[0:H, 0:W]; _r = np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2); VIG = (np.dstack([np.clip(1 - .5 * _r ** 2.2, .35, 1)] * 3) * 250).astype(np.uint8); del yy, xx, _r
def monde(t, a=1.): im = vue(Cam(5 + 1.2 * t, 15, 13, k=.97)); return im if a >= 1 else cv2.convertScaleAbs(im, alpha=a)
def lerp(a, b, u): return a + (b - a) * u
# ---------- une manche par format : renvoie l'image ----------
def m_zoom(cr, i, x):
    e = IT[i]; c = e['c']; b = cadre(c, 800, 760, 120); k = b.k; z0 = e.get('z', 700)  # départ serré sur le pays (demande de Tomas du 25/12/2026)
    u = min(1, x / (Q - .4)); z = math.exp(lerp(math.log(z0), math.log(b.z), u)); w = (1 / z - 1 / z0) / (1 / b.z - 1 / z0) if b.z != z0 else 1
    C = Cam(lerp(e['de'][0], b.lon, w), lerp(e['de'][1], b.lat, w), z, k=k); im = vue(C)
    if x < Q:  # le pays est délimité dès la question : éclairé, le reste assombri, frontière blanche
        im = eclaire(im, [c], C, .3); contour(cr, [c], C, (1, 1, 1), 4)
        pts = max(1, 10 - int(x / Q * 10)); titre(cr, 1310, 'QUEL EST *CE PAYS* ?', 70, x, 0); chrono(cr, 340, 1480, 100, x)
        coul(cr, 735, 1500, f'{pts} PT' + ('S' if pts > 1 else ''), 100, VERT if pts > 6 else JAUNE if pts > 3 else ROUGE)
    else: y = x - Q; o = ease(y / .35); im = cv2.addWeighted(im, 1 - o, eclaire(im, [c], C, .5), o, 0); contour(cr, [c], C, GREEN, 5, .15 * o); ombre(cr, 1310); reponse(cr, c, nom(c), e.get('s'), y)
    return im
# ville : photo de nuit prise depuis la Station spatiale (NASA), posée à sa vraie place sur la carte (nuit/villes.json)
NUIT = {}
def nuit(e):
    f = e['f']
    if f not in NUIT:
        NUIT.clear(); d = json.load(open('nuit/villes.json'))[f]; im = cv2.imread(f'nuit/{f}.jpg'); h, w = im.shape[:2]; P = np.array(d['p'], float); k = max(.35, math.cos(math.radians(e['pos'][1])))
        U = np.c_[(P[:, 2] - e['pos'][0]) * k, e['pos'][1] - P[:, 3], np.ones(len(P))]; G = np.linalg.lstsq(U, P[:, :2], rcond=None)[0].T  # carte (est, sud en degrés) -> photo
        m = np.zeros((h, w), np.uint8); cv2.rectangle(m, (70, 70), (w - 71, h - 71), 255, -1); m = cv2.blur(cv2.blur(m, (71, 71)), (71, 71)); m3 = cv2.cvtColor(m, cv2.COLOR_GRAY2BGR); pm = cv2.multiply(im, m3, scale=1 / 255)
        py = [(pm, m3)]
        while py[-1][0].shape[1] > 60: py.append(tuple(cv2.resize(q, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA) for q in py[-1]))
        A0 = d['s'] * G[:, :2]; a, S, b = np.linalg.svd(A0); R = a @ b; P0 = b.T @ np.diag(np.log(S)) @ b
        NUIT[f] = dict(G=G, py=py, s=d['s'], c=np.array(d['c'], float), th=math.atan2(R[1, 0], R[0, 0]), P=P0, k=k)
    return NUIT[f]
def m_ville(cr, i, x):
    e = IT[i]; N = nuit(e); G = N['G']; lon, lat = e['pos']; z1 = max(e.get('z', 15), 1125 / (90 + min(0, lat))); t = min(1, max(0, x - Q) / 2.3); u = t * t * (3 - 2 * t); u = .35 * t + .65 * u
    # u : 0 = photo en gros plan, 1 = carte nord en haut. Rotation, échelle et déformation varient ensemble
    w, B = np.linalg.eigh((1 - u) * N['P'] + u * math.log(z1) * np.eye(2)); th = N['th'] * (1 - u) ** 1.5; R = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]]); A = R @ B @ np.diag(np.exp(w)) @ B.T
    zz = (1 + .07 * min(x, Q) / Q) * (1 + .5 * (1 - ease(x / .3))); A = A * lerp(zz, 1, u)
    foc = np.linalg.solve(G[:, :2], N['c'] - G[:, 2]); f = foc * (1 - ease(t / .35)); o = np.array([540., 760 + 40 * u]) - A @ f  # le point visé glisse vers le centre-ville
    # carte
    sc = math.sqrt(abs(np.linalg.det(A))); st = next((q for q in (8, 4, 2) if 60 / q >= sc * .95), 1); p = 60 / st; S = PY[st]; h, wd = S.shape[:2]; I = np.linalg.inv(A)
    co = (I @ (np.array([[0, W, W, 0], [0, 0, H, H]], float) - o[:, None])); LO, LA = lon + co[0] / N['k'], lat - co[1]
    c0, c1 = math.floor((LO.min() + 180) * p) - 2, math.ceil((LO.max() + 180) * p) + 3; r0, r1 = max(0, math.floor((90 - LA.max()) * p) - 2), min(h, math.ceil((90 - LA.min()) * p) + 3)
    m = c0 % wd; sub = S[r0:r1, m:m + c1 - c0] if m + c1 - c0 <= wd else S[r0:r1][:, np.arange(c0, c1) % wd]
    M = A @ np.array([[N['k'] / p, 0], [0, 1 / p]]); q0 = np.array([((c0 + .5) / p - 180 - lon) * N['k'], lat - (90 - (r0 + .5) / p)]); im = cv2.warpAffine(np.ascontiguousarray(sub), np.float32(np.c_[M, A @ q0 + o]), (W, H), flags=cv2.INTER_LINEAR if sc < 80 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    jour = ease((u - .42) / .5) if u > .42 else 0; n = cv2.convertScaleAbs(cv2.cvtColor(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR), alpha=.22); n = cv2.add(n, np.full_like(n, (16, 7, 2))); im = cv2.addWeighted(im, .95 * jour, n, 1 - jour, 0)
    # photo
    D = A @ np.linalg.inv(G[:, :2]); b = o - D @ G[:, 2]; e2 = math.sqrt(abs(np.linalg.det(D))); l = min(len(N['py']) - 1, max(0, int(math.floor(-math.log2(max(e2, 1e-4)))))); al = 1 - ease((u - .72) / .2) if u > .72 else 1
    if al > 0:
        ph, ma = N['py'][l]; F2 = np.float32(np.c_[D * 2 ** l, b]); ph, ma = [cv2.warpAffine(q, F2, (W, H), flags=cv2.INTER_LINEAR) for q in (ph, ma)]
        ph, ma = cv2.convertScaleAbs(ph, alpha=al), cv2.convertScaleAbs(ma, alpha=max(0, 1 - 5 * u))  # le fond noir de la photo s'efface dès le début du recul : seules les lumières restent
        im = cv2.add(cv2.multiply(im, 255 - ma, scale=1 / 255), ph)
    if x < Q: ombre(cr, 1330, .8); tag(cr, 540, 1215, e['i'], ramp(x, .5), size=40); titre(cr, 1330, 'QUELLE EST *CETTE VILLE* ?', 66, x, 0); chrono(cr, 540, 1490, 104, x)
    else:
        if u > .8: C = Cam(lon, lat, z1, cy=800); a = ease((u - .8) / .2) if u < 1 else 1; contour(cr, [e['c']], C, GREEN, 4 * a, .18 * a) if u >= .999 else None; punaise(cr, 540, 760 + 40 * u, x, (.2, .75, .25))
        ombre(cr, 1310); reponse(cr, e['c'], e['n'], nom(e['c']), x - Q)
    return im
def m_vraifaux(cr, i, x):
    e = IT[i]; lo, la, z = e['cam']; C = Cam(lo, la, z * (1 + .06 * x / RD) * (1 + .4 * (1 - ease(x / .3))), cy=690); im = vue(C); cd = e.get('codes', [])
    if cd: im = eclaire(im, cd, C, .35, e.get('tout', False)); contour(cr, cd, C, (1, 1, 1), 4, 0, e.get('tout', False))
    for p in e.get('pins', []): px, py = C.xy(p[0], p[1]); punaise(cr, px, py, x)
    ombre(cr, 1110); y0 = 1150
    for j, l in enumerate(e['q']): titre(cr, y0 + 82 * j, l, 66, x, 0, 1, 980)
    if x < Q: coul(cr, 225, 1512, 'VRAI ?', 76, VERT); coul(cr, 855, 1512, 'FAUX ?', 76, ROUGE); chrono(cr, 540, 1488, 104, x)
    else:
        y = x - Q; coul(cr, 540, 1465, 'VRAI !' if e['r'] else 'FAUX !', 150, VERT if e['r'] else ROUGE, 1 + .35 * (1 - ease(y / .22)))
        for j, l in enumerate(e['e']): titre(cr, 1548 + 60 * j, l, 46, y, .5, 1, 1000)
    return im
def fmt(k): return f'{k:,}'.replace(',', ' ') + ' km²'
def m_grand(cr, i, x):
    e = IT[i]; a, b = dec(e['a'], 700, 440), dec(e['b'], 700, 440); im = monde(i * 9 + x, .28); y = x - Q; g = e['a'] if e['ka'] > e['kb'] else e['b']; na, nb = e.get('na', nom(e['a'])), e.get('nb', nom(e['b']))
    if x < Q:
        s = .6 + .4 * ease(x / .3); im = b.pose(a.pose(im, 540, 610, a.km / s, col=(1, 1, 1)), 540, 1090, b.km / s, col=(1, 1, 1))
        for c, q, yy in ((e['a'], na, 350), (e['b'], nb, 1385)): titre(cr, yy, q.upper(), 62, x, 0, 1, 760)
        titre(cr, 860, 'OU', 60, x, .2); chrono(cr, 540, 1520, 92, x)
    else:
        km = max(a.km, b.km) * 1.0; u = ease(y / .9); v = ease((y - 1.0) / .9); petit, grd = (a, b) if g == e['b'] else (b, a)
        P = {id(a): lerp(610, 830, v), id(b): lerp(1090, 830, v)}
        im = grd.pose(im, 540, P[id(grd)], lerp(grd.km, km, u) * lerp(1, .72, v), col=GREEN); im = petit.pose(im, 540, P[id(petit)], lerp(petit.km, km, u) * lerp(1, .72, v), lerp(1, .72, v), col=(1, 1, 1))
        tag(cr, 540, 330, 'À LA MÊME ÉCHELLE', ramp(y, .1), size=42); ombre(cr, 1390)
        if y > 1.7:
            q = y - 1.7; flag(cr, g, 540, 1290, 130, ramp(q, 0)); titre(cr, 1430, f'*{(na if g == e["a"] else nb).upper()}*', 92, q, 0)
            for yy, q2, k in ((1530, na, e['ka']), (1600, nb, e['kb'])): titre(cr, yy, f'{q2} : {fmt(k)}', 46, q, .3, 1, 980)
    return im
def m_intrus(cr, i, x):
    e = IT[i]; im = monde(i * 9 + x, .28); y = x - Q
    for j, l in enumerate(e['q']): titre(cr, 300 + 78 * j, l, 66, x, 0, 1, 980)
    for j, c in enumerate(e['c']):
        X, Y = 290 + 500 * (j % 2), 610 + 450 * (j // 2); d = dec(c, 390, 300); s = .5 + .5 * ease((x - .12 * j) / .3); bon = c == e['x']
        im = d.pose(im, X, Y, d.km / max(s, .01) / (1 + .12 * ease(y / .3) if y > 0 and bon else 1), 1 if y < 0 or bon else 1 - .65 * ease(y / .4), GREEN if y > 0 and bon else (1, 1, 1)); titre(cr, Y + 208, f'*{nom(c)}*' if y > 0 and bon else nom(c), 44, x, .12 * j, 1 if y < 0 or bon else .6, 470, X)
    if x < Q: chrono(cr, 540, 1480, 104, x)
    else:
        titre(cr, 1420, "L'INTRUS : *" + nom(e['x']).upper() + '*', 72, y, 0)
        for j, l in enumerate(e['e']): titre(cr, 1520 + 62 * j, l, 48, y, .5, 1, 1000)
    return im
TERRE = [c for c in G if c not in ('ATA',)]
def m_manquant(cr, i, x):
    e = IT[i]; c = e['c']; C = cadre(c, 400, 470, 70); C.z = max(C.z, 15) * e.get('z', 1) * (1 + .04 * x / RD) * (1 + .4 * (1 - ease(x / .3))); im = vue(C); m = masque([c], C); y = x - Q; o = ease(y / .4) if y > 0 else 0
    trou = np.full_like(im, (30, 14, 8)); im2 = melange(im, trou, m); im = im2 if o <= 0 else cv2.addWeighted(im2, 1 - o, cv2.convertScaleAbs(im, alpha=1.15, beta=8), o, 0) if o < 1 else melange(im, cv2.convertScaleAbs(im, alpha=1.2, beta=10), m)
    contour(cr, vois(C), C, (1, 1, 1), 2); contour(cr, [c], C, GREEN if o else ORANGE, 5, .12 * o)
    pris = []
    for k in sorted(vois(C), key=lambda k: -G[k]['properties']['POP_EST']):
        if k == c: continue
        p = G[k]['properties']; px, py = C.xy(p['LABEL_X'], p['LABEL_Y']); font(cr, 32); s = nom(k); w = cr.text_extents(s)[4]; a, b = boite(k); larg = (b - a)[0] * C.z * C.k
        if larg > w * .75 and w / 2 + 15 < px < W - w / 2 - 15 and 380 < py < 1200 and m[int(py) - 10, int(np.clip(px - w / 2, 0, W - 1)):int(np.clip(px + w / 2, 1, W))].max(initial=0) == 0 and all(abs(py - q[1]) > 42 or abs(px - q[0]) > (w + q[2]) / 2 + 14 for q in pris): pris.append((px, py, w)); big_text(cr, float(px), float(py), [(s, False)], 32, .95)
    if x < Q: coul(cr, 540, 860, '?', 170, ORANGE); ombre(cr, 1290); titre(cr, 1310, 'QUEL PAYS *A DISPARU* ?', 70, x, 0); chrono(cr, 540, 1480, 104, x)
    else: ombre(cr, 1310); reponse(cr, c, nom(c), None, y)
    return im
VO = {}
def vois(C):
    k = (round(C.lon, 1), round(C.lat, 1))
    if k not in VO:
        VO[k] = []
        for c in TERRE:
            if any(-60 < q < W + 60 and -60 < r < H + 60 for p in polys(c) for q, r in zip(*[v[::4] for v in C.xy(p[0][:, 0], p[0][:, 1])])) : VO[k].append(c)
    return VO[k]
# ---------- récits ----------
FL = {}
def fleuve(cr, nm, C):
    if nm not in FL:
        FL[nm] = []
        for f in json.load(open(A + 'r10.json'))['features']:
            if nm in (f['properties'].get('name_en'), f['properties'].get('name')):
                g = f['geometry']; FL[nm] += [np.array(l) for l in (g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']])]
        assert FL[nm], nm
    for lw, col in ((13, (.02, .05, .2)), (8, CYAN)):
        for l in FL[nm]:
            X, Y = C.xy(l[:, 0], l[:, 1]); [(cr.move_to if j == 0 else cr.line_to)(X[j], Y[j]) for j in range(len(X))]
        cr.set_line_width(lw); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_source_rgb(*col); cr.stroke()
# trajets : le tracé suit les vraies routes (itineraire.py), la progression se fait en km de route
if F == 'trajet':
    from itineraire import km as _km
    RT = np.array(EP['trace'], float); IX = EP['ix']; CO = {IX[c] for c in EP.get('coupes', [])}; _d = _km(RT[:-1], RT[1:]); SK = np.r_[0, np.cumsum(_d)]
    _r = _d.copy(); _r[list(CO)] = 0; KR = np.r_[0, np.cumsum(_r)]
    _g = np.arange(0, SK[-1] + 20, 20.); _q = np.exp(-.5 * (np.arange(-24, 25) / 8) ** 2); _q /= _q.sum()
    LIS = np.column_stack([np.convolve(np.pad(np.interp(_g, SK, RT[:, c]), 24, 'edge'), _q, 'valid') for c in (0, 1)])
    ROUTES = []
    for f in json.load(open(A + 'roads.json'))['features']:
        g, p = f['geometry'], f['properties']
        if g and 'Ferry' not in str(p['type']) and p['scalerank'] <= 7:
            for l in (g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]): l = np.array([q[:2] for q in l]); ROUTES.append((l, *l.min(0), *l.max(0)))
def scene(t): j = max(i for i in range(n) if DEB[i] <= t + 1e-6); return j, t - DEB[j]
def avance(j, x):
    a = SK[IX[IT[j - 1]['route']]] if j else 0; b = SK[IX[IT[j]['route']]]; return lerp(a, b, ease((x - .4) / max(1, IT[j]['d'] - 1.2)))
def cible(j, x):
    s = IT[j]
    if 'suivi' in s: p = avance(j, x); lo, la = [float(np.interp(p, _g, LIS[:, c])) for c in (0, 1)]; return lo, la, s['suivi'], max(.35, math.cos(math.radians(la)))
    c = s['cam']; return c[0], c[1], c[2] * (1 + .02 * x / s['d']), c[3] if len(c) > 3 else max(.35, math.cos(math.radians(c[1])))
def camera(j, x):
    b = cible(j, x)
    if j == 0 or x >= 1.5: return Cam(b[0], b[1], max(b[2], 11), k=b[3])
    a = cible(j - 1, IT[j - 1]['d']); u = ease(x / 1.5); z = math.exp(lerp(math.log(a[2]), math.log(b[2]), u))
    if math.hypot(b[0] - a[0], b[1] - a[1]) * min(a[2], b[2]) > 700: z *= 1 - .45 * math.sin(math.pi * u)
    return Cam(lerp(a[0], b[0], u), lerp(a[1], b[1], u), max(z, 11), k=lerp(a[3], b[3], u))
def reseau(im, C):
    """les autres routes de la région, en filigrane"""
    a = min(1, (C.z - 22) / 12) * .30
    if a <= 0: return im
    zx = C.z * C.k; x0, x1, y0, y1 = C.lon - C.cx / zx, C.lon + (W - C.cx) / zx, C.lat - (H - C.cy) / C.z, C.lat + C.cy / C.z
    L = [np.round(np.column_stack([C.cx + (l[:, 0] - C.lon) * zx, C.cy - (l[:, 1] - C.lat) * C.z]) * 8).astype(np.int32) for l, p, q, r, s in ROUTES if p < x1 and r > x0 and q < y1 and s > y0]
    o = im.copy(); cv2.polylines(o, L, False, (235, 235, 235), 2, cv2.LINE_AA, 3); return cv2.addWeighted(o, a, im, 1 - a, 0)
def trajet(cr, C, p):
    q = int(np.searchsorted(SK, p, 'right')) - 1; q = min(q, len(RT) - 2); e = RT[q] + (RT[q + 1] - RT[q]) * min(1, (p - SK[q]) / max(SK[q + 1] - SK[q], 1e-6)); pts = np.vstack([RT[:q + 1], e])
    X, Y = C.cx + (pts[:, 0] - C.lon) * C.z * C.k, C.cy - (pts[:, 1] - C.lat) * C.z; cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for lw, col in ((19, (.03, .05, .15)), (10, JAUNE)):
        cr.new_path(); cr.move_to(X[0], Y[0]); px, py = X[0], Y[0]
        for m in range(1, len(X)):
            if m - 1 in CO: cr.move_to(X[m], Y[m]); px, py = X[m], Y[m]; continue
            if abs(X[m] - px) + abs(Y[m] - py) > 1.5 or m == len(X) - 1 or m in CO: cr.line_to(X[m], Y[m]); px, py = X[m], Y[m]
        cr.set_line_width(lw); cr.set_source_rgb(*col); cr.stroke()
    for c in CO:
        if c < q or c == q:
            cr.save(); cr.new_path(); cr.move_to(X[c], Y[c]); cr.line_to(X[c + 1], Y[c + 1]); cr.set_dash([18, 20]); cr.set_line_width(11); cr.set_source_rgb(*ROUGE); cr.stroke(); cr.restore()
    return float(X[-1]), float(Y[-1]), q
PLACE = {}
def villes(cr, C, p, sauf):
    pris = [(540, 1420, 2000, 330), (540, 230, 2000, 260)] + sauf
    for (lo, la, nm, *_), i in zip(EP['points'], IX):
        if not nm or SK[i] > p + 1 or C.z < 16 and i not in (0, IX[-1]): continue
        x, y = C.cx + (lo - C.lon) * C.z * C.k, C.cy - (la - C.lat) * C.z; font(cr, 36); w = cr.text_extents(nm)[4]
        if not (20 < x < W - 20 and 0 < y < H): continue
        Z = ((x, y - 34), (x, y + 58), (x + w / 2 + 28, y + 12), (x - w / 2 - 28, y + 12)); k0 = PLACE.get(nm, 0)
        for k in sorted(range(4), key=lambda k: k != k0):
            sx, sy = Z[k]
            if w / 2 + 14 < sx < W - w / 2 - 14 and all(abs(sx - a) > (w + c) / 2 + 8 or abs(sy - 12 - b) > (40 + d) / 2 for a, b, c, d in pris):
                cr.new_path(); cr.arc(x, y, 10, 0, 2 * math.pi); cr.set_source_rgb(1, 1, 1); cr.fill_preserve(); cr.set_source_rgb(.03, .05, .15); cr.set_line_width(5); cr.stroke()
                big_text(cr, sx, sy, [(nm, False)], 36); pris.append((sx, sy - 12, w, 40)); PLACE[nm] = k; break
def m_recit(cr, t):
    j, x = scene(t); s = IT[j]; C = camera(j, x); im = vue(C); cd = s.get('codes', []); p = 0
    if F == 'trajet': im = reseau(im, C)
    if cd: im = eclaire(im, cd, C, .55); contour(cr, cd, C, GREEN, 5, .10)
    if s.get('fleuve'): fleuve(cr, s['fleuve'], C)
    sauf = []
    if F == 'trajet' and j: p = avance(j, x); hx, hy, q = trajet(cr, C, p)
    for u in s.get('pins', []):
        o = ramp(x, 1.3)
        if o > 0:
            px, py = C.xy(u[0], u[1]); px, py = float(px), float(py)
            if not (-60 < px < W + 60): continue
            cx = float(np.clip(px, 60 + 11 * len(u[2]), 1020 - 11 * len(u[2]))); punaise(cr, px, py, x); tag(cr, cx, py - 125, u[2], o, size=36); sauf += [(cx, py - 125, 22 * len(u[2]) + 60, 80), (px, py - 40, 70, 100)]
    if F == 'trajet' and j:
        villes(cr, C, p, sauf); cr.new_path(); cr.arc(hx, hy, 17, 0, 2 * math.pi); cr.set_source_rgb(1, 1, 1); cr.fill_preserve(); cr.set_source_rgb(*ORANGE); cr.set_line_width(8); cr.stroke()
    if j == 0:
        for m, l in enumerate(s['t']): titre(cr, 300 + 105 * m, l, 92, x, -1 if m == 0 else 0, 1, 980)
    else:
        tag(cr, 540, 170, EP['court'], 1, size=34); ombre(cr, 1330)
        if s.get('h') and x > .3: coul(cr, 540, 305, s['h'], 66, ORANGE, 1 + .2 * (1 - ease((x - .3) / .15)))
        for m, l in enumerate(s['t']): titre(cr, 1370 + 88 * m, l, 70, x, .5 + .25 * m, 1, 990)
        if F == 'trajet': coul(cr, 540, 1590, f'{int(round(float(np.interp(p, SK, KR)), -1)):,}'.replace(',', ' ') + ' KM', 74, JAUNE)
    cr.set_source_rgba(1, 1, 1, .25); rrect(cr, 240, 1652, 600, 12, 6); cr.fill(); cr.set_source_rgb(*GREEN); rrect(cr, 240, 1652, max(12, 600 * t / TF), 12, 6); cr.fill()
    return im
def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(sf); cr.set_antialias(cairo.ANTIALIAS_BEST); coupe = 9
    if t >= TF:
        x = t - TF; coupe = x; im = monde(90 + x, .42)
        if RECIT: titre(cr, 640, 'ET TOI ?', 130, x, 0); [titre(cr, 810 + 95 * j, l, 74, x, .4, 1, 960) for j, l in enumerate(EP['fin'])]
        else: titre(cr, 640, 'ET TOI ?', 130, x, 0); titre(cr, 810, CF[5], 84, x, .4)
        titre(cr, 1090, 'DIS-LE *EN COMMENTAIRE*', 72, x, 1.1)
        if F == 'ville': tag(cr, 540, 1600, 'Photos de nuit : NASA, Station spatiale', ramp(x, 1.4), size=32)
    elif RECIT: im = m_recit(cr, t)
    elif t < T0:
        im = monde(t); titre(cr, 640, CF[2], 140, t, -1); titre(cr, 810, CF[3], 150, t, -1)
        if t > .4: tag(cr, 540, 980, CF[4], ramp(t, .4), size=40)
        titre(cr, 1150, 'LE DERNIER EST *TRÈS DUR*', 60, t, 1.1)
    else:
        global Q, R, RD
        i = max(q for q in range(n) if DEB[q] <= t + 1e-6); x = t - DEB[i]; Q, R = QS[i], RS[i]; RD = Q + R; coupe = x; im = globals()['m_' + F](cr, i, x); tag(cr, 540, 170, (CF[2] + ' ' + CF[3]).replace('*', '') + f'  ·  {i + 1}/{n}', 1, size=34); pastilles(cr, i)
    im = cv2.multiply(im, VIG, scale=1 / 255)
    if coupe < .12: im = cv2.addWeighted(im, 1, np.full_like(im, 255), .35 * (1 - coupe / .12), 0)
    ov = np.ndarray((H, W, 4), np.uint8, sf.get_data()); a = cv2.cvtColor(255 - ov[..., 3], cv2.COLOR_GRAY2BGR); return cv2.add(cv2.multiply(im, a, scale=1 / 255), ov[..., :3])
def bruitages(f):
    import wave
    sr = 44100; o = np.zeros(int(sr * T) + 3 * sr)
    def put(t0, w): k = max(0, int(t0 * sr)); o[k:k + len(w)] += w
    def son(fr, d, v, dec): q = np.arange(int(sr * d)) / sr; return v * np.exp(-q * dec) * np.sin(2 * np.pi * fr * q) * np.minimum(1, q / .002)
    def souffle(t0, g, v=.22): q = np.arange(int(sr * .3)) / sr; z = np.random.default_rng(g).standard_normal(len(q)); put(t0 - .15, v * np.convolve(z, np.ones(12) / 12, 'same') * np.sin(np.pi * q / .3) ** 2)
    if RECIT:
        for j in range(1, n): souffle(DEB[j] + .3, j, .3); put(DEB[j] + .5, son(660, .3, .2, 14) + son(990, .3, .1, 14))
    else:
        for i in range(n):
            b = DEB[i]; Q = QS[i]; souffle(b, i); k = math.floor(PAUSE if VX else Q)
            for s in range(k): q = b + Q - k + s; h = k - s <= 2; put(q, son(2000 if h else 1500, .09, .42, 55) + son(1000 if h else 750, .09, .3, 45))
            for m, fr in enumerate((784, 1047, 1319)): put(b + Q + .07 * m, son(fr, .9, .26, 5) + son(fr * 2, .9, .07, 8))
    for m, fr in enumerate((523, 659, 784, 1047)): put(TF + .09 * m, son(fr, 1.2, .24, 4))
    with wave.open(f, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(o[:int(sr * T)], -1, 1) * 32767).astype(np.int16).tobytes())
def temps():
    if RECIT: return [DEB[j] + IT[j]['d'] * q for j in range(n) for q in ((.45, .9) if F == 'trajet' and j else (.9,))] + [TF + 2.5]
    d = {'zoom': (.5, Q * .6, Q + 2.5), 'grand': (3, Q + 1, Q + 4.5)}.get(F, (Q * .6, Q + .75, Q + 1.4, Q + R - .3) if F == 'ville' else (Q * .6, Q + R - .5)); return [1.8] + [DEB[i] + q for i in range(n) for q in ((QS[i] * .6, QS[i] + RS[i] - .5) if VX else d)] + [TF + 2.5]
if __name__ == '__main__':
    c = sys.argv[3]
    if c == 'infos': print(json.dumps(dict(format=F, num=N, duree=round(T, 2), images=round(T * FPS), titre=EP.get('titre') or DATA['titres'][F], legende=EP.get('legende') or DATA['legendes'][F], items=IT), ensure_ascii=False))
    elif c == 'planche':
        im = [cv2.resize(frame(x), (324, 576), interpolation=cv2.INTER_AREA) for x in temps()]; k = 7 if len(im) > 12 else 6
        while len(im) % k: im.append(im[0] * 0)
        cv2.imwrite(f'planche_{F}_{N:02d}.jpg', np.vstack([np.hstack(im[q:q + k]) for q in range(0, len(im), k)]), [1, 88])
    elif c == 'vid':
        nf = round(T * FPS); a, b = (0, nf // 2) if sys.argv[4] == '0' else (nf // 2, nf)
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-threads', '1', sys.argv[5]], stdin=subprocess.PIPE)
        for k in range(a, b): p.stdin.write(cv2.cvtColor(frame(k / FPS), cv2.COLOR_BGR2RGB).tobytes())
        p.stdin.close(); sys.exit(p.wait())
    elif c == 'son':
        w = f'bruit_{F}_{N}.wav'; bruitages(w); v, o, S = sys.argv[4], sys.argv[5], float(sys.argv[6]) if len(sys.argv) > 6 else 0; mus = os.path.exists('musique.wav'); cmd = ['ffmpeg', '-v', 'error', '-y', '-i', v, '-i', w]; fc = f'[1:a]volume={.55 if VX else .9},aformat=channel_layouts=stereo,aresample=44100,apad[b];'; mixe = ['[b]']
        if mus: cmd += ['-i', 'musique.wav']; fc += f'[2:a]atrim={S}:{S + T},asetpts=PTS-STARTPTS,aresample=44100,afade=t=in:d=0.2,afade=t=out:st={T - 1.5}:d=1.5,volume={.45 if VX else .8 if RECIT else .5}[m0];'
        if VX:  # chaque morceau de la voix à sa place ; la musique baisse quand Yann parle
            k = 3 if mus else 2; cmd += ['-i', f'voix/{F}-{N:02d}.mp3']; m = len(POSE); fc += f'[{k}:a]loudnorm=I=-15:TP=-2:LRA=7,aresample=44100,aformat=channel_layouts=stereo,asplit={m}' + ''.join(f'[p{q}]' for q in range(m)) + ';'
            for q, (p, t0) in enumerate(POSE): a, b = VX[p]; fc += f'[p{q}]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={b - a - .05}:d=0.05,adelay={int(t0 * 1000)}:all=1[w{q}];'
            fc += ''.join(f'[w{q}]' for q in range(m)) + f'amix=inputs={m}:normalize=0:duration=longest,apad,asplit=2[v1][v2];'; mixe.append('[v2]'); fc += '[m0][v1]sidechaincompress=threshold=0.03:ratio=5:attack=30:release=450[m];' if mus else '[v1]anullsink;'
        elif mus: fc += '[m0]anull[m];'
        if mus: mixe.append('[m]')
        fc += ''.join(mixe) + f'amix=inputs={len(mixe)}:normalize=0:duration=longest,atrim=0:{T},alimiter=limit=0.95:level=0[a]'
        subprocess.check_call(cmd + ['-filter_complex', fc, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', str(T), '-movflags', '+faststart', o])
