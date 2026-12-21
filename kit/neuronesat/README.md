# Kit NeuroneSat : « Et si on supprimait … ? »

Format validé par Tomas le 21/12/2026. Une vidéo verticale de géographie, entre 50 et 60 secondes, **sans voix off**. On supprime un pays, une chaîne de montagnes, un désert, un détroit… sur une carte satellite. On montre ensuite les conséquences avec des étiquettes, des flèches, des icônes et des **photos**.

## Le style (à respecter à chaque vidéo)
- 1080×1920, 30 i/s, H.264. Durée : 50 à 60 s.
- Fond : image satellite NASA Blue Marble (topo + bathymétrie), océan assombri vers le bleu sarcelle (`grade()`), vignettage.
- **Début** : titre en haut « ET SI ON *SUPPRIMAIT* / *LE …* ? ». La zone est surlignée en orange avec un contour en pointillés. Une touche **SUPPR** apparaît, le curseur clique (vers 1,8 s), puis la zone disparaît en balayage d'ouest en est.
- La zone supprimée devient le plus souvent de la **mer**, avec un rivage crédible : on bouche par inpainting à partir de la mer autour, ou avec un dégradé de haut-fond vers grand fond. Variantes possibles : une mer qui s'assèche (Gibraltar), un retour vers un état ancien (Sahara vert).
- **Sous-titres** : 1 ou 2 lignes, en capitales grasses Montserrat blanches avec contour noir, vers y = 1400. Les mots-clés sont en vert (#C8FA40) et notés `*ainsi*` dans CAPS. Ils apparaissent avec un petit « pop ».
- **Encadrés** : la fonction `tag()` de helpers.py dessine une pilule à dégradé bleu, avec reflet, liseré clair et icône dans une pastille blanche. Ne pas changer ce style.
- **Photos (obligatoires, demande de Tomas du 21/12/2026)** : 3 à 6 photos Unsplash par vidéo. Chacune est présentée comme un tirage photo (cadre blanc, légère rotation, ombre, entrée animée), avec « Photo : <Nom> / Unsplash » écrit sur le cadre. Voir `photo()` dans `exemples/indonesie_render.py`. Une photo ne doit pas cacher l'épingle ni l'étiquette dont on parle. Elle illustre le sujet sans prétendre montrer un lieu précis si ce n'est pas le cas (un volcan générique n'est pas « le Tambora »).
- Icônes Twemoji, épingles rouges, croix rouges animées, flèches épaisses à contour sombre, particules si besoin (exemple : la poussière du Sahara).
- **Structure** : accroche (0 à 2,7 s), ampleur (taille, habitants…), puis « PREMIER PROBLÈME », « DEUXIÈME PROBLÈME » et éventuellement « TROISIÈME PROBLÈME ». Ensuite « LE PLUS FOU ? » (un fait inattendu ou historique), et la **fin** : « BON… JE LE/LA REMETS ? », touche **CTRL + Z**, la zone revient avec un contour vert.
- **Son** : musique de fond Soundza (exemple « Sneaky Detective 3 », id `uovsr3h8yllzf154frbqlo76`, à prendre à un passage différent pour chaque vidéo), plus un clic de touche (id `cmw9slebp5klcmmztf0giiwag`) au clic SUPPR et au clic CTRL + Z. Récupère les fichiers avec `mcp__Soundza__download_sound` puis curl. Ne les mets **pas** dans le dépôt : la licence Soundza interdit de redistribuer un son tel quel.

## Règles de contenu
- Chaque chiffre est vérifié avec WebSearch sur une source fiable (agence officielle, NASA, NOAA, ONU, revue scientifique, grand média). Un chiffre qu'on a calculé soi-même porte « (calcul) ». Une hypothèse se termine par « ? » ou porte « (modèles) » ou « hypothèse ».
- Sujets : géographie physique, climat, nature, histoire ancienne. Pas de guerre, pas de territoire disputé, pas de sujet politique. Quand un pays habité est supprimé, on reste respectueux : on parle des habitants « à reloger », sans blague sur les gens.
- Jamais deux fois le même sujet : regarde `historique.json` et les vidéos déjà publiées.

