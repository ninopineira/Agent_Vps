---
name: video-3d-ville
description: Fabrique un short vertical 9:16 en 3D où un narrateur raconte une histoire complète (conte, légende, mystère, histoire tendre ou drôle) dans un petit monde peuplé de personnages en blocs style jouet / jeu vidéo : ville haussmannienne, village avec école et boulangerie, port de pêche sur une île avec phare, chambre. Inclut foule, jour, nuit, orage et pluie, flashbacks noir et blanc, écrans partagés, fantômes, monstres et personnages lumineux, avec des sous-titres mot à mot incrustés. À partir d'un thème et de personnages, Claude écrit l'histoire, la mise en scène, puis Blender rend la vidéo. À utiliser dès que je demande une histoire racontée en 3D, une vidéo avec des personnages style Roblox / blocs, un conte, une légende, une histoire de village, de ville ou de quartier, ou que je donne un thème + des personnages pour une vidéo de ce type.
---

# Histoires racontées en 3D (personnages en blocs)

Chaîne : **story.json** (écrit par Claude) → **voix** locale MOSS-TTS-Nano (banque de voix), mots minutés par faster-whisper → **rendu 3D** Blender (un plan par phrase) → **montage** ffmpeg : flash, noir et blanc, écran partagé, sous-titres mot à mot **brûlés sur l'image**, voix, musique facultative.

Ce que l'utilisateur donne : un **thème** et des **personnages**. Tout le reste (histoire, décors, actions, caméra) est à la charge de Claude.

**Sans thème** (consigne « thème libre », ou seulement le style) : Claude invente le thème, les personnages et la chute, et choisit la voix dans la banque (`tts.py --liste`). Avant d'écrire, lire les titres et thèmes des épisodes déjà faits (`episodes/*.json` du dépôt) et ne pas en refaire un proche.

Même moteur que `video-3d-absurde` (ses actions, accessoires et décors sont tous disponibles), avec en plus des **mondes** et des **outils de narration**.

**Le format** (tiré de trois vidéos de référence, chacune avec un sujet différent : un laitier magique en ville, un enfant fantôme dans un village, un serpent de mer sur une île) :
- un narrateur raconte une histoire complète, de 1 à 2 min 30, dans un petit monde fixe où l'on revient sans cesse ;
- des personnages en blocs reconnaissables ;
- un élément **particulier à chaque histoire** (une créature, un pouvoir, un objet, un secret) ;
- une phrase par plan, sous-titres un mot à la fois.

Le sujet change à chaque vidéo : **ne jamais réutiliser par défaut** les éléments d'un exemple (trend, cafards, laitier, fantôme, serpent…).

| Outil | Dans la skill |
|---|---|
| Personnages en blocs (tête cubique, yeux noirs brillants, joues roses) | `"kind": "bloc"` (par défaut) |
| Mondes | `boulevard` (ville haussmannienne, guirlandes, mairie), `village` (école en brique, boulangerie, glacier, maisons colorées, fontaine, mairie), `port` (île, quai, barques, palmiers, fanions, phare), `chambre`, plus les 67 décors de la skill absurde (classe, cuisine, salon, forêt, plage, fond marin…) ; versions `_nuit` |
| Ambiance | `sky` (`day`, `sunset`, `night`, `storm`, `overcast`, `underwater`), `rain`, `lightning` |
| Foule | clé de plan `crowd` |
| Surnaturel | personnage `glow` (lumineux) ou `ghost` (translucide), accessoires `monstre_marin`, `oeil_geant`, `bulles` |
| Narration | `fx: bw` (flashback), `split` (deux réactions), `flash`, `fade_out`, insert sur un objet (`camera.target` = accessoire), `pancarte` (message écrit) |
| Sous-titres un mot à la fois, minuscules, blancs, fin contour et ombre douce, vers 61 % de la hauteur | style par défaut de `assemble.py` |

## Règle n° 1 : la voix (locale, banque de voix)

- La voix est produite **sur le VPS** par MOSS-TTS-Nano, qui imite un **extrait de référence** de la banque de voix. Rien ne part sur Internet, et la licence (Apache-2.0) permet des vidéos monétisées.
- `"voice"` = **nom d'une voix de la banque**. Liste avec sa description : `$VIDEO_PY <skill>/scripts/tts.py --liste`. Choisir celle qui colle au ton de l'histoire (conteur posé par défaut) ; une voix inconnue arrête la chaîne avec la liste des voix.
- `"rate"` (`"+8%"` par défaut ici) accélère ou ralentit la voix après coup ; `"seed"` (entier) change le tirage de la synthèse si une phrase sonne mal (relancer avec `--only N`) ; `"lang"` vaut `"fr"`.
- Les mots sont minutés par faster-whisper sur l'audio, puis recalés sur le texte : les sous-titres affichent toujours **le texte écrit** (après `say`).
- `say` dans story.json : paires `["écrit", "à dire"]` pour la prononciation. Attention : les sous-titres affichent la forme **dite**.

