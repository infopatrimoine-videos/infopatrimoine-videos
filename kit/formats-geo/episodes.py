"""Écrit episodes.json. Ajoute les nouveaux épisodes ICI, puis : python3 episodes.py"""
import json
V = lambda q, r, e, cam, **k: dict(q=q, r=r, e=e, cam=cam, **k)
S = lambda d, cam, t, **k: dict(d=d, cam=cam, t=t, **k)
D = {}
D['titres'] = {'zoom': 'Devine le pays avant la fin du zoom !', 'ville': 'Devine la ville en 5 secondes !', 'vraifaux': 'Vrai ou faux : spécial géographie', 'grand': 'Lequel est le plus grand ?', 'intrus': "Trouve l'intrus en 6 secondes !", 'manquant': 'Quel pays a disparu de la carte ?'}
D['legendes'] = {'zoom': 'Devine le pays avant la fin du zoom ! Et toi, quel est ton score ?', 'ville': 'Devine la ville en 5 secondes ! Et toi, combien de villes as-tu trouvées ?', 'vraifaux': 'Vrai ou faux : spécial géographie. Et toi, combien de bonnes réponses ?', 'grand': 'Lequel est le plus grand ? Et toi, combien de bonnes réponses ?', 'intrus': "Trouve l'intrus en 6 secondes ! Et toi, combien d'intrus as-tu trouvés ?", 'manquant': 'Quel pays a disparu de la carte ? Et toi, combien de pays as-tu trouvés ?'}
Z = lambda c, *de: dict(c=c, de=list(de))
D['zoom'] = [dict(num=1, items=[Z('ITA', 15.0, 37.75), Z('EGY', 32.6, 25.9), Z('TUR', 42.9, 38.6)]),
 dict(num=2, items=[Z('GBR', -5.0, 50.3), Z('MDG', 46.3, -15.9), Z('CHL', -70.6, -53.2)]),
 dict(num=3, items=[Z('ESP', -5.4, 36.3), Z('NZL', 174.06, -39.3), Z('KAZ', 74.0, 46.4)])]
C = lambda n, c, lon, lat, i, z=34: dict(n=n, c=c, pos=[lon, lat], i=i, z=z)
D['ville'] = [dict(num=1, items=[C('Paris', 'FRA', 2.35, 48.86, 'La Ville Lumière'), C('Le Caire', 'EGY', 31.24, 30.04, 'Aux portes des pyramides'), C('New York', 'USA', -74.0, 40.71, 'La Grosse Pomme'), C('Istanbul', 'TUR', 28.98, 41.01, 'À cheval sur deux continents'), C('Rio de Janeiro', 'BRA', -43.2, -22.91, 'Au pied du Corcovado'), C('Singapour', 'SGP', 103.85, 1.29, 'Une ville, une île, un pays', 40)]),
 dict(num=2, items=[C('Londres', 'GBR', -.13, 51.51, 'Au bord de la Tamise'), C('Rome', 'ITA', 12.5, 41.9, 'La Ville éternelle'), C('Dubaï', 'ARE', 55.27, 25.2, 'La plus haute tour du monde'), C('Sydney', 'AUS', 151.21, -33.87, 'Un opéra face au port'), C('Le Cap', 'ZAF', 18.42, -33.93, 'Au pied de la montagne de la Table'), C('Vancouver', 'CAN', -123.12, 49.28, 'Entre le Pacifique et les Rocheuses')]),
 dict(num=3, items=[C('Tokyo', 'JPN', 139.69, 35.69, 'Autrefois appelée Edo'), C('Lisbonne', 'PRT', -9.14, 38.72, "À l'embouchure du Tage"), C('Athènes', 'GRC', 23.73, 37.98, "Dominée par l'Acropole"), C('Mexico', 'MEX', -99.13, 19.43, 'Bâtie sur un ancien lac'), C('Nairobi', 'KEN', 36.82, -1.29, 'Un parc national à ses portes'), C('Reykjavik', 'ISL', -21.9, 64.15, 'La capitale la plus au nord')])]
