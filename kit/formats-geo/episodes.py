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
 dict(num=3, items=[Z('ESP', -5.4, 36.3), Z('NZL', 174.06, -39.3), Z('KAZ', 59.6, 45.3)])]
# ville : f = photo de nuit dans nuit/ (voir README) ; z = zoom de la carte finale
C = lambda n, f, c, lon, lat, i, z=15: dict(n=n, f=f, c=c, pos=[lon, lat], i=i, z=z)
D['ville'] = [dict(num=1, items=[C('Paris', 'paris', 'FRA', 2.35, 48.86, 'La Ville Lumière', 26), C('New York', 'newyork', 'USA', -73.98, 40.75, 'La Grosse Pomme'), C('Londres', 'londres', 'GBR', -.12, 51.51, 'Au bord de la Tamise', 26), C('Rio de Janeiro', 'rio', 'BRA', -43.2, -22.93, 'Copacabana est tout en bas', 16), C('Istanbul', 'istanbul', 'TUR', 28.98, 41.03, 'À cheval sur deux continents', 24), C('Tokyo', 'tokyo', 'JPN', 139.75, 35.68, 'Autrefois appelée Edo', 24)]),
 dict(num=2, items=[C('Dubaï', 'dubai', 'ARE', 55.2, 25.17, 'Une île en forme de palmier', 30), C('Las Vegas', 'lasvegas', 'USA', -115.17, 36.12, 'Des casinos en plein désert'), C('Rome', 'rome', 'ITA', 12.49, 41.89, 'Tous les chemins y mènent', 28), C('Chicago', 'chicago', 'USA', -87.64, 41.87, 'Au bord du lac Michigan'), C('Le Caire', 'lecaire', 'EGY', 31.23, 30.05, 'Traversée par le Nil', 24), C('Milan', 'milan', 'ITA', 9.19, 45.46, "Capitale de la mode en Italie", 28)])]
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
# route = numéro du point atteint à la fin de la scène ; suivi = zoom de la caméra qui suit la route ; coupes = pas de route entre ce point et le suivant
D['trajet'] = [dict(num=1, titre='Du Portugal à Singapour sans bateau ni avion ?', legende='Du Portugal à Singapour sans bateau ni avion ? Et toi, tu tenterais le voyage ?', court='LISBONNE → SINGAPOUR', fin=['TU TENTERAIS *LE VOYAGE* ?'],
  points=[[-9.14, 38.72, 'Lisbonne'], [-3.7, 40.42, 'Madrid'], [2.35, 48.86, 'Paris'], [11.58, 48.14, 'Munich'], [16.37, 48.2, 'Vienne'], [19.04, 47.5, 'Budapest'], [23.32, 42.7, 'Sofia'], [28.95, 41.05, 'Istanbul'], [29.3, 40.93, ''], [32.85, 39.93, 'Ankara'], [44.4, 39.55, ''], [51.4, 35.7, 'Téhéran'], [59.6, 36.3, 'Mechhed'], [63.57, 39.09, ''], [64.42, 39.77, 'Boukhara'], [69.24, 41.3, 'Tachkent'], [76.9, 43.25, 'Almaty'], [80.25, 44.2, ''], [87.6, 43.8, 'Urumqi'], [103.8, 36.06, 'Lanzhou'], [104.07, 30.67, 'Chengdu'], [102.7, 25.04, 'Kunming'], [101.68, 21.19, 'Boten'], [102.6, 17.97, 'Vientiane'], [100.5, 13.75, 'Bangkok'], [100.47, 7.0, 'Hat Yai'], [101.7, 3.14, 'Kuala Lumpur'], [103.76, 1.49, 'Johor Bahru'], [103.85, 1.32, 'Singapour']],
  items=[S(4, [47, 27, 11.2, .74], ['DE LISBONNE', 'À *SINGAPOUR*', 'SANS BATEAU NI AVION ?'], route=0, pins=[[-9.14, 38.72, 'Lisbonne'], [103.85, 1.29, 'Singapour']]),
   S(6, None, ["ON TRAVERSE", "*TOUTE L'EUROPE*"], suivi=40, route=7, h='LE DÉPART'),
   S(5, [29.08, 41.06, 560], ['ON PASSE LE PONT', '*VERS L\'ASIE*'], route=8, h='1er OBSTACLE : LE BOSPHORE'),
   S(6.5, None, ['AUCUN PONT : ON LA', '*CONTOURNE PAR LE SUD*'], suivi=44, route=12, h='2e OBSTACLE : LA CASPIENNE', pins=[[50.8, 40.6, 'Mer Caspienne']]),
   S(6.5, None, ['PAR BOUKHARA, TACHKENT', '*ET ALMATY*'], suivi=44, route=17, h="L'ASIE CENTRALE"),
   S(6.5, None, ['TOUTE LA CHINE', '*PAR LA ROUTE*'], suivi=38, route=21, h='PLUS DE 4 000 KM'),
   S(5.5, None, ['LA ROUTE ENTRE AU LAOS', '*À BOTEN*'], suivi=85, route=23, h='CAP AU SUD'),
   S(5.5, None, ['ON DESCEND TOUTE', '*LA PÉNINSULE*'], suivi=55, route=27, h='THAÏLANDE, MALAISIE'),
   S(5, [103.8, 1.42, 420], ['UNE DIGUE-ROUTE DE 1 KM', 'MÈNE À *SINGAPOUR*'], route=28, h='DERNIER OBSTACLE : UNE ÎLE'),
   S(5, [47, 27, 11.2, .74], ["*EN THÉORIE*, OUI !", 'ENVIRON {km} KM DE ROUTE'], route=28, h='VERDICT')]),
 dict(num=2, titre="De l'Alaska à la Terre de Feu par la route ?", legende="De l'Alaska à la Terre de Feu par la route ? Et toi, tu tenterais le voyage ?", court='ALASKA → TERRE DE FEU', fin=['TU TENTERAIS *LE VOYAGE* ?'], coupes=[11, 20],
  points=[[-148.5, 70.2, 'Prudhoe Bay'], [-147.7, 64.8, 'Fairbanks'], [-135.05, 60.72, 'Whitehorse'], [-120.2, 55.76, ''], [-114.07, 51.05, 'Calgary'], [-104.99, 39.74, 'Denver'], [-99.5, 27.5, 'Laredo'], [-99.13, 19.43, 'Mexico'], [-90.5, 14.6, 'Guatemala'], [-84.09, 9.93, 'San José'], [-79.5, 9.0, 'Panama'], [-77.69, 8.16, 'Yaviza'], [-76.73, 8.09, 'Turbo'], [-75.56, 6.25, 'Medellín'], [-78.5, -.2, 'Quito'], [-77.04, -12.05, 'Lima'], [-70.3, -18.48, 'Arica'], [-70.65, -33.45, 'Santiago'], [-71.3, -41.1, 'Bariloche'], [-69.2, -51.62, 'Río Gallegos'], [-69.43, -52.46, ''], [-69.45, -52.56, ''], [-68.3, -54.8, 'Ushuaïa']],
  items=[S(4.5, [-95, 10, 11.5], ["DE L'ALASKA", '*À LA TERRE DE FEU*', 'PAR LA ROUTE ?'], route=0, pins=[[-68.3, -54.8, 'Ushuaïa']]),
   S(7, None, ["ON TRAVERSE L'ALASKA", '*ET LE CANADA*'], suivi=34, route=5, h='LE DÉPART'),
   S(7, None, ['LA ROUTE PANAMÉRICAINE', '*DESCEND VERS LE SUD*'], suivi=40, route=10, h='TOUT VA BIEN'),
   S(7, [-77.3, 8.3, 210], ['ENVIRON 100 KM DE JUNGLE', '*SANS AUCUNE ROUTE*'], route=12, h="L'OBSTACLE : LE DARIÉN"),
   S(7.5, None, ['DE LA COLOMBIE AU CHILI,', '*LA ROUTE REPREND*'], suivi=34, route=18, h='APRÈS LE DARIÉN'),
   S(6.5, [-69.4, -53.2, 130], ['LA TERRE DE FEU EST UNE ÎLE :', '*IL FAUT UN BAC*'], route=22, h='DERNIER OBSTACLE'),
   S(5.5, [-95, 10, 11.5], ['NON : LA ROUTE EST', '*COUPÉE AU DARIÉN*'], route=22, h='VERDICT')])]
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
# voix off (Yann) : intro, puis par item [affirmation, réponse] (vraifaux) ou une phrase par scène (frontiere), puis la fin. Nombres en toutes lettres.
VOIX = {
 ('vraifaux', 1): ["Vrai ou faux ? Spécial géographie !", [
   ["Istanbul est la capitale de la Turquie.", "Faux ! La capitale, c'est Ankara."],
   ["Le Soudan a plus de pyramides que l'Égypte.", "Vrai ! Plus de deux cents au Soudan, contre un peu plus de cent en Égypte."],
   ["Le Sahara est le plus grand désert du monde.", "Faux ! C'est l'Antarctique : il n'y pleut presque jamais."],
   ["L'Australie est plus large que la Lune.", "Vrai ! Environ quatre mille kilomètres, contre moins de trois mille cinq cents pour la Lune."],
   ["La plus longue frontière de la France est avec le Brésil.", "Vrai ! Sept cent trente kilomètres, en Guyane."]],
   "Et toi, combien de bonnes réponses ? Dis-le en commentaire !"],
 ('vraifaux', 2): ["Vrai ou faux ? Spécial géographie !", [
   ["La capitale de l'Australie, c'est Sydney.", "Faux ! C'est Canberra."],
   ["Le Nil traverse l'équateur.", "Vrai ! Le Nil Blanc sort du lac Victoria, à cheval sur l'équateur."],
   ["Le Groenland est aussi grand que l'Afrique.", "Faux ! L'Afrique est environ quatorze fois plus grande."],
   ["Rome est plus au nord que New York.", "Vrai ! Rome est à quarante et un virgule neuf degrés nord, New York à quarante virgule sept."],
   ["La Turquie est sur deux continents.", "Vrai ! Une petite partie est en Europe, à l'ouest du Bosphore."]],
   "Et toi, combien de bonnes réponses ? Dis-le en commentaire !"],
 ('frontiere', 1): [None, [
   "Pourquoi la Namibie a-t-elle un bras ?",
   "Regarde cette bande de terre : quatre cent cinquante kilomètres de long, et à peine trente-deux au plus étroit.",
   "En mille huit cent quatre-vingt-dix, ce territoire est une colonie allemande.",
   "Et Berlin a une idée : atteindre ce fleuve, le Zambèze.",
   "L'objectif ? Descendre le fleuve jusqu'à l'océan Indien.",
   "Le Royaume-Uni accepte, et cède la bande par un traité, signé le premier juillet.",
   "Sauf que… un peu plus loin, il y a les chutes Victoria. Plus de cent mètres de haut !",
   "Impossible de passer en bateau. Le rêve s'arrête là. Mais le bras, lui, est resté."],
   "Et toi, tu connais une frontière plus bizarre ? Dis-le en commentaire !"],
 ('frontiere', 2): [None, [
   "Pourquoi la Gambie est-elle si fine ?",
   "Elle n'a qu'un seul pays voisin : le Sénégal, qui l'entoure presque entièrement.",
   "Et sur presque tout le pays, elle fait moins de cinquante kilomètres de large.",
   "L'explication ? Elle suit un fleuve : le fleuve Gambie.",
   "Au dix-neuvième siècle, Londres tient le fleuve, et Paris les terres autour.",
   "En mille huit cent quatre-vingt-neuf, les deux pays se mettent d'accord sur la frontière.",
   "Résultat : c'est le plus petit pays de l'Afrique continentale."],
   "Et toi, tu connais une frontière plus bizarre ? Dis-le en commentaire !"]}
for (f, k), (a, b, c) in VOIX.items():
    ep = next(x for x in D[f] if x['num'] == k); assert len(b) == len(ep['items']); ep['voix'] = dict(intro=a, items=b, fin=c)
from itineraire import itineraire
for e in D['trajet']:
    r = itineraire(e['points'], e.get('coupes', ())); e['trace'], e['ix'] = r['trace'], r['ix']; s = f"{r['km'] // 1000 * 1000:,}".replace(',', ' ')
    for i in e['items']: i['t'] = [l.replace('{km}', s) for l in i['t']]
json.dump(D, open('episodes.json', 'w'), ensure_ascii=False)
print({k: len(v) for k, v in D.items() if k not in ('titres', 'legendes')})
