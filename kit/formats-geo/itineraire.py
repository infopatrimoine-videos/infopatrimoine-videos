"""Itinéraires sur les VRAIES routes (Natural Earth 10m roads, domaine public ; bacs exclus).
calcule(points, coupes) -> (tracé [[lon, lat]…], indice du tracé pour chaque point, km de route, raccords)
points = [[lon, lat, 'nom']…] ; coupes = indices i où il n'y a PAS de route entre le point i et le point i+1 (trait rouge pointillé)."""
import json, os, subprocess, numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
from scipy.spatial import cKDTree
A = '/home/claude/assets/roads.json'; _G = None
def km(a, b):
    a, b = np.radians(np.asarray(a, float)), np.radians(np.asarray(b, float)); d = b - a
    return 12742 * np.arcsin(np.sqrt(np.clip(np.sin(d[..., 1] / 2) ** 2 + np.cos(a[..., 1]) * np.cos(b[..., 1]) * np.sin(d[..., 0] / 2) ** 2, 0, 1)))
def xyz(p): p = np.radians(p); return 6371 * np.column_stack([np.cos(p[:, 1]) * np.cos(p[:, 0]), np.cos(p[:, 1]) * np.sin(p[:, 0]), np.sin(p[:, 1])])
def graphe(raccord=6):
    global _G
    if _G: return _G
    if not os.path.exists(A): subprocess.check_call(['curl', '-sfL', '-o', A, 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_roads.geojson'])
    ids, P, E, W, bouts = {}, [], [], [], []
    def nd(q):
        k = (round(q[0], 3), round(q[1], 3))
        if k not in ids: ids[k] = len(P); P.append(q[:2])
        return ids[k]
    for f in json.load(open(A))['features']:
        p = f['properties']; g = f['geometry']
        if not g or 'Ferry' in str(p['type']) + str(p['featurecla']): continue
        for l in (g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]):
            n = [nd(q) for q in l]; bouts += [n[0], n[-1]]
            for a, b in zip(n, n[1:]):
                if a != b: E.append((a, b))
    P = np.array(P, float); E = np.array(E); w = km(P[E[:, 0]], P[E[:, 1]]) + 1e-4
    # raccorde les bouts de route aux routes voisines (les tronçons ne se touchent pas toujours), avec pénalité
    T = cKDTree(xyz(P)); B = np.unique(bouts); D, J = T.query(xyz(P[B]), k=12, distance_upper_bound=raccord); r = [(b, j, d) for b, dd, jj in zip(B, D, J) for d, j in zip(dd, jj) if np.isfinite(d) and j != b]
    r = np.array(r); I = np.concatenate([E[:, 0], r[:, 0].astype(int)]); K = np.concatenate([E[:, 1], r[:, 1].astype(int)]); V = np.concatenate([w, r[:, 2] * 4 + .5])
    vrai = {(min(a, b), max(a, b)) for a, b in E.tolist()}
    i, k = np.minimum(I, K), np.maximum(I, K); o = np.lexsort((V, k, i)); i, k, V = i[o], k[o], V[o]; u = np.r_[True, (i[1:] != i[:-1]) | (k[1:] != k[:-1])]
    _G = P, T, csr_matrix((V[u], (i[u], k[u])), shape=(len(P),) * 2), vrai; return _G
def calcule(points, coupes=(), tol=.004):
    P, T, M, vrai = graphe(); pts = np.array([p[:2] for p in points], float); L = connected_components(M, directed=False)[1]; X = xyz(pts); N, d = [], []
    for i, x in enumerate(X):  # chaque point est posé sur le même réseau que le précédent, sauf après une coupure
        e, j = T.query(x, k=1) if i == 0 or i - 1 in coupes else next((e, j) for e, j in zip(*T.query(x, k=20000)) if L[j] == L[N[-1]])
        N.append(int(j)); d.append(e)
    tr, ix, tot, rac = [list(P[N[0]])], [0], 0, []
    for q, x in zip(points, d):
        if x > 25: print('ATTENTION', q, 'à', round(x), 'km de la route la plus proche')
    for i in range(len(pts) - 1):
        if i in coupes: tr.append(list(P[N[i + 1]])); ix.append(len(tr) - 1); continue
        D, pr = dijkstra(M, directed=False, indices=N[i], return_predecessors=True)
        if not np.isfinite(D[N[i + 1]]): raise SystemExit(f'aucune route entre {points[i]} et {points[i + 1]}')
        c = [N[i + 1]]
        while c[-1] != N[i]: c.append(pr[c[-1]])
        c = c[::-1]; q = P[c]; s = km(q[:-1], q[1:]); tot += s.sum(); print(f"{points[i][2]} → {points[i + 1][2]} : {s.sum():.0f} km (à vol d'oiseau {km(q[0], q[-1]):.0f})")
        rac += [(round(float(x), 1), [round(float(v), 2) for v in P[a]]) for a, b, x in zip(c, c[1:], s) if (min(a, b), max(a, b)) not in vrai and x > 1.5]
        k = [0]
        for j in range(1, len(q)):
            if j == len(q) - 1 or np.hypot(*(q[j] - q[k[-1]])) > tol * 4: k.append(j)
        tr += [list(P[c[j]]) for j in k[1:]]; ix.append(len(tr) - 1)
    return [[round(float(a), 4), round(float(b), 4)] for a, b in tr], ix, tot, rac
def itineraire(points, coupes=()):
    """avec mémoire dans itineraires.json : ne recalcule que ce qui change"""
    f = 'itineraires.json'; C = json.load(open(f)) if os.path.exists(f) else {}; k = json.dumps([points, list(coupes)], ensure_ascii=False)
    if k not in C:
        tr, ix, tot, rac = calcule(points, coupes); C[k] = dict(trace=tr, ix=ix, km=round(tot)); json.dump(C, open(f, 'w'), ensure_ascii=False); print('total', round(tot), 'km ; raccords de plus de 1,5 km :', rac)
    return C[k]
