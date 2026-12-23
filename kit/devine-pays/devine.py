"""« Devine le pays » : python3 devine.py N infos | N still t1 t2… | N planche | N vid 0|1 out.mp4 | N son v.mp4 out.mp4 S"""
import cv2, numpy as np, cairocffi as cairo, json, math, sys, subprocess, os
import pays as PA
cv2.setNumThreads(1); W, H, FPS = 1080, 1920, 30
os.chdir(os.path.dirname(os.path.abspath(__file__)))
src = open('helpers.py').read(); i = src.index('# ---------------- drawing helpers')
exec(src[:src.index('# camera keys')] + src[i:src.index('def draw_caption')])
N = int(sys.argv[1]); EP = PA.episode(N)
T0 = 2.4; CPT = 5.0; REV = 2.6; RD = CPT + REV; TF = T0 + 6 * RD; T = TF + 5.0
CNIV = {'FACILE': (.45, .92, .35), 'MOYEN': (1, .82, .20), 'DIFFICILE': (1, .52, .15), 'EXPERT': (1, .25, .28)}
# ---------- géographie ----------
G = {f['properties']['ADM0_A3']: f for f in json.load(open('/home/claude/assets/countries.geojson'))['features']}
def polys(c):
    g = G[c]['geometry']; P = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    return [[np.array(r, float) for r in p] for p in P]
def ar(r): return abs(np.dot(r[:-1, 0], r[1:, 1]) - np.dot(r[1:, 0], r[:-1, 1])) / 2
LIM = {'JPN': 12, 'NOR': 10, 'PRT': 5, 'ESP': 7, 'PHL': 12, 'NZL': 9, 'CAN': 40, 'DNK': 5}
def garde(c):
    P = polys(c); a = [ar(p[0]) for p in P]; m = P[int(np.argmax(a))][0]; c0 = (m.min(0) + m.max(0)) / 2
    return [p for p, x in zip(P, a) if p[0] is m or np.hypot(*((p[0].min(0) + p[0].max(0)) / 2 - c0)) < LIM.get(c, 8) or
            (m.min(0) - 1 < p[0].mean(0)).all() and (p[0].mean(0) < m.max(0) + 1).all()]