## Fabriquer une vidéo
1. `bash kit/neuronesat/setup.sh` (télécharge Blue Marble, environ 30 Mo, ainsi que Natural Earth, la police et les icônes). Ajoute des icônes avec `EXTRA_ICONS="1f4a8 …" bash setup.sh`.
2. Dans `/home/claude/work/<sujet>/`, copie `helpers.py`, le dossier `icons/` et l'exemple le plus proche :
   - pays → mer : `indonesie_*` (îles, avec photos) ou `panama_*` ;
   - grande région → mer, plus un état alternatif : `sahara_*` (contour pris dans `regions.geojson`) ;
   - détroit bouché, mer qui s'assèche selon la profondeur : `gibraltar_*` ;
   - chaîne de montagnes : `himalaya_*` (polygone dessiné à la main).
3. **prep.py** : découpe une fenêtre de Blue Marble assez **haute**. À zoom z (en px/degré), l'écran couvre ±960/z degrés de latitude. Sinon on voit une bande vide. Le script produit `base.png`, la version modifiée et `mask.png`, avec des versions réduites `_h` (½), `_q` (¼) et `_e` (⅛) pour les zooms larges. Regarde l'aperçu `prev.jpg` (Read).
4. **render.py** : CAM (images clés t, lon, lat, zoom), CAPS, `overlay()` scène par scène, photos. Les fonctions utilitaires sont dans helpers.py (`tag`, `pin`, `cross`, `arrow`, `key`, `cursor`, `dashed_outline`, `big_text`, `life`, `ramp`…).
5. Rends 13 à 16 images fixes (`python3 render.py still 1.9 4.5 …`), assemble-les en planche et regarde-la. Vérifie qu'aucune étiquette n'est coupée au bord ou chevauchée, que les photos ne cachent rien d'important et que la caméra reste dans la carte. Corrige, puis rends la vidéo en 2 moitiés en parallèle (`render.py vid 0 T/2 a.mp4` et `render.py vid T/2 T b.mp4`), concatène avec `-c copy`, et ajoute le son :
   `[1:a]atrim=S:S+T,asetpts=PTS-STARTPTS,afade=t=in:d=0.4,afade=t=out:st=T-2.2:d=2.2,volume=0.85` plus les clics (adelay ≈ 1780 ms pour SUPPR, et l'instant du CTRL + Z), puis `amix normalize=0` et `alimiter=limit=0.95`.
6. Contrôle final : ffprobe (1080×1920, durée), et 4 images extraites de la vidéo finale.

## Titre et légende (demande de Tomas du 21/12/2026)
- Titre ET légende = seulement « Et si on supprimait <le sujet> ? » (ex. « Et si on supprimait l'Himalaya ? »). Pas de description, pas de hashtags, pas de sources ni de crédits dans la légende : les longues descriptions marchent moins bien sur TikTok. Les crédits photos restent sur les cartes photo dans la vidéo.

## Publication Buffer (testée le 21/12/2026)
- Le connecteur Buffer NeuroneSat n'accepte PAS de lien dans `assets` : il faut d'abord `mcp__Buffer_Neuronesat__upload_asset` (organizationId, url = lien raw GitHub figé, name = <fichier>.mp4), puis attendre le statut "ready" (`list_assets`), puis `assets = [{"video": {"id": "<id>"}}]` dans `create_post`. Le même identifiant sert pour les 3 réseaux.

## Pièges déjà rencontrés
- `cairocffi` : `text_extents()` renvoie un tuple ; la largeur d'avance est `[4]`.
- En warpAffine, utiliser `BORDER_CONSTANT` (couleur océan sombre (40,22,8)), jamais `BORDER_REFLECT`, qui crée des continents en miroir.
- Une zone qui touche l'océan : bouche-la par inpainting avec **seulement les pixels de mer** comme référence. Sinon des taches vertes coulent depuis la terre.
- Une étiquette près du bord : utilise `anchor='l'` ou `anchor='r'`.
- La neige (Sibérie, Groenland) peut être prise pour de l'eau par `grade()` : c'est sans gravité.
