# Devine le pays (NeuroneSat, créneau de 17 h, un jour sur deux)
Quiz demandé par Tomas le 23/12/2026. Vidéo verticale de 53 s (1 minute au maximum), sans voix : 6 pays du plus facile au plus dur, 5 secondes de compte à rebours pour chacun, puis la réponse (nom, drapeau, capitale, place sur la carte). Fin : « Et toi, combien de pays as-tu trouvés ? Dis ton score sur 6 en commentaire ».

- `pays.py` : 72 pays et leurs capitales, tirage fixe. 12 épisodes sans aucun pays en double, puis nouveau tirage. Ne change ni l'ordre ni les graines. Pays au territoire fortement disputé laissés de côté.
- Numéro N = plus grand num ayant "publie": true dans historique.json, + 1 (1 si aucun).

## Fabriquer (dans /home/claude/dvp, après `bash kit/devine-pays/setup.sh`)
1. `python3 devine.py N infos` : les 6 pays.
2. Musique : `mcp__Soundza__download_sound` id `hf82izfzwmca76u4vjaa1eag` (117 s, faite par IA), curl tout de suite vers musique.wav. Jamais dans le dépôt. Sans musique, le script garde les bruitages (tic du chrono, carillon), qu'il fabrique lui-même.
3. `python3 devine.py N planche`, puis regarder planche.jpg : pays entier et lisible, rien de coupé, aucun nom affiché avant la fin du chrono.
4. `python3 devine.py N vid 0 a.mp4 & python3 devine.py N vid 1 b.mp4 & wait`, concat `-c copy` vers v.mp4, puis `python3 devine.py N son v.mp4 devine-NN.mp4 S` (S = départ dans la musique, entre 0 et 60 s, à varier).
5. ffprobe (1080x1920, 53 s, piste audio) et 4 images extraites.

Titre = légende : « Devine le pays en 5 secondes ! Et toi, combien de pays as-tu trouvés ? » Ni hashtag, ni emoji, ni liste des réponses.
