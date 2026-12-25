"""Voix off des formats « vraifaux » et « frontiere » (voix Yann, une seule génération par épisode).
  python3 voixgeo.py FORMAT N texte   -> texte exact à envoyer à ElevenLabs
  python3 voixgeo.py FORMAT N caler   -> lit voix/FORMAT-NN.mp3 et voix/FORMAT-NN.mots.json (liste de {"text","start","end"}), écrit voix/FORMAT-NN.json
geo.py utilise ensuite voix/FORMAT-NN.json tout seul : durées des manches et des scènes calées sur la voix."""
import json, sys, re, unicodedata, difflib, bisect
F, N = sys.argv[1], int(sys.argv[2]); B = f'voix/{F}-{N:02d}'
V = next(e for e in json.load(open('episodes.json'))[F] if e['num'] == N)['voix']
S = ([['intro', V['intro']]] if V['intro'] else []) + [[f'{i}{"qr"[j]}' if isinstance(b, list) else str(i), x] for i, b in enumerate(V['items']) for j, x in enumerate(b if isinstance(b, list) else [b])] + [['fin', V['fin']]]
def norm(s): return re.sub(r'[^a-z0-9]', '', ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn'))
if sys.argv[3] == 'texte':
    t = '\n\n'.join(x for _, x in S); print(t); print(len(t), 'caractères', file=sys.stderr)
else:
    J = json.load(open(B + '.mots.json')); M = [m for m in (J if isinstance(J, list) else J['words']) if norm(m['text'])]; a, D = '', []
    for _, x in S: D.append(len(a)); a += norm(x)
    D.append(len(a)); b, own = '', []
    for k, m in enumerate(M): q = norm(m['text']); b += q; own += [k] * len(q)
    P = [(g.a + k, own[g.b + k]) for g in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks() if g.size >= 3 for k in range(g.size)]
    print('texte reconnu : %d %%' % (100 * len(P) / len(a))); deb = []
    for i in range(len(S)): w = [m for p, m in P if D[i] <= p < D[i + 1]]; assert w, S[i]; deb.append(min(w))
    # coupes dans les vrais silences (énergie du son), pas aux temps arrondis de la transcription
    import subprocess, numpy as np
    x = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', B + '.mp3', '-ac', '1', '-ar', '16000', '-f', 's16le', '-']), np.int16).astype(float); h = 160
    E = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, 'same'))[::h]; seuil = max(60, .03 * np.percentile(E, 95)); fin = len(E) * h / 16000
    def coupe(a, b):  # milieu du plus long silence entre a et b
        i, j = max(0, int(a * 100)), min(len(E), int(b * 100) + 1); best, c, d = (0, (i + j) // 2), 0, i
        for k in range(i, j + 1):
            if k < j and E[k] < seuil: c += 1
            else: best = max(best, (c, k - c // 2 - 1)); c = 0
        return best[1] / 100, best[0] / 100
    C = [(0, 1)] + [coupe(M[deb[i]-1]['end'] - .25, M[deb[i]]['start'] + .25) for i in range(1, len(S))] + [(fin, 1)]; R = {}
    for i, (c, x) in enumerate(S):
        a, b = int(C[i][0] * 100), min(len(E), int(C[i + 1][0] * 100)); on = np.where(E[a:b] >= seuil)[0]; t0, t1 = max(C[i][0], (a + on[0]) / 100 - .04), min(C[i + 1][0], (a + on[-1]) / 100 + .10)
        R[c] = [round(t0, 3), round(t1, 3)]; print(f'{c:6} {t0:6.2f} {t1:6.2f}  {t1 - t0:4.1f} s  silence avant {C[i][1]:.2f} s  {x}' + ('   <-- coupe à vérifier' if C[i][1] < .08 else ''))
    json.dump(R, open(B + '.json', 'w'))
