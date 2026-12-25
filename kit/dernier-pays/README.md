# Le Dernier Pays (NeuroneSat, 3e vidéo du jour, 20 h)
Tournoi de 32 pays : 31 duels, 1 par jour duel 1 publié le 21/12/2026, puis un par jour. Chaque soir le perdant est effacé de la carte, et le reste pour toute la série. Vidéo verticale de 28 à 35 s. Concept validé par Tomas le 21/12/2026. À partir du duel 6 (demande de Tomas du 25/12/2026) : intro de 1,5 s au lieu de 5 s et voix off « Yann » ; les duels 1 à 5 duraient 36,7 s, sans voix.

- `raw.json` : données du CIA World Factbook (dernière édition, 2026, copie github.com/factbook/factbook.json). `tournoi.py` : 9 critères, tirage au sort des duels et des critères (graine fixe), résultats. Ne change ni la graine, ni les données, ni l'ordre : tout le tableau en dépend.
- `config.json` : ordre des duels. `criteres_forces` : {"5":["lit","pop","vie"]} impose 3 critères à un duel, seulement si Tomas le demande et si le duel n'est pas publié. Clés : sup, lit, hau, moy, foret, pop, vie, age, aero.
- Numéro du duel = (dernier num publié dans historique.json) + 1. Après le 31, la série est finie.

## Fabriquer (dans /home/claude/dp, après setup.sh)
1. `python3 duel.py N infos` : pays, critères, valeurs, perdant, duel suivant.
2. Photo du pays PERDANT : un lieu réel et connu, vérifiable dans la description Unsplash, sans visage. photos/epNN.jpg (w=1400) + photos/epNN.json {"fichier":"photos/epNN.jpg","credit":"<Nom>","id":"<id>"} (NN sur 2 chiffres).
3. Sons Soundza dans son/ : musique.wav (cmv1bplkk000a06l24pnrfrjy), impact.wav (v4798is76cp31t1nk2gupqd6, sample fait par IA), clic.wav (cmw9slebp5klcmmztf0giiwag). Jamais dans le dépôt.
   Puis la voix (section « Voix off »), avant la planche et le rendu.
4. `python3 duel.py N planche` puis regarder planche.jpg. Corriger ce qui se chevauche ou se lit mal.
5. `python3 duel.py N vid 0 a.mp4 & python3 duel.py N vid 1 b.mp4 & wait`, concat `-c copy` vers v.mp4, puis `python3 duel.py N son v.mp4 duel-NN.mp4 S` (S = départ dans la musique, entre 0 et 80 s, à varier).
6. ffprobe (1080x1920, durée donnée par `infos`, piste audio) et 4 images extraites.

## Voix off (demande de Tomas du 25/12/2026)
Voix ElevenLabs « Yann - French Narrator & Training », voice_id `dx2ORrUlXO5zZntMhZms`, model_id `eleven_v4`, generations_count 1. Une seule génération payante par épisode (environ 215 crédits), aucune autre voix. Les images suivent la voix : ne rien caler à la main.
1. `python3 voixduel.py N texte` écrit le texte tout seul à partir des résultats : l'envoyer tel quel à mcp__ElevenLabs__creative_generate_speech.
2. Transcription : mcp__ElevenLabs__creative_transcribe_audio (eleven_scribe_v1, même flow_id, connect_from = [node_id de la voix]). creative_get_flow_run_status donne le lien du mp3 et `words_download_url` : curl vers voix/duel-NN.mp3 et voix/duel-NN.mots.json.
3. `python3 voixduel.py N caler` : texte reconnu à 85 % au moins et aucune ligne « coupe à vérifier ». duel.py trouve ensuite voix/duel-NN.json tout seul (durée, images et mixage, musique plus basse sous la voix).
- En cas d'erreur, ne jamais relancer à l'aveugle : vérifier avec creative_get_flow_node qu'aucune génération n'existe. Voix impossible 25 minutes avant 20 h, ou crédits épuisés : rendre sans voix (pas de voix/duel-NN.json, l'intro courte reste) et le signaler à Tomas.
- La voix ne va jamais dans le dépôt (seulement dans la vidéo finie).

Titre = légende : « <Pays A> ou <Pays B> : qui disparaît ce soir ? » (sans article, sans hashtag). Duel 31 : « <A> ou <B> : le dernier pays sur Terre ? ».
Contours sans enjeu politique : pas de pays au territoire fortement disputé (Maroc, Inde, Chine, Russie, Ukraine, Israël… laissés hors de la sélection).