D['vraifaux'] = [dict(num=1, items=[
  V(["ISTANBUL EST LA CAPITALE", "*DE LA TURQUIE*"], 0, ["La capitale est Ankara"], [35.2, 39, 42], codes=['TUR'], pins=[[28.98, 41.01]]),
  V(["LE SOUDAN A PLUS DE PYRAMIDES", "*QUE L'ÉGYPTE*"], 1, ["Plus de 200 au Soudan,", "un peu plus de 100 en Égypte"], [30, 20.5, 26], codes=['SDN', 'EGY']),
  V(["LE SAHARA EST LE PLUS GRAND", "*DÉSERT DU MONDE*"], 0, ["C'est l'Antarctique : il n'y pleut", "ou n'y neige presque jamais"], [12, 22, 17]),
  V(["L'AUSTRALIE EST PLUS LARGE", "*QUE LA LUNE*"], 1, ["Environ 4 000 km de large,", "contre 3 474 km pour la Lune"], [134, -27, 23], codes=['AUS']),
  V(["LA PLUS LONGUE FRONTIÈRE", "DE LA FRANCE EST AVEC *LE BRÉSIL*"], 1, ["730 km, en Guyane française"], [-52.8, 3.6, 95], codes=['FRA', 'BRA'], tout=True)]),
 dict(num=2, items=[
  V(["LA CAPITALE DE L'AUSTRALIE", "*EST SYDNEY*"], 0, ["La capitale est Canberra"], [134, -27, 23], codes=['AUS'], pins=[[151.21, -33.87]]),
  V(["LE NIL TRAVERSE", "*L'ÉQUATEUR*"], 1, ["Le Nil Blanc sort du lac Victoria,", "à cheval sur l'équateur"], [32, 6, 20]),
  V(["LE GROENLAND EST AUSSI GRAND", "*QUE L'AFRIQUE*"], 0, ["L'Afrique est environ", "14 fois plus grande"], [-41, 72, 26], codes=['GRL']),
  V(["ROME EST PLUS AU NORD", "*QUE NEW YORK*"], 1, ["Rome : 41,9° nord", "New York : 40,7° nord"], [12.5, 42.5, 60], codes=['ITA'], pins=[[12.5, 41.9]]),
  V(["LA TURQUIE EST SUR", "*DEUX CONTINENTS*"], 1, ["Une petite partie est en Europe,", "à l'ouest du Bosphore"], [32, 39.5, 48], codes=['TUR'])])]
B = lambda a, b, ka, kb, **k: dict(a=a, b=b, ka=ka, kb=kb, **k)
D['grand'] = [dict(num=1, items=[B('ESP', 'SWE', 505370, 450295), B('JPN', 'DEU', 377915, 357022), B('FRA', 'MDG', 551500, 587041, na='France (métropole)'), B('GRL', 'DZA', 2166086, 2381741)]),
 dict(num=2, items=[B('GBR', 'NZL', 243610, 268838), B('MNG', 'PER', 1564116, 1285216), B('ISL', 'CUB', 103000, 110860), B('KAZ', 'ARG', 2724900, 2780400)]),
 dict(num=3, items=[B('POL', 'ITA', 312685, 301340), B('TUR', 'CHL', 783562, 756102), B('KEN', 'THA', 580367, 513120), B('FIN', 'VNM', 338145, 331210)])]