## Outils (installés par `scripts/08_video.sh` du projet Agent_Vps)

- **Blender** pour Linux (`/opt/blender`, lancé par `video-blender`), moteur `cycles` (processeur). Le rendu final est allégé (image à 50 % agrandie, 8 échantillons, une image sur deux à 30 i/s) : éviter les détails minuscules et les textes fins dans le décor ; les images de contrôle (`--stills`, 50 %) donnent déjà la netteté finale.
- **ffmpeg / ffprobe** (avec libass).
- **voix-nano** (MOSS-TTS-Nano) et un Python avec faster-whisper.
- Variables fournies par le lanceur : `VIDEO_PY`, `BLENDER`, `VIDEO_MOTEUR`, `VIDEO_FILS`, `VIDEO_VOIX_DIR`, `VIDEO_WHISPER`. `make.py` les lit tout seul.
- La police des sous-titres (Montserrat ExtraBold, OFL) est fournie dans `assets/fonts/`.

## Sur le VPS (tâche lancée par l'exécuteur)

La consigne donne le **dossier de travail** (`/home/codeur/rendus/<n° de tâche>`). Tu ne peux pas faire `cd` : passe toujours `--dir <dossier>` à `make.py`, et des chemins absolus aux autres commandes.

1. **Écrire l'histoire** (voir « Écrire l'histoire ») : 10 à 25 phrases. Sur le VPS, viser **60 à 90 s** : le rendu sur processeur se compte en heures.
2. **Lire `CATALOG.md`**, puis **écrire `<dossier>/story.json`** (outil Write). Regarder `assets/story.example.json` (« Bonne nuit, la mer », 14 plans) pour la syntaxe de tous les outils, pas pour son sujet.
3. `python3 <skill>/scripts/make.py story.json --dir <dossier> --stills` → voix + **une image par plan** dans `<dossier>/stills/` (moitié de la taille finale, 8 échantillons ; compter de quelques secondes à une minute par plan). Un plan `split` donne `sNNa.jpg` et `sNNb.jpg`.
4. **Les regarder toutes** (Read), idéalement sur une planche : `ffmpeg -y -i <dossier>/stills/s%02d.jpg -vf "scale=270:-1,tile=5x2" -frames:v 1 <dossier>/planche.jpg`. Corriger et relancer seulement les plans fautifs (`--only 2,4`). Vérifier aussi `<dossier>/voice/timing.json` : durées plausibles, mots tous présents.
5. **Pas de `--preview` ni de rendu final** : écrire `<dossier>/rendu.json` = `{"skill": "video-3d-ville", "titre": "…"}`. Le système lance alors le rendu complet (1080×1920, 30 i/s) et le montage, puis envoie la vidéo sur Telegram.
6. Copier `story.json` dans le dépôt (`episodes/<n°>.json`) et le commiter : c'est la mémoire de la série. Jamais d'image, d'audio ni de vidéo dans le dépôt.

Re-rendre un plan : `make.py story.json --dir <dossier> --stills --only 3` (les autres images sont gardées). Si une phrase change, sa voix est refaite (cache par texte).

## Écrire l'histoire

Un **conteur** raconte, au passé, une histoire qui a un début, un milieu et une fin, dans un lieu qui a un nom (« Sur l'île de Pointe-Grise… », « Dans notre ville… », « À l'école du village… »). Le ton est simple et parlé, avec de l'émotion. L'humour, le frisson ou la tendresse viennent de l'histoire elle-même, pas de blagues.

**Choisir d'abord l'élément particulier** à partir du thème donné : une créature, un pouvoir, un objet magique, un secret, une malédiction, un nouveau venu bizarre. Toute l'histoire tourne autour de lui ; il apparaît rarement, et tard.

