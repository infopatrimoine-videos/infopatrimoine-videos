# Formats géo (NeuroneSat, créneaux de 8 h et 17 h)
Demande de Tomas du 24/12/2026 : 8 nouveaux formats courts dans le roulement. Vidéos verticales de 38 à 60 s, même habillage que « Devine le pays », avec musique et bruitages. « vraifaux » et « frontiere » ont une voix off (voir « Voix off ») ; les 6 autres n'en ont pas. Fin : « ET TOI ? … DIS-LE EN COMMENTAIRE ».

| code | format | contenu |
|---|---|---|
| zoom | Zoom arrière | 3 pays, 11 s de recul, points de 10 à 1 ; départ serré, pays délimité dès la question |
| ville | Devine la ville | 6 villes illuminées vues de l'espace la nuit et un indice, 5 s, puis recul jusqu'à la carte |
| vraifaux | Vrai ou faux | 5 affirmations lues par la voix, 3 à 3,5 s de réflexion, puis la réponse lue |
| grand | Lequel est le plus grand ? | 4 duels, puis superposition à la même échelle (projection équivalente) |
| intrus | Trouve l'intrus | 4 manches de 4 pays, 6 s |
| manquant | Quel pays a disparu ? | 6 trous dans la carte, 5 s |
| trajet | Le trajet impossible | récit : un itinéraire sur les vraies routes, ses obstacles et un compteur de km |
| frontiere | Pourquoi cette frontière est bizarre ? | récit raconté par la voix : l'origine d'un tracé |

## Roulement (roulement.json)
Demandes de Tomas du 25/12/2026 : les DEUX créneaux (8 h et 17 h) suivent ce roulement de 10 concepts : les 8 formats du tableau, « devine » (Devine le pays, kit/devine-pays) et « supprimait » (Et si on supprimait … ?, kit/neuronesat, avec voix off et photos). « supprimait » ne passe qu'à son tour, plus tous les matins.
`ordre` = 20 créneaux, soit 2 tours : au 2e tour, les formats du matin passent le soir et inversement. `dernier` = dernière publication (position dans `ordre` en partant de 0, format, date, créneau matin ou soir). Prochain format = `ordre[position + 1]` (retour à 0 après 19). Après chaque publication, mettre `dernier` à jour.

## Fabriquer (dans /home/claude/geo, après `bash kit/formats-geo/setup.sh`)
1. Numéro N = plus grand num de ce format ayant publie = true dans historique.json, + 1 (1 si aucun). Si l'épisode N n'existe pas dans episodes.py, l'écrire (voir plus bas).
2. `python3 geo.py FORMAT N infos` donne la durée, le titre, la légende et le contenu.
3. Musique : `mcp__Soundza__download_sound` id `hf82izfzwmca76u4vjaa1eag` (117 s, faite par IA), curl tout de suite vers musique.wav. Jamais dans le dépôt. Sans musique, le script garde les bruitages.
   Pour vraifaux et frontiere : faire la voix maintenant (section « Voix off »), avant la planche et le rendu.