X = lambda q, c, x, e: dict(q=q, c=c, x=x, e=e)
D['intrus'] = [dict(num=1, items=[X(['UN SEUL PAYS', "*N'A PAS ACCÈS À LA MER*"], ['PRT', 'GRC', 'AUT', 'HRV'], 'AUT', ["L'Autriche est entourée", 'de 8 pays']), X(['UN SEUL PAYS', "*N'EST PAS EN AFRIQUE*"], ['AGO', 'GAB', 'ZMB', 'PRY'], 'PRY', ['Le Paraguay est', 'en Amérique du Sud']), X(['UN SEUL PAYS', "*N'EST PAS UNE ÎLE*"], ['URY', 'LKA', 'CUB', 'ISL'], 'URY', ["Il est entre l'Argentine", 'et le Brésil']), X(['UN SEUL PAYS NE TOUCHE PAS', "*L'ÉQUATEUR*"], ['KEN', 'PER', 'ECU', 'GAB'], 'PER', ["Le Pérou s'arrête", 'juste au sud de la ligne'])]),
 dict(num=2, items=[X(['UN SEUL PAYS', "*N'EST PAS EN ASIE*"], ['LAO', 'MNG', 'NAM', 'NPL'], 'NAM', ['La Namibie est', 'en Afrique australe']), X(['UN SEUL PAYS', "*N'A PAS ACCÈS À LA MER*"], ['COL', 'BOL', 'CHL', 'URY'], 'BOL', ['La Bolivie est enclavée,', 'comme le Paraguay']), X(['UN SEUL PAYS EST DANS', "*L'HÉMISPHÈRE SUD*"], ['NGA', 'TCD', 'ETH', 'ZMB'], 'ZMB', ["La Zambie est tout entière", "au sud de l'équateur"]), X(["UN SEUL PAYS N'EST PAS DANS", "*L'UNION EUROPÉENNE*"], ['SWE', 'NOR', 'FIN', 'DNK'], 'NOR', ["Les Norvégiens ont dit non", 'en 1972 et en 1994'])]),
 dict(num=3, items=[X(['UN SEUL PAYS', "*N'EST PAS EN EUROPE*"], ['ROU', 'TUN', 'BGR', 'HUN'], 'TUN', ['La Tunisie est', 'en Afrique du Nord']), X(['UN SEUL PAYS', "*N'A PAS ACCÈS À LA MER*"], ['VNM', 'THA', 'LAO', 'KHM'], 'LAO', ["C'est le seul", "d'Asie du Sud-Est"]), X(['UN SEUL PAYS NE TOUCHE PAS', '*LE BRÉSIL*'], ['PER', 'URY', 'ECU', 'COL'], 'ECU', ["Avec le Chili, c'est l'un des deux", "d'Amérique du Sud"]), X(['UN SEUL PAYS', "*N'A PAS DE ROI*"], ['ESP', 'FIN', 'DNK', 'SWE'], 'FIN', ['La Finlande est', 'une république'])])]