Arcs qui marchent (en choisir un, ou les mélanger) :
- **Mystère du quotidien** : une habitude du lieu → un détail bizarre qui se répète → l'enquête (soupçons, flashback) → la révélation de nuit → la chute (le héros a changé).
- **Légende** : la légende racontée par les anciens → personne n'y croit → la nuit de l'orage → la rencontre (œil, silhouette, créature) → le choix du héros → la vérité sur la légende.
- **Histoire tendre** : un nouveau venu différent (invisible, géant, muet, fantôme…) → rejeté ou ignoré → une petite attention → l'amitié → une perte ou une séparation → un geste qui reste (une pancarte, un objet, un rituel).
- **Twist final** : une dernière phrase qui renverse tout (« Personne n'a osé lui dire que Marius était parti depuis dix ans »).

Règles :
- Une phrase = **un plan** (3 à 7 s). Revenir souvent au **lieu-repère** en variant jour, nuit, orage, large, moyen et gros plan.
- Les héros sont reconnaissables de loin : une couleur, un chapeau, un maillot à numéro.
- Montrer les émotions en **gros plan** (`close` + action d'émotion). Mettre les objets importants en insert (`close` sur l'accessoire).
- Les grands moments ont leur effet : `flash` à l'arrivée du surnaturel, `bw` pour un souvenir, `split` pour deux réactions, `fade_out` à la fin.
- **Ne pas recopier** les personnages, histoires ou chutes d'un créateur existant : reprendre le format, inventer le contenu.

## story.json : référence

```jsonc
{
 "voice": "conteur-grave", "rate": "+8%", "seed": 1234, "lang": "fr",
 "say": [["SNCF", "S N C F"]],
 "captions": {"size": 88, "y": 0.61, "color": "#FFFFFF", "outline": "#1a1a1a", "border": 3, "shadow": 5, "upper": false},
 "characters": { "<id>": { … } },
 "shots": [ { … }, … ]
}
```

### Personnages (`characters`)

**Bloc** (`"kind": "bloc"`, valeur par défaut) :
- Couleurs : `skin`, `shirt`, `pants`, `shoes`, `hand_color`, `shorts`, `sleeves` (`long` par défaut, `short`).
- Torse : `dress` (jupe), `tie`, `collar`, `number` (gros numéro de maillot, `number_color`), `chest_text`.
- Coiffure : `hair` (`flat` (brosse), `bun`, `long`, `curly`, `afro`, `cap`, `beanie`, `none`), avec `hair_color` et `hat_color`.
- Visage : `eyes` (`big` = gros yeux blancs à pupilles), `blush` (true par défaut), `brow_color`, `head_scale`, `height`.
- `extras` :
  - chapeaux : `beret`, `tophat`, `toque` (casquette blanche de laitier ou de marin), `crown`, `headphones` ;
  - visage : `glasses`, `sunglasses`, `mustache`, `beard` (`beard_color`), `milk` (moustache de lait), `antennae` (insecte) ;
  - tenue : `sash` (écharpe tricolore de maire), `bowtie`, `buttons`.
- `glow` (true ou 1 à 2) : personnage lumineux. `ghost` (true ou une opacité de 0,2 à 0,5) : personnage translucide (fantôme, invisible, souvenir).

Les types `human` et `object` de video-3d-absurde restent disponibles.

### Plans (`shots[i]`)

| Clé | Rôle |
|---|---|
| `text` | La phrase (dite et sous-titrée mot à mot) |
| `set` | `boulevard`, `village`, `port` (et leurs versions `_nuit`), `chambre`, ou un des autres décors de `CATALOG.md` |
| `sky` | `day`, `sunset`, `night`, `storm` (orage : ciel noir-bleu), `overcast`, `underwater`… (`chambre` + `night` = murs bleu nuit) |
| `rain` | `true` ou `{"density": 700}` : pluie qui tombe en boucle autour de l'origine |
| `lightning` | `true` ou liste d'instants `[0.3, 0.8]` (fractions du plan) : éclairs |
| réglages du décor | `clock` (heure du réveil de la chambre), `wall_color`, `bed_color`, `mairie_text`, `coins` (boulevard), `banners` (bannières du phare), `seed` (autre tirage des façades) |
| `crowd` | `{ "n": 20, "area": [x0, y0, x1, y1], "do": "idle" \| "dance" \| "cheer" \| "clap" \| "wave" \| "walk" \| "jump" \| "disco", "dir": [dx, dy] (pour walk), "face": degrés, "cafards": 0..1 (proportion de passants-insectes à antennes), "seed" }`. Garder la zone **derrière** les personnages principaux (y ≥ 1,5) |
| `cast` | `[{ "id", "at": [x, y], "z", "face": degrés, "pose": "sit", "scale", "speaking": true, "still": true, "override": {…}, "actions": […] }]` |
| `props` | `[{ "type", "id", "at", "z", "rot", "rot3", "scale", "text", "color", "hold": "id.l" \| "id.r", "appear", "vanish", "to", "spin", "bob" }]` |
| `camera` | `{ "shot": "close" \| "medium" \| "wide" \| "over", "target", "from", "angle", "height", "zoom", "lens", "move": "push" \| "pull" \| "pan" \| "orbit" \| "rise" \| "punch" \| "dolly_zoom" \| "static", "shake" }` |
| `split` | À la place de `camera` : **deux** caméras `[{…}, {…}]`, rendues en deux panneaux verticaux côte à côte sur fond marron à liseré doré |
| `fx` | `flash` (flash blanc d'entrée), `bw` (noir et blanc), `fade_out` (fondu au noir final) ; combinables |
| `pause` | Silence après la phrase (0,2 s par défaut) |
| `captions` | `false` pour un plan sans sous-titres |

**Repère** : la caméra regarde vers +Y ; `face: 0` = le personnage regarde la caméra. `camera.angle` est **relatif à l'orientation de départ de la cible** : avec `face: 180` (personnage tourné vers le fond), `angle: 0` le filme quand même de face, alors que `angle: 180` le filme de dos.
- `boulevard` et `village` : allée piétonne de x = −6 à 6, qui file vers la mairie (y = 60 ; y = 46 pour le village). Arbres et lampadaires à x = ±6, façades à x = ±9.
- `port` : quai entre y = −7 et 6, mer au-delà, maisons à x = ±11, phare vers (13, 38). Un personnage qui regarde la mer : `face` 150 à 180.

**Actions** : les **103 actions** de `CATALOG.md` (talk, explain, eat, drink, dance, cheer, sleep, lie, confused, think, angry, shrug, float, walk, run…). Elles s'enchaînent ; `rest` ramène à la pose neutre.

**Accessoires propres à ce monde** :
- maison : `reveil` (text = heure), `table_chevet`, `lampe_chevet`, `tapis`, `fenetre` ;
- objets : `bonbonne`, `lait` (`empty: true` = vide), `verre_lait`, `doudou`, `pomme_rouge`, `pancarte` (text, `|` = retour à la ligne), `choc` (traits d'emphase) ;
- rue et bâtiments : `arbre_rond`, `lampadaire_paris`, `potelet`, `lanterne`, `guirlande`, `fanions`, `immeuble_paris`, `maison_couleur`, `ecole`, `commerce` (text = enseigne), `mairie`, `phare` ;
- légende : `monstre_marin`, `oeil_geant`, `bulles`.

Plus les 169 autres du catalogue (parapluie, croissant, carton `box` avec texte, barque…).

**Vérifier un élément** : `blender -b --factory-startup -P <skill>/scripts/scene3d.py -- --gallery sets|props|actions [--names a,b] --out galerie`. Après un ajout dans `scripts/v3d/`, régénérer `CATALOG.md` avec `scene3d.py -- --catalog <skill>/CATALOG.md`.

### Cadrage (règles apprises)

- `close` sur un bloc = tête et haut des épaules ; `medium` = jusqu'aux genoux ; `wide` + `zoom` 0,35 à 0,6 + `height` 1 à 3 = plan d'ensemble du lieu avec la foule.
- Plan de paysage sans personnage (le phare dans l'orage) : poser un petit accessoire repère (`box`, `size` [0.1, 0.1, 0.1]) et le viser en `wide` avec un petit `zoom` (0,1 à 0,2).
- Monstre ou gros accessoire en plan large : `zoom` 2 environ, sinon il est minuscule.
- Héros allongé dans le lit de la `chambre` : `"at": [0, -0.35], "z": 0.48, "actions": ["lie", "sleep"]`, caméra `wide`, `zoom` 1,5, `angle` 30, `height` 0,6. Assis dans le lit : `"at": [0, 0.9], "z": 0.08, "pose": "sit", "seat": "none"`.
- `split` : les panneaux sont très étroits, n'y mettre que des `close`.
- `glow` de 1 à 1,5, plutôt de nuit ; au-delà, le personnage devient une tache blanche.
- Un personnage qui marche vers la caméra (`walk`) en `medium` finit coupé : utiliser `wide`.

## Pièges déjà rencontrés

- **Eevee rend tout noir au-delà de quelques milliers d'objets** : les grands décors (boulevard, village, port) et la pluie sont fusionnés en un seul objet après leur construction (`merge()` dans `v3d/ville.py`). Tout nouveau grand décor doit en faire autant.
- Le tampon d'ombres d'Eevee est porté à 1 Go (`shadow_pool_size`) : avec la valeur par défaut, le village et la foule saturent (« Shadow buffer full »).
- Le halo lumineux vient du compositeur (nœud Glare « Bloom », seuil 1) : seules les matières émissives (`glow`) brillent.
- Blender ne résout pas les chemins relatifs depuis le dossier courant : `scene3d.py` passe tout en absolu.
- La caméra se cale sur la **position, l'orientation et l'échelle de départ** du personnage, et sa cible ne fait que suivre sa position.
- `drawtext` de ffmpeg plante sous Windows (fontconfig absent) : les sous-titres passent par **libass** avec la police copiée dans le dossier de travail.
- MOSS-TTS-Nano ne donne pas le temps des mots : `tts.py` le retrouve avec faster-whisper puis recale le texte (un mot non entendu est placé entre ses voisins). Si les sous-titres décrochent sur un plan, changer `seed` et relancer ce plan.
- PowerShell 5.1 et Bash sous Windows abîment les accents et les `\` dans les heredocs : écrire les fichiers avec l'outil Write.
