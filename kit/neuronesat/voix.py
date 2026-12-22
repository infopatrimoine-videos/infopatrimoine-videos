"""Voix off NeuroneSat : la voix commande le rythme, l'image et les sous-titres suivent.

Fichiers attendus dans /home/claude/work/<sujet>/ :
  voix.json   : {"duree": DUR, "suppr": 1.78, "ctrlz": 49.95, "fin": 48.6,
                 "segments": [[t_nominal, "texte dit"], ...]}
                t_nominal = instant de render.py (début d'un sous-titre de CAPS) où ce texte doit commencer.
                "fin" = t_nominal de la dernière réplique ; après elle, la vidéo se déroule à vitesse normale.
  vo.mp3      : la voix ElevenLabs
  mots.json   : la transcription, liste de {"text","start","end"} (en secondes)

  python3 voix.py texte                      -> texte à envoyer à ElevenLabs, et nombre de caractères
  python3 voix.py caler                      -> tempo.json (temps vidéo -> temps nominal) + contrôle
  python3 voix.py mix v.mp4 musique.wav clic.wav S final.mp4   (S = départ dans la musique)
Dans render.py : from voix import tmap, duree  (voir exemples/islande_render.py).
"""
import json, os, sys, re, unicodedata, subprocess, difflib, bisect

DEBUT = 0.15     # la voix commence 0,15 s après la 1re image

def _norm(s):
    s = unicodedata.normalize('NFD', s.lower())
    return re.sub(r'[^a-z0-9]', '', ''.join(c for c in s if unicodedata.category(c) != 'Mn'))

def _pts():
    return json.load(open('tempo.json')) if os.path.exists('tempo.json') else None
_P = _pts()

def _interp(x, xs, ys):
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    i = bisect.bisect_right(xs, x) - 1
    return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])

def tmap(t):
    """temps de la vidéo -> temps nominal de render.py"""
    return t if _P is None else _interp(t, _P['video'], _P['nominal'])
def inv(tn):
    return tn if _P is None else _interp(tn, _P['nominal'], _P['video'])
def duree(defaut):
    return defaut if _P is None else _P['video'][-1]

def caler():
    c = json.load(open('voix.json')); mots = json.load(open('mots.json'))
    mots = [m for m in mots if _norm(m['text'])]
    a, deb = '', []
    for _, txt in c['segments']:
        deb.append(len(a)); a += _norm(txt)
    b, tb = '', []
    for m in mots:
        n = _norm(m['text'])
        tb += [m['start'] + (m['end'] - m['start']) * i / len(n) for i in range(len(n))]; b += n
    # correspondance caractère par caractère (les nombres écrits autrement sont interpolés)
    ia, it = [], []
    for bl in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        if bl.size >= 3:
            for k in range(bl.size): ia.append(bl.a + k); it.append(tb[bl.b + k])
    taux = len(ia) / len(a)
    dit = [_interp(d, ia, it) for d in deb]
    V, N = [0.0], [0.0]
    for (tn, _), d in zip(c['segments'], dit):
        v = d + DEBUT - 0.08                       # l'image arrive un souffle avant le mot
        if tn > N[-1] and v > V[-1] + 0.05: V.append(v); N.append(tn)
    V.append(V[-1] + c['duree'] - N[-1]); N.append(c['duree'])
    fin_voix = mots[-1]['end'] + DEBUT
    if V[-1] < fin_voix + 1.5: raise SystemExit('La voix finit trop tard : %.1f s' % fin_voix)
    json.dump({'video': V, 'nominal': N}, open('tempo.json', 'w'))
    print('texte reconnu : %.0f %%   durée vidéo : %.1f s   fin de la voix : %.1f s' % (100 * taux, V[-1], fin_voix))
    for i in range(len(V) - 1):
        r = (N[i + 1] - N[i]) / (V[i + 1] - V[i])
        print('  %5.1f s  nominal %5.1f  vitesse x%.2f%s' % (V[i], N[i], r, '   <-- à vérifier' if r > 3 or r < .4 else ''))

def mix(v, mus, clic, dep, out):
    c = json.load(open('voix.json')); T = duree(c['duree']); dep = float(dep)
    ks, kz = int(inv(c['suppr']) * 1000), int(inv(c['ctrlz']) * 1000)
    f = (f"[2:a]loudnorm=I=-15:TP=-2:LRA=7,aresample=44100,aformat=channel_layouts=stereo,adelay={int(DEBUT*1000)}:all=1,apad,asplit=2[v1][v2];"
         f"[1:a]atrim={dep}:{dep+T},asetpts=PTS-STARTPTS,afade=t=in:d=0.4,afade=t=out:st={T-2.2}:d=2.2,volume=0.42[m0];"
         f"[m0][v1]sidechaincompress=threshold=0.03:ratio=5:attack=30:release=450[m];"
         f"[3:a]asplit=2[c1][c2];[c1]adelay={ks}:all=1[k1];[c2]adelay={kz}:all=1[k2];"
         f"[m][v2][k1][k2]amix=inputs=4:normalize=0:duration=first,alimiter=limit=0.9:level=0[a]")
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', v, '-i', mus, '-i', 'vo.mp3', '-i', clic, '-filter_complex', f,
                           '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', '%.3f' % T, '-movflags', '+faststart', out])
    print(out, '%.1f s' % T, 'clics à %.2f et %.2f s' % (ks / 1000, kz / 1000))

if __name__ == '__main__':
    k = sys.argv[1]
    if k == 'texte':
        s = ''
        for _, x in json.load(open('voix.json'))['segments']: s += ('' if not s else ' ') + x
        print(s); print(len(s), 'caractères', file=sys.stderr)
    elif k == 'caler': caler()
    elif k == 'mix': mix(*sys.argv[2:7])