M = lambda *c: [dict(c=x) for x in c]
D['manquant'] = [dict(num=1, items=M('ESP', 'DEU', 'EGY', 'COL', 'ZMB', 'LAO')), dict(num=2, items=M('ITA', 'BRA', 'POL', 'THA', 'TZA', 'PRY')), dict(num=3, items=M('FRA', 'PER', 'NGA', 'IRN', 'AUT', 'GAB'))]
D['trajet'] = [dict(num=1, titre='Du Portugal à Singapour sans bateau ni avion ?', legende='Du Portugal à Singapour sans bateau ni avion ? Et toi, tu tenterais le voyage ?', court='LISBONNE → SINGAPOUR', fin=['TU TENTERAIS *LE VOYAGE* ?'],
  route=[[-9.14, 38.72], [-3.7, 40.42], [2.35, 48.86], [16.37, 48.2], [19.04, 47.5], [23.32, 42.7], [28.98, 41.01], [32.85, 39.93], [44.0, 39.6], [51.4, 35.7], [59.6, 36.3], [64.4, 39.77], [69.24, 41.3], [76.9, 43.25], [87.6, 43.8], [103.8, 36.06], [102.7, 25.04], [102.6, 17.97], [100.5, 13.75], [99.3, 9.1], [101.7, 3.14], [103.76, 1.46], [103.85, 1.29]],
  items=[S(4.5, [47, 27, 11.2, .74], ['DE LISBONNE', 'À *SINGAPOUR*', 'SANS BATEAU NI AVION ?'], route=0, pins=[[-9.14, 38.72, 'Lisbonne'], [103.85, 1.29, 'Singapour']]),
   S(5, [8, 45, 24], ["ON TRAVERSE", "*L'EUROPE*"], route=5, h='LE DÉPART'),
   S(5.5, [29.5, 40.6, 100], ['PONTS ET TUNNELS', "MÈNENT *EN ASIE*"], route=6, h='1er OBSTACLE', pins=[[28.98, 41.01, 'Le Bosphore']]),
   S(6, [51, 39, 34], ['AUCUN PONT : ON LA', '*CONTOURNE PAR LE SUD*'], route=10, h='2e OBSTACLE', pins=[[50.8, 41.5, 'Mer Caspienne']]),
   S(6, [79, 40, 27], ['ON PASSE AU NORD', '*DES MONTAGNES*'], route=14, h='3e OBSTACLE', pins=[[79.5, 42.0, 'Tian Shan']]),
   S(6, [102, 27, 28], ['DEPUIS 2021, UN TRAIN', 'RELIE LA CHINE *AU LAOS*'], route=17, h='LE RACCOURCI'),
   S(5.5, [102.5, 8, 36], ['CAP AU SUD PAR', '*LA THAÏLANDE ET LA MALAISIE*'], route=20, h='LA DERNIÈRE LIGNE DROITE'),
   S(6, [103.8, 1.6, 190], ['UNE DIGUE-ROUTE DE 1 KM', 'MÈNE À *SINGAPOUR*'], route=22, h='DERNIER OBSTACLE : UNE ÎLE', pins=[[103.77, 1.45, 'La digue de Johor']]),
   S(5.5, [47, 27, 11.2, .74], ["*EN THÉORIE*, OUI !", '{km} KM (CALCUL)'], route=22, h='VERDICT')]),
 dict(num=2, titre="De l'Alaska à la Terre de Feu par la route ?", legende="De l'Alaska à la Terre de Feu par la route ? Et toi, tu tenterais le voyage ?", court='ALASKA → TERRE DE FEU', fin=['TU TENTERAIS *LE VOYAGE* ?'],
  route=[[-148.5, 70.2], [-147.7, 64.8], [-135.05, 60.72], [-122, 55.8], [-114.07, 51.05], [-104.99, 39.74], [-99.5, 27.5], [-99.13, 19.43], [-90.5, 14.6], [-84.09, 9.93], [-79.5, 9.0], [-77.7, 8.1], [-76.7, 7.9], [-75.56, 6.25], [-78.5, -.2], [-77.04, -12.05], [-70.4, -18.5], [-70.65, -33.45], [-71.3, -41.1], [-69.2, -51.6], [-69.5, -52.5], [-68.3, -54.8]],
  items=[S(4.5, [-95, 10, 11.5], ["DE L'ALASKA", '*À LA TERRE DE FEU*', 'PAR LA ROUTE ?'], route=0, pins=[[-68.3, -54.8, 'Ushuaïa']]),
   S(6, [-122, 55, 17], ["ON TRAVERSE L'ALASKA", '*ET LE CANADA*'], route=5, h='LE DÉPART'),
   S(6, [-92, 18, 25], ['LA ROUTE PANAMÉRICAINE', '*DESCEND VERS LE SUD*'], route=10, h='TOUT VA BIEN'),
   S(7, [-77.7, 8.2, 120], ['ENVIRON 100 KM DE JUNGLE', '*SANS AUCUNE ROUTE*'], route=11, h="L'OBSTACLE", pins=[[-77.6, 8.0, 'Le bouchon du Darién']]),
   S(6, [-74, -18, 17], ['DE LA COLOMBIE AU CHILI,', '*LA ROUTE REPREND*'], route=18, h='APRÈS LE DARIÉN'),
   S(6, [-69.5, -53.2, 95], ['LA TERRE DE FEU EST UNE ÎLE :', '*IL FAUT UN BAC*'], route=21, h='DERNIER OBSTACLE', pins=[[-69.5, -52.5, 'Détroit de Magellan']]),
   S(5.5, [-95, 10, 11.5], ['NON : LA ROUTE EST', '*COUPÉE AU PANAMA*'], route=21, h='VERDICT')])]