SRC = None
def grade(im):
    b, g, r = [c.astype(np.int16) for c in cv2.split(im)]
    w = np.clip((b - r - 15) * 6, 0, 255).astype(np.uint8); w = cv2.GaussianBlur(w, (0, 0), 2)[..., None].astype(np.uint16)
    d = im.astype(np.uint16); d = np.dstack([d[..., 0] * 62 // 100, d[..., 1] * 66 // 100, d[..., 2] * 45 // 100])
    return ((im.astype(np.uint16) * (255 - w) + d * w) // 255).astype(np.uint8)
CY = 800
class Lieu:
    """fenêtre satellite autour d'un pays, avec niveaux de détail ; z = pixels par degré de latitude"""
    def __init__(s, c, zmin=None, centre=None):
        global SRC
        if SRC is None: SRC = cv2.imread('/home/claude/dl/9e8029.jpg')
        s.P = garde(c) if c else []
        if c:
            q = np.vstack([p[0] for p, x in [(p, ar(p[0])) for p in s.P] if x > .004 * max(ar(k[0]) for k in s.P)])
            s.lon, s.lat = (q.min(0) + q.max(0)) / 2; dx, dy = q.max(0) - q.min(0)
        else: s.lon, s.lat = centre; dx, dy = 60, 60
        s.k = max(.35, math.cos(math.radians(s.lat)))
        s.z1 = min(800 / (dx * s.k), 800 / dy, 170); s.z0 = zmin or max(min(s.z1 * .33, 26), 10.5)
        z = s.z0 * .97; s.x0 = s.lon - W / 2 / (z * s.k) - 1; s.x1 = s.lon + W / 2 / (z * s.k) + 1; s.y0 = s.lat + CY / z + 1; s.y1 = s.lat - (H - CY) / z - 1
        s.L = {}
    def niveau(s, z):
        st = next((q for q in (6, 4, 3, 2) if 60 / q >= z * .95), 1)
        if st not in s.L:
            full = st != 1; ex = 1 if full else None
            hw, hu, hd = W / 2 / (z * s.k) + .5, CY / z + .5, (H - CY) / z + .5
            x0, x1, y0, y1 = (s.x0, s.x1, s.y0, s.y1) if full else (max(s.x0, s.lon - W / 2 / (28 * s.k)), min(s.x1, s.lon + W / 2 / (28 * s.k)), min(s.y0, s.lat + CY / 28), max(s.y1, s.lat - (H - CY) / 28))
            c0, r0 = math.floor((x0 + 180) * 60 / st) * st, math.floor((90 - y0) * 60 / st) * st; nc, nr = math.ceil((x1 - x0) * 60 / st), math.ceil((y0 - y1) * 60 / st)
            rows = np.clip(np.arange(r0, r0 + nr * st), 0, 10799)
            sub = SRC[rows][:, np.arange(c0, c0 + nc * st) % 21600]
            if st > 1: sub = cv2.resize(sub, (nc, nr), interpolation=cv2.INTER_AREA)
            im = grade(sub); hors = np.arange(nr) * st + r0; im[(hors < 0) | (hors >= 10800)] = (34, 17, 5); p = 60 / st; ox, oy = c0 / 60 - 180, 90 - r0 / 60
            m = np.zeros(im.shape[:2], np.uint8)
            for P in s.P: cv2.fillPoly(m, [np.round(np.column_stack([(r[:, 0] - ox) * p, (oy - r[:, 1]) * p]) * 16).astype(np.int32) for r in P], 255, cv2.LINE_AA, 4)
            g = cv2.cvtColor(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
            noir = cv2.addWeighted(im, .22, g, .13, 4); mo = cv2.mean(im, m)[1] if m.any() else 100; vif = cv2.convertScaleAbs(im, alpha=min(1.28, 175 / max(mo, 1)), beta=12)
            a = cv2.cvtColor(m, cv2.COLOR_GRAY2BGR)
            hid = cv2.add(cv2.multiply(noir, 255 - a, scale=1 / 255), cv2.multiply(vif, a, scale=1 / 255))
            s.L[st] = (im, hid, p, ox, oy)
        return s.L[st]
    def carte(s, z, ouvert=0.0):
        im, hid, p, ox, oy = s.niveau(z)
        fx, fy = z * s.k / p, z / p; M = np.float32([[fx, 0, W / 2 - (s.lon - ox) * z * s.k], [0, fy, CY - (oy - s.lat) * z]])
        w = lambda q: cv2.warpAffine(q, M, (W, H), flags=cv2.INTER_LINEAR if fy < 1.3 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        if ouvert <= 0: return w(hid)
        if ouvert >= 1: return w(im)
        return cv2.addWeighted(w(hid), 1 - ouvert, w(im), ouvert, 0)
    def contour(s, cr, z, col, lw, fill=0):
        cr.save(); cr.new_path()
        for r in (r for P in s.P for r in P):
            if np.ptp(r[:, 1]) * z < 3 and np.ptp(r[:, 0]) * z < 3: continue
            for j, (x, y) in enumerate(r): (cr.move_to if j == 0 else cr.line_to)(W / 2 + (x - s.lon) * z * s.k, CY - (y - s.lat) * z)
            cr.close_path()
        cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        if fill: cr.set_source_rgba(*col, fill); cr.fill_preserve()
        for l, a in ((lw + 16, .10), (lw + 8, .20)): cr.set_source_rgba(*col, a); cr.set_line_width(l); cr.stroke_preserve()
        cr.set_source_rgba(*col, 1); cr.set_line_width(lw); cr.stroke(); cr.restore()
LI = {}
def lieu(i):
    if i not in LI:
        for k in [k for k in LI if k < i - 1]: del LI[k]
        LI[i] = Lieu(EP[i][2]) if i >= 0 else Lieu(None, 12, (15, 18))
    return LI[i]
yy, xx = np.mgrid[0:H, 0:W]; _r = np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .62)) ** 2)
VIG = (np.dstack([np.clip(1 - .5 * _r ** 2.2, .35, 1)] * 3) * 255 * .98).astype(np.uint8); del yy, xx, _r
# ---------- dessin ----------
B0 = 'https://raw.githubusercontent.com/jdecked/twemoji/main/assets/svg/'; os.makedirs('flags', exist_ok=True)
def drapeau(c):
    f = f'flags/{c}.png'
    if not os.path.exists(f):
        import cairosvg
        svg = subprocess.check_output(['curl', '-sfL', B0 + '-'.join('%x' % (0x1f1e6 + ord(x) - 97) for x in c) + '.svg']); cairosvg.svg2png(bytestring=svg, write_to=f, output_width=256, output_height=256)
    return cairo.ImageSurface.create_from_png(f)
FL = [drapeau(e[3]) for e in EP]
def flag(cr, i, x, y, s, a=1):
    if a <= 0: return
    cr.save(); cr.translate(x - s / 2, y - s / 2); cr.scale(s / 256, s / 256); cr.set_source_surface(FL[i]); cr.paint_with_alpha(min(1, a)); cr.restore()
def titre(cr, y, s, size, t, t0, a=1, maxw=960):
    if t >= t0: big_text(cr, 540, y, parse(s), size, a, 1 + .2 * (1 - ease((t - t0) / .15)), maxw)
def chrono(cr, x, y, r, t):
    """t = temps écoulé dans les 5 secondes"""
    n = max(1, 5 - int(t)); f = 1 - t / CPT; q = t - int(t)
    col = (.45, .92, .35) if n > 3 else (1, .82, .20) if n > 1 else (1, .25, .28); s = 1 + .13 * (1 - ease(q / .22))
    cr.save(); cr.translate(x, y); cr.scale(s, s)
    cr.arc(0, 0, r + 14, 0, 2 * math.pi); cr.set_source_rgba(.02, .04, .12, .82); cr.fill()
    cr.set_line_width(20); cr.arc(0, 0, r - 4, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, .16); cr.stroke()
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.arc_negative(0, 0, r - 4, -math.pi / 2, -math.pi / 2 - 2 * math.pi * f); cr.set_source_rgb(*col); cr.stroke(); cr.restore()
    big_text(cr, x, y + r * .40, [(str(n), False)], r * 1.12, 1, s)
def pastilles(cr, i, fini):
    for j in range(6):
        x = 540 + (j - 2.5) * 54; cr.arc(x, 1660, 13 if j != i else 17, 0, 2 * math.pi)
        cr.set_source_rgba(*(CNIV[EP[j][0]] if j < i or j == i else (1, 1, 1)), 1 if j <= i else .35); cr.fill()
def frame(t):
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); cr = cairo.Context(sf); cr.set_antialias(cairo.ANTIALIAS_BEST)
    if t < T0:
        img = lieu(-1).carte(12 + 1.6 * t, 1)
        titre(cr, 640, 'DEVINE', 150, t, -1); titre(cr, 800, '*LE PAYS*', 170, t, -1)
        if t > .5: tag(cr, 540, 960, '6 PAYS  ·  5 SECONDES CHACUN', ramp(t, .5), size=42)
        titre(cr, 1150, 'LE DERNIER EST *TRÈS DUR*', 60, t, 1.1)
    elif t < TF:
        i = min(5, int((t - T0) / RD)); x = t - T0 - i * RD; L = lieu(i); niv, nom, _, _, cap = EP[i]
        o = ease((x - CPT) / .35) if x > CPT else 0; u = ease((x - CPT - .25) / 1.5)
        z = L.z1 * (.93 + .07 * min(1, x / CPT)); z = math.exp(math.log(z) * (1 - u) + math.log(L.z0) * u)
        if x < .3: z *= 1 + .5 * (1 - ease(x / .3))
        img = L.carte(z, o * .75); L.contour(cr, z, GREEN if x > CPT else (1, 1, 1), 5, .22 * o)
        tag(cr, 540, 170, f'DEVINE LE PAYS  ·  {i + 1}/6', 1, size=34)
        big_text(cr, 540, 285, [(niv, False)], 58)
        cr.set_source_rgb(*CNIV[niv]); font(cr, 58); w = cr.text_extents(niv)[4]; cr.move_to(540 - w / 2, 285); cr.show_text(niv)
        if x < CPT:
            pastilles(cr, i, False)
            titre(cr, 1310, "QUEL EST *CE PAYS* ?", 70, x, 0); chrono(cr, 540, 1480, 104, x)
        else:
            g = cairo.LinearGradient(0, 1130, 0, 1420); g.add_color_stop_rgba(0, .01, .03, .10, 0); g.add_color_stop_rgba(1, .01, .03, .10, .72 * o); cr.set_source(g); cr.rectangle(0, 1130, W, H - 1130); cr.fill(); pastilles(cr, i, True)
            y = x - CPT; s = 1 + .35 * (1 - ease(y / .22))
            cr.save(); cr.translate(540, 1300); cr.scale(s, s); flag(cr, i, 0, 0, 170); cr.restore()
            titre(cr, 1475, f'*{nom.upper()}*', 104, y, 0)
            if y > .45: tag(cr, 540, 1565, f'Capitale : {cap}', ramp(y, .45), size=38)
    else:
        x = t - TF; img = cv2.convertScaleAbs(lieu(-1).carte(12 + .5 * x, 1), alpha=.5)
        titre(cr, 330, 'ET TOI,', 92, x, 0); titre(cr, 450, 'COMBIEN DE PAYS', 92, x, .15); titre(cr, 570, '*AS-TU TROUVÉS ?*', 104, x, .5, 1, 870)
        for j in range(6):
            a = ramp(x, .7 + .1 * j, .2); cx, cy = 300 + 480 * (j % 2), 760 + 190 * (j // 2)
            flag(cr, j, cx, cy, 116, a); 
            if a > 0: big_text(cr, cx, cy + 92, [(EP[j][1].upper(), False)], 34, a, 1, 440)
        titre(cr, 1400, 'DIS TON *SCORE SUR 6*', 72, x, 1.5); titre(cr, 1490, 'EN COMMENTAIRE', 72, x, 1.5)
    img = cv2.multiply(img, VIG, scale=1 / 255)
    if T0 <= t < TF and (t - T0) % RD < .12 or TF <= t < TF + .12:
        q = ((t - T0) % RD if t < TF else t - TF) / .12; img = cv2.addWeighted(img, 1, np.full_like(img, 255), .35 * (1 - q), 0)
    ov = np.ndarray((H, W, 4), np.uint8, sf.get_data()); a = cv2.cvtColor(255 - ov[..., 3], cv2.COLOR_GRAY2BGR)
    return cv2.add(cv2.multiply(img, a, scale=1 / 255), ov[..., :3])
# ---------- son ----------
def bruitages(f):
    """tic à chaque seconde, plus aigu sur la fin, et carillon à la réponse (sons synthétisés ici)"""
    import wave
    sr = 44100; o = np.zeros(int(sr * T) + sr)
    def put(t0, w): k = int(t0 * sr); o[k:k + len(w)] += w
    def son(fr, d, v, dec): q = np.arange(int(sr * d)) / sr; return v * np.exp(-q * dec) * np.sin(2 * np.pi * fr * q) * np.minimum(1, q / .002)
    for i in range(6):
        b = T0 + i * RD
        for s in range(5): put(b + s, son(1500 if s < 3 else 2000, .09, .42, 55) + son(750 if s < 3 else 1000, .09, .30, 45))
        for k, fr in enumerate((784, 1047, 1319)): put(b + CPT + .07 * k, son(fr, .9, .26, 5) + son(fr * 2, .9, .07, 8))
        q = np.arange(int(sr * .3)) / sr; n = np.random.default_rng(i).standard_normal(len(q)); n = np.convolve(n, np.ones(12) / 12, 'same'); put(max(0, b - .15), .22 * n * np.sin(np.pi * q / .3) ** 2)
    for k, fr in enumerate((523, 659, 784, 1047)): put(TF + .09 * k, son(fr, 1.2, .24, 4))
    o = (np.clip(o[:int(sr * T)], -1, 1) * 32767).astype(np.int16)
    with wave.open(f, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(o.tobytes())
if __name__ == '__main__':
    c = sys.argv[2]
    if c == 'infos': print(json.dumps(dict(num=N, duree=T, pays=[dict(niveau=e[0], nom=e[1], capitale=e[4]) for e in EP]), ensure_ascii=False, indent=1))
    elif c == 'still':
        for s in sys.argv[3:]: cv2.imwrite(f'still_{float(s):05.1f}.jpg', frame(float(s)), [1, 88])
    elif c == 'planche':
        ts = [0, 1.8] + [T0 + i * RD + d for i in range(6) for d in (2.2, CPT + 2.2)] + [TF + 2.5]
        im = [cv2.resize(frame(x), (270, 480), interpolation=cv2.INTER_AREA) for x in ts]; im.append(im[0] * 0)
        cv2.imwrite('planche.jpg', np.vstack([np.hstack(im[:8]), np.hstack(im[8:16])]), [1, 90])
    elif c == 'vid':
        n = round(T * FPS); m = round((T0 + 3 * RD) * FPS); a, b = (0, m) if sys.argv[3] == '0' else (m, n)
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-threads', '1', sys.argv[4]], stdin=subprocess.PIPE)
        for k in range(a, b): p.stdin.write(cv2.cvtColor(frame(k / FPS), cv2.COLOR_BGR2RGB).tobytes())
        p.stdin.close(); sys.exit(p.wait())
    elif c == 'son':
        bruitages('bruitages.wav'); v, o, S = sys.argv[3], sys.argv[4], float(sys.argv[5]) if len(sys.argv) > 5 else 0
        mus = os.path.exists('musique.wav'); fc = '[1:a]volume=0.9,apad[b];' + (f'[2:a]atrim={S}:{S + T},asetpts=PTS-STARTPTS,aresample=44100,afade=t=in:d=0.2,afade=t=out:st={T - 1.5}:d=1.5,volume=0.5[m];[b][m]amix=inputs=2:normalize=0,' if mus else '[b]') + 'alimiter=limit=0.95[a]'
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', v, '-i', 'bruitages.wav'] + (['-i', 'musique.wav'] if mus else []) + ['-filter_complex', fc, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', str(T), '-movflags', '+faststart', o])
