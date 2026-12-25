# Formats géo (NeuroneSat, créneaux de 8 h et 17 h)
Demande de Tomas du 24/12/2026 : 8 nouveaux formats courts dans le roulement. Vidéos verticales de 38 à 60 s, même habillage que « Devine le pays », sans voix off, avec musique et bruitages. Fin : « ET TOI ? … DIS-LE EN COMMENTAIRE ».

| code | format | contenu |
|---|---|---|
| zoom | Zoom arrière | 3 pays, 11 s de recul, points de 10 à 1 |
| ville | Devine la ville | 6 villes, une épingle sur la carte et un indice, 5 s |
| vraifaux | Vrai ou faux | 5 affirmations, 5,5 s |
| grand | Lequel est le plus grand ? | 4 duels, puis superposition à la même échelle (projection équivalente) |
| intrus | Trouve l'intrus | 4 manches de 4 pays, 6 s |
| manquant | Quel pays a disparu ? | 6 trous dans la carte, 5 s |
| trajet | Le trajet impossible | récit : un itinéraire sur les vraies routes, ses obstacles et un compteur de km |
| frontiere | Pourquoi cette frontière est bizarre ? | récit : l'origine d'un tracé |

## Roulement (roulement.json)
Demandes de Tomas du 25/12/2026 : les DEUX créneaux (8 h et 17 h) suivent ce roulement de 10 concepts : les 8 formats du tableau, « devine » (Devine le pays, kit/devine-pays) et « supprimait » (Et si on supprimait … ?, kit/neuronesat, avec voix off et photos). « supprimait » ne passe qu'à son tour, plus tous les matins.
`ordre` = 20 créneaux, soit 2 tours : au 2e tour, les formats du matin passent le soir et inversement. `dernier` = dernière publication (position dans `ordre` en partant de 0, format, date, créneau matin ou soir). Prochain format = `ordre[position + 1]` (retour à 0 après 19). Après chaque publication, mettre `dernier` à jour.

## Fabriquer (dans /home/claude/geo, après `bash kit/formats-geo/setup.sh`)
1. Numéro N = plus grand num de ce format ayant publie = true dans historique.json, + 1 (1 si aucun). Si l'épisode N n'existe pas dans episodes.py, l'écrire (voir plus bas).
2. `python3 geo.py FORMAT N infos` donne la durée, le titre, la légende et le contenu.
3. Musique : `mcp__Soundza__download_sound` id `hf82izfzwmca76u4vjaa1eag` (117 s, faite par IA), curl tout de suite vers musique.wav. Jamais dans le dépôt. Sans musique, le script garde les bruitages.
4. `python3 geo.py FORMAT N planche`, puis regarder planche_FORMAT_NN.jpg : rien de coupé ni de superposé, aucune réponse visible avant la fin du chrono.
5. `python3 geo.py FORMAT N vid 0 a.mp4 & python3 geo.py FORMAT N vid 1 b.mp4 & wait`, concat `-c copy` vers v.mp4, puis `python3 geo.py FORMAT N son v.mp4 FORMAT-NN.mp4 S` (S = départ dans la musique, entre 0 et 55 s, à varier).
6. ffprobe (1080x1920, durée de l'étape 2, piste audio) et 4 images extraites.

## Écrire un nouvel épisode
- Dans episodes.py seulement, sur le modèle des épisodes existants, puis `python3 episodes.py`. Du plus facile au plus dur. Pas de contenu déjà pris dans un épisode du même format.
- Chaque fait, date, superficie et indice est vérifié avec WebSearch sur une source fiable. Les épisodes 1 de vraifaux, grand, trajet et frontiere sont vérifiés (24/12/2026) ; les faits des épisodes 2 et 3 restent À VÉRIFIER avant publication. Corriger ou remplacer ce qui ne se confirme pas. Un nombre calculé porte « (calcul) ».
- Codes pays = ADM0_A3 de Natural Earth. Pas de pays au territoire fortement disputé comme réponse (Maroc, Inde, Chine, Russie, Ukraine, Israël, Serbie, Géorgie…). Ni guerre, ni politique actuelle. Un itinéraire évite les zones de guerre et dit « en théorie ».
- grand : écart d'au moins 2 %, superficies totales CIA World Factbook, France = métropole.
- trajet (demande de Tomas du 24/12/2026) : le tracé suit TOUJOURS les vraies routes, jamais des lignes droites. On donne les villes de passage dans `points` ; `itineraire.py` calcule la route sur le réseau Natural Earth 10m et les kilomètres (`{km}` dans un texte = total arrondi au millier inférieur, à écrire « environ »). Regarder les distances affichées : une étape très au-dessus du vol d'oiseau, ou un raccord de plus de 5 km, cache un trou dans les données (ajouter une ville de passage). Un vrai trou sans route (Darién, bac) se met dans `coupes` : il est tracé en rouge pointillé et ne compte pas dans les km. `suivi=zoom` fait suivre la route par la caméra (34 à 85) ; `cam` donne une vue fixe. Sur la planche, vérifier que le point blanc reste à l'écran.
- Récits : 45 à 60 s, 2 lignes courtes par scène, une idée par scène. cam = [lon, lat, zoom en px par degré] ; zoom minimum 11.
- Idées. trajet : du Cap Nord à la Sicile, de Londres à Istanbul en train, le tour de la mer Noire, d'Oslo à Lisbonne. frontiere : le Lesotho entouré par l'Afrique du Sud, le Chili si long, la queue de la Croatie, le corridor de Wakhan, Brunei coupé en deux.

« ville » montre la position sur la carte, pas le plan des rues : l'image Blue Marble (500 m à 2 km par pixel) ne descend pas à l'échelle d'une ville.