D['frontiere'] = [dict(num=1, titre='Pourquoi la Namibie a-t-elle un bras ?', legende='Pourquoi la Namibie a-t-elle un bras ? Et toi, tu connais une frontière plus bizarre ?', court='UNE FRONTIÈRE BIZARRE', fin=['TU CONNAIS UNE FRONTIÈRE', '*PLUS BIZARRE* ?'],
  items=[S(4.5, [19, -21, 46], ['POURQUOI', '*LA NAMIBIE*', 'A-T-ELLE *UN BRAS* ?'], codes=['NAM']),
   S(5.5, [22.7, -17.9, 105], ['450 KM DE LONG,', '*32 KM* AU PLUS ÉTROIT'], codes=['NAM'], h='LA BANDE DE CAPRIVI'),
   S(5, [17.5, -21, 40], ['CE TERRITOIRE EST ALORS', '*UNE COLONIE ALLEMANDE*'], codes=['NAM'], h='EN 1890'),
   S(6, [25, -17.6, 80], ["BERLIN VEUT ATTEINDRE", '*LE ZAMBÈZE*'], codes=['NAM'], fleuve='Zambezi', h='LE BUT'),
   S(5.5, [29, -17, 30], ["POUR REJOINDRE", "*L'OCÉAN INDIEN*"], codes=['NAM'], fleuve='Zambezi', h='LE RÊVE', pins=[[37.5, -18.9, 'Océan Indien']]),
   S(5.5, [25, -17.9, 90], ['LE ROYAUME-UNI CÈDE LA BANDE', 'PAR *UN TRAITÉ*'], codes=['NAM'], h='1er JUILLET 1890'),
   S(6.5, [25.5, -17.9, 180], ['LES *CHUTES VICTORIA*', 'BARRENT LE FLEUVE'], codes=['NAM'], fleuve='Zambezi', h='LE PROBLÈME', pins=[[25.86, -17.92, 'Chutes Victoria']]),
   S(5.5, [19, -21, 46], ["LE FLEUVE EST IMPRATICABLE,", '*LE BRAS EST RESTÉ*'], codes=['NAM'], h='LE RÉSULTAT')]),
 dict(num=2, titre='Pourquoi la Gambie est-elle si fine ?', legende='Pourquoi la Gambie est-elle si fine ? Et toi, tu connais une frontière plus bizarre ?', court='UNE FRONTIÈRE BIZARRE', fin=['TU CONNAIS UNE FRONTIÈRE', '*PLUS BIZARRE* ?'],
  items=[S(4.5, [-15.3, 13.5, 150], ['POURQUOI', '*LA GAMBIE*', 'EST-ELLE *SI FINE* ?'], codes=['GMB']),
   S(6, [-14.8, 14.3, 95], ['UN SEUL PAYS VOISIN :', '*LE SÉNÉGAL*'], codes=['GMB'], h='PRESQUE ENTOURÉE'),
   S(6, [-15.3, 13.5, 170], ['MOINS DE 50 KM DE LARGE', "*SUR PRESQUE TOUT LE PAYS*"], codes=['GMB'], h='UNE BANDE DE TERRE'),
   S(6, [-15.0, 13.5, 170], ['LE PAYS SUIT', "*LE FLEUVE GAMBIE*"], codes=['GMB'], fleuve='Gambia', h="L'EXPLICATION"),
   S(6.5, [-15.3, 13.7, 120], ['LONDRES TIENT LE FLEUVE,', '*PARIS LES TERRES AUTOUR*'], codes=['GMB'], fleuve='Gambia', h='AU XIXe SIÈCLE'),
   S(6, [-15.3, 13.5, 150], ['LA FRANCE ET LE ROYAUME-UNI', '*TRACENT LA FRONTIÈRE*'], codes=['GMB'], h='EN 1889'),
   S(5.5, [-14.8, 14.3, 80], ["C'EST LE PLUS PETIT PAYS", "*DE L'AFRIQUE CONTINENTALE*"], codes=['GMB'], h='LE RÉSULTAT')])]
def hav(a, b):
    from math import radians as r, sin, cos, asin, sqrt
    return 12742 * asin(sqrt(sin(r(b[1] - a[1]) / 2) ** 2 + cos(r(a[1])) * cos(r(b[1])) * sin(r(b[0] - a[0]) / 2) ** 2))
for e in D['trajet']:
    km = sum(hav(a, b) for a, b in zip(e['route'], e['route'][1:])); s = 'PLUS DE ' + f'{int(km // 1000) * 1000:,}'.replace(',', ' ')
    for i in e['items']: i['t'] = [l.replace('{km}', s) for l in i['t']]
json.dump(D, open('episodes.json', 'w'), ensure_ascii=False, indent=1)
print({k: len(v) for k, v in D.items() if k not in ('titres', 'legendes')})