4. `python3 geo.py FORMAT N planche`, puis regarder planche_FORMAT_NN.jpg : rien de coupé ni de superposé, aucune réponse visible avant la fin du chrono.
5. `python3 geo.py FORMAT N vid 0 a.mp4 & python3 geo.py FORMAT N vid 1 b.mp4 & wait`, concat `-c copy` vers v.mp4, puis `python3 geo.py FORMAT N son v.mp4 FORMAT-NN.mp4 S` (S = départ dans la musique, entre 0 et 55 s, à varier).
6. ffprobe (1080x1920, durée de l'étape 2, piste audio) et 4 images extraites.

## Voix off : vraifaux et frontiere (demande de Tomas du 25/12/2026)
Voix ElevenLabs « Yann - French Narrator & Training », voice_id `dx2ORrUlXO5zZntMhZms`, model_id `eleven_v4`, generations_count 1. Une seule génération payante par vidéo (environ 330 crédits), aucune autre voix. Les images suivent la voix : ne rien caler à la main.
1. Texte dans `VOIX` (episodes.py) : `intro`, `items` et `fin`. vraifaux : un couple [affirmation, réponse] par affirmation, la réponse commence par « Vrai ! » ou « Faux ! ». frontiere : une phrase par scène, dans l'ordre (la 1re scène est le titre), sans intro. Nombres et unités en toutes lettres, 550 à 700 caractères, fin « Et toi, … ? Dis-le en commentaire ! ». La voix ne dit que des faits vérifiés, et rien qui contredise l'écran. Puis `python3 episodes.py`.
2. `python3 voixgeo.py FORMAT N texte` affiche le texte à envoyer tel quel à mcp__ElevenLabs__creative_generate_speech. Les faits doivent être vérifiés AVANT (chaque reprise coûte des crédits).
3. Transcription : mcp__ElevenLabs__creative_transcribe_audio (eleven_scribe_v1, connect_from = node_id de la voix). creative_get_flow_run_status donne le lien du mp3 et `words_download_url` : curl vers voix/FORMAT-NN.mp3 et voix/FORMAT-NN.mots.json.
4. `python3 voixgeo.py FORMAT N caler` : texte reconnu à 85 % au moins et aucune ligne « coupe à vérifier ». Ensuite `infos` (60 s au maximum), planche, rendu et son comme d'habitude : geo.py trouve voix/FORMAT-NN.json tout seul.
- En cas d'erreur, ne jamais relancer à l'aveugle : vérifier avec creative_get_flow_node qu'aucune génération n'existe. Si la voix est toujours impossible 25 minutes avant la publication, ou si les crédits sont épuisés, rendre la vidéo sans voix (ne pas créer voix/FORMAT-NN.json) et le signaler à Tomas.
- La voix ne va jamais dans le dépôt (seulement dans la vidéo finie).

## Écrire un nouvel épisode
- Dans episodes.py seulement, sur le modèle des épisodes existants, puis `python3 episodes.py`. Du plus facile au plus dur. Pas de contenu déjà pris dans un épisode du même format.
- Chaque fait, date, superficie et indice est vérifié avec WebSearch sur une source fiable. Les épisodes 1 de vraifaux, grand, trajet et frontiere sont vérifiés (24/12/2026) ; les faits des épisodes 2 et 3 restent À VÉRIFIER avant publication. Corriger ou remplacer ce qui ne se confirme pas. Un nombre calculé porte « (calcul) ».
- Codes pays = ADM0_A3 de Natural Earth. Pas de pays au territoire fortement disputé comme réponse (Maroc, Inde, Chine, Russie, Ukraine, Israël, Serbie, Géorgie…). Ni guerre, ni politique actuelle. Un itinéraire évite les zones de guerre et dit « en théorie ».
- grand : écart d'au moins 2 %, superficies totales CIA World Factbook, France = métropole.
- trajet (demande de Tomas du 24/12/2026) : le tracé suit TOUJOURS les vraies routes, jamais des lignes droites. On donne les villes de passage dans `points` ; `itineraire.py` calcule la route sur le réseau Natural Earth 10m et les kilomètres (`{km}` dans un texte = total arrondi au millier inférieur, à écrire « environ »). Regarder les distances affichées : une étape très au-dessus du vol d'oiseau, ou un raccord de plus de 5 km, cache un trou dans les données (ajouter une ville de passage). Un vrai trou sans route (Darién, bac) se met dans `coupes` : il est tracé en rouge pointillé et ne compte pas dans les km. `suivi=zoom` fait suivre la route par la caméra (34 à 85) ; `cam` donne une vue fixe. Sur la planche, vérifier que le point blanc reste à l'écran.
- Récits : 45 à 60 s, 2 lignes courtes par scène, une idée par scène. cam = [lon, lat, zoom en px par degré] ; zoom minimum 11.
- Idées. trajet : du Cap Nord à la Sicile, de Londres à Istanbul en train, le tour de la mer Noire, d'Oslo à Lisbonne. frontiere : le Lesotho entouré par l'Afrique du Sud, le Chili si long, la queue de la Croatie, le corridor de Wakhan, Brunei coupé en deux.

## zoom : cadrage serré et pays délimité (demande de Tomas du 25/12/2026)
Le départ est serré (z = 700 px par degré par défaut, environ 1,5° de large) et, pendant toute la question, le pays est éclairé, le reste assombri, et sa frontière est tracée en blanc. Le point de départ `de` doit montrer une frontière ou une côte du pays dès la première image, jamais un intérieur sans repère. Sur la planche, vérifier que la 1re image montre bien un bout de frontière.

## ville : la photo de nuit (demande de Tomas du 25/12/2026)
La ville apparaît illuminée, vue de près, sur une vraie photo de nuit prise depuis la Station spatiale. À la réponse, la caméra recule d'un trait jusqu'à la carte du pays. Jamais de simple épingle sur la carte pendant la question.
- 12 photos dans nuit/ (épisodes 1 et 2). nuit/villes.json : iss = numéro de la photo NASA, c = point visé dans la photo, s = échelle, p = repères [x, y, longitude, latitude] (3 au minimum, bien écartés et non alignés) qui posent la photo à sa place sur la carte.
- Nouvelle ville : chercher avec WebSearch « <ville> at night astronaut photograph 400 mm » pour trouver un numéro ISSnnn-E-nnnnn sur un site de la NASA. Le shell ne peut pas télécharger eol.jsc.nasa.gov : ouvrir https://eol.jsc.nasa.gov/DatabaseImages/ESC/large/ISSnnn/ISSnnn-E-nnnnn.JPG avec mcp__remote-browser__ (fenêtre 1488×992), prendre 4 captures browser_take_screenshot (region = un quart de la fenêtre, scale 4), puis assembler les 4 images rangées dans /tmp/claude-tool-results. Tourner la photo pour avoir à peu près le nord en haut. Vérifier l'identité de la ville sur la page de la NASA et l'orientation avec un fleuve, une côte ou un aéroport.
- Si le navigateur n'est pas disponible, refaire un épisode avec 6 des 12 photos en changeant le cadrage (c, s) et les villes associées, et le signaler à Tomas.
- La mention « Photos de nuit : NASA, Station spatiale » est dans la vidéo, à la fin ; rien dans la légende.
