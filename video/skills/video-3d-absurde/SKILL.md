---
name: video-3d-absurde
description: Fabrique un short vertical 9:16 en 3D (personnages « mannequins » low-poly et objets du quotidien avec des yeux), raconté par une voix neuronale et sous-titré mot à mot en gros, incrusté sur l'image, dans le style des vidéos TikTok d'humour absurde. À partir d'un thème et de personnages, Claude écrit le script, la mise en scène, puis Blender rend la vidéo. À utiliser dès que je demande une vidéo 3D, un short ou un TikTok animé, une vidéo absurde ou « zéro logique », une histoire avec des personnages 3D, ou que je donne un thème + des personnages pour une vidéo, même si je ne dis pas « 3D ». Pour une chronique de quartier avec des personnages en blocs (boulevard, foule, nuit), utiliser plutôt video-3d-ville.
---

# Shorts 3D absurdes, commentés et sous-titrés

Chaîne : **story.json** (écrit par Claude) → **voix** locale MOSS-TTS-Nano (banque de voix), mots minutés par faster-whisper → **rendu 3D** Blender (un plan par réplique) → **montage** ffmpeg : flash, sous-titres mot à mot **brûlés sur l'image**, voix, musique facultative.

Ce que l'utilisateur donne : un **thème** et des **personnages** (en quelques mots). Tout le reste (script, décors, actions, caméra) est à la charge de Claude.

**Sans thème** (consigne « thème libre », ou seulement le style) : Claude invente le thème, les personnages et la chute, et choisit la voix dans la banque (`tts.py --liste`). Avant d'écrire, lire les titres et thèmes des épisodes déjà faits (`episodes/*.json` du dépôt) et ne pas en refaire un proche.

## Règle n° 1 : la voix (locale, banque de voix)

- La voix est produite **sur le VPS** par MOSS-TTS-Nano, qui imite un **extrait de référence** de la banque de voix. Rien ne part sur Internet, et la licence (Apache-2.0) permet des vidéos monétisées.
- `"voice"` = **nom d'une voix de la banque**. Liste avec sa description : `$VIDEO_PY <skill>/scripts/tts.py --liste`. Pour ce format, une voix sérieuse, presque solennelle (le comique vient du contraste) ; une voix inconnue arrête la chaîne avec la liste des voix.
- `"rate"` (`"+10%"`, débit de short) accélère la voix après coup ; `"seed"` (entier) change le tirage de la synthèse si une réplique sonne mal (relancer avec `--only N`) ; `"lang"` vaut `"fr"`.
- Les mots sont minutés par faster-whisper sur l'audio, puis recalés sur le texte.
- `say` dans story.json : paires `["écrit", "à dire"]` pour la prononciation. Attention : les sous-titres affichent la forme **dite** (ex. « wifi »).

## Outils (installés par `scripts/08_video.sh` du projet Agent_Vps)

- **Blender** pour Linux (`/opt/blender`, lancé par `video-blender`), moteur `cycles` (processeur). Le rendu final est allégé (image à 50 % agrandie, 8 échantillons, une image sur deux à 30 i/s) : éviter les détails minuscules et les textes fins dans le décor ; les images de contrôle (`--stills`, 50 %) donnent déjà la netteté finale.
- **ffmpeg / ffprobe** (avec libass).
- **voix-nano** (MOSS-TTS-Nano) et un Python avec faster-whisper.
- Variables fournies par le lanceur : `VIDEO_PY`, `BLENDER`, `VIDEO_MOTEUR`, `VIDEO_FILS`, `VIDEO_VOIX_DIR`, `VIDEO_WHISPER`. `make.py` les lit tout seul.
- La police des sous-titres (Montserrat ExtraBold, OFL) est fournie dans `assets/fonts/`.

## Sur le VPS (tâche lancée par l'exécuteur)

La consigne donne le **dossier de travail** (`/home/codeur/rendus/<n° de tâche>`). Tu ne peux pas faire `cd` : passe toujours `--dir <dossier>` à `make.py`, et des chemins absolus aux autres commandes.

1. **Écrire le script** (voir « Écrire l'absurde ») : 5 à 8 répliques, 15 à 30 s au total.
2. **Lire `CATALOG.md`** (décors, actions, accessoires disponibles), puis **écrire `<dossier>/story.json`** (outil Write) en partant de `assets/story.example.json` : personnages, puis un plan par réplique (décor, distribution, actions, accessoires, caméra). Varier les décors d'un plan à l'autre ; un nom inconnu arrête le rendu avec un message clair.
3. `python3 <skill>/scripts/make.py story.json --dir <dossier> --stills` → voix + **une image par plan** dans `<dossier>/stills/`.
4. **Les regarder toutes** (Read, idéalement sur une planche : `ffmpeg -y -i <dossier>/stills/s%02d.jpg -vf "scale=360:-1,tile=4x2" -frames:v 1 <dossier>/planche.jpg`). Vérifier : personnage dans le cadre, accessoires visibles, texte lisible, rien de caché. Corriger et relancer (`--only 2,4` pour quelques plans). Vérifier aussi `<dossier>/voice/timing.json`.
5. **Pas de `--preview` ni de rendu final** : écrire `<dossier>/rendu.json` = `{"skill": "video-3d-absurde", "titre": "…"}`. Le système lance alors le rendu complet (1080×1920, 30 i/s) et le montage, puis envoie la vidéo sur Telegram.
6. Copier `story.json` dans le dépôt (`episodes/<n°>.json`) et le commiter. Jamais d'image, d'audio ni de vidéo dans le dépôt.

Re-rendre un plan : `make.py story.json --dir <dossier> --stills --only 3`. Si une réplique change, sa voix est refaite (cache par texte) et les **plans suivants gardent leurs images** ; seul ce plan est à re-rendre.

## Écrire l'absurde

Le comique vient du **ton très sérieux** (conseil, règle, mode d'emploi) appliqué à des associations sans aucun lien. Squelette éprouvé :

1. **Si** tu surprends [personnage] en train de [action intime ou banale] **un** [objet ou institution incongru] [lieu]…
2. **surtout**, [réaction absurde] (« demande qui est le père », « demande-lui son code wifi »).
3. **À la place de / S'il refuse**, [échange impossible : donner de la compote à un compteur électrique].
4. [Conséquence administrative ou juridique] : amende, plainte, garde à vue, Parcoursup, impôts, contrôle technique.
5. **À ce moment-là**, [fuite ridicule : cache-toi dans un objet géant].
6. **Normalement**, [chute qui mélange l'administratif et la technologie] (« recevoir une garde à vue par Bluetooth »).

- Une réplique = une proposition = **un plan** (2 à 3,5 s). Phrases courtes, aucune explication, jamais de clin d'œil au spectateur.
- Ancrer dans le quotidien du public visé (pour la France : SNCF, Parcoursup, radar, Linky, CAF, baguette, Leboncoin).
- Les objets cités **deviennent des personnages** (`kind: object`) ou des accessoires géants (`scale` 5 à 15).
- **Ne pas recopier** les personnages, répliques ou chutes d'un créateur existant : reprendre le format, inventer le contenu.

## story.json : référence

```jsonc
{
 "voice": "conteur-grave", "rate": "+10%", "seed": 1234, "lang": "fr",
 "say": [["SNCF", "S N C F"]],
 "captions": {"size": 120, "y": 0.6, "color": "#FFFFFF", "outline": "#000000", "upper": false},
 "characters": { "<id>": { … } },
 "shots": [ { … }, … ]
}
```

### Personnages (`characters`)

**Humain** (`"kind": "human"`, valeur par défaut) : `skin`, `shirt`, `pants`, `shoes`, `shorts` (jambes nues), `sleeves` (`short` | `long` | `none`), `dress` (couleur d'une jupe ou robe), `tie` (couleur de cravate), `hair` (`short` | `bun` (chignon de mamie) | `long` | `afro` | `mohawk` | `cap` (casquette) | `none`), `hair_color`, `hat_color`, `head` (`egg` = grosse tête d'œuf), `head_scale`, `eyes` (`big`), `extras` (`glasses`, `sunglasses`, `beard`, `mustache`, `chain` (chaîne en or), `crown`, `tophat`, `helmet` (casque de chantier, `hat_color`), `headphones`), `beard_color`, `chest_text` (plaque dorée sur le torse), `height` (1 = 1,75 m).

**Objet vivant** (`"kind": "object"`) : `shape` (`box` | `egg` | `cylinder`), `size` [largeur, profondeur, hauteur] en m, `color`, `legs` (`wires` (3 câbles, compteur) | `stubs` (petites jambes) | `none`), `arms` (true/false), `arm_color`, `arm_scale`, `display` (écran vert à chiffres, ex. `"004217"`), `label` (texte sur la face), `stripe` (bande de couleur), `height`.

Chaque personnage a des yeux de dessin animé, des sourcils, un nez (humains) et une bouche animable.

### Plans (`shots[i]`)

| Clé | Rôle |
|---|---|
| `text` | La réplique (dite et sous-titrée mot à mot) |
| `set` | Un des **67 décors** de `CATALOG.md` (autoroute, ville de nuit, plage, lune, fond marin, mairie, tribunal, plateau de JT, supermarché, prison…) |
| `sky` | Change le ciel du décor : `day`, `sunset`, `night`, `space`, `overcast`, `underwater`, `indoor` |
| réglages du décor | `wall_color` (intérieurs), `set_color` (studio), `house_color`, `sofa_color`, `car_color`, `board_text` (classe), `shop_name` (boulangerie), `show_name` / `screen_text` (plateau TV), `counter_text` (mairie), `menu_text` (fast-food), `stop_name` (arrêt de bus), `label` (musée) |
| `cast` | `[{ "id", "at": [x, y], "z", "face": degrés, "pose": "sit", "seat": "stool" \| "none", "scale", "speaking": true, "still": true, "override": {…}, "actions": […] }]` |
| `props` | `[{ "type", "id", "at", "z", "rot", "rot3": [x, y, z]°, "scale", "text", "color", "hold": "id.l" \| "id.r", "offset", "appear": 0..1, "vanish": 0..1, "to": [x, y, z], "spin": tours, "bob": amplitude }]` ; `type` = un des **169 accessoires** de `CATALOG.md` |
| `camera` | `{ "shot": "close" \| "medium" \| "wide" \| "over", "target": id (personnage ou accessoire), "from": id (pour over), "angle": degrés autour de la cible, "height", "zoom", "lens", "move": "push" \| "pull" \| "pan" \| "orbit" \| "rise" \| "punch" \| "dolly_zoom" \| "static", "shake": 1 }` |
| `fx` | `["flash"]` (ouverture en blanc, comme l'original), `["fade_out"]` (dernier plan) |
| `pause` | Silence après la réplique (0,2 s par défaut) |
| `captions` | `false` pour un plan sans sous-titres |

**Repère** : la caméra regarde vers +Y ; un personnage avec `face: 0` regarde la caméra (−Y). x va vers la droite de l'image. Les décors sont posés vers +Y (mur ou maison entre y = 1,5 et 6) : garder les personnages autour de y ≈ 0.

**Actions** (chaînes ou objets `{"do", "from": 0..1, "to": 0..1, …}` en fraction du plan) : un des **103 noms** de `CATALOG.md`, avec ses paramètres (`side`: `l` | `r`, `dest`: [x, y], `height`, `depth`, `dir`, `face`, `turns`, `factor`, `from_side`, `to_side`). Ils couvrent la parole et les gestes (talk, explain, whisper, shout, give, show, point, wave, call, type, eat, drink, throw, punch, kick, hug, salute…), les émotions (shock, surprise, scared, angry, rage, sad, cry avec larmes, laugh, love, disgust, proud, bored, confused, think, idea, facepalm, shrug, sleep, yawn, wink, sweat…), le corps entier (bow, kneel, pray, sit_down, stand_up, fall, faint, lie, dab, dance, disco, celebrate, clap, flex…), les déplacements (walk, run, sneak, moonwalk, slide, jump, bounce, backflip, spin, fly, float, sink, rise, enter, exit, teleport) et les effets cartoon (pop, vanish, grow, shrink, squash, inflate, explode, stretch_tall, wobble).
- Les actions s'**enchaînent** : chacune part de la pose laissée par la précédente. `rest` ramène à la pose neutre.
- Plusieurs actions peuvent se superposer si elles touchent des parties différentes (ex. `walk` + `cry`, `sit_down` puis `laugh`).
- Un accessoire tenu (`hold`) lève automatiquement le bras qui le porte.

**Accessoires** : 169 types dans `CATALOG.md` (nourriture, objets du quotidien, mobilier, électroménager, ville, nature, véhicules, espace…). Les objets « à la main » sont centrés : posés, il faut leur donner `z`. Les objets de sol ont leur base en z = 0. Les objets muraux (horloge, cadre, miroir, coffre, écran d'appel) se placent avec `z` = hauteur de leur centre et `at` [x, ≈ 1,67] contre le mur d'un intérieur.

**Vérifier visuellement un élément du catalogue** (avant de l'utiliser pour la première fois, ou après avoir modifié le code) :
```bash
blender -b --factory-startup -P <skill>/scripts/scene3d.py -- --gallery sets|props|actions [--names a,b] --out galerie
```
Une image par élément dans `galerie/<type>/<nom>.jpg`. Après avoir ajouté un élément dans `scripts/v3d/`, régénérer le catalogue avec `scene3d.py -- --catalog <skill>/CATALOG.md`.

### Cadrage (règles apprises)

- Format **vertical** : c'est souvent la **largeur** qui coupe. Deux personnages côte à côte → `wide`, écart ≤ 1 m, caméra de face ou `angle` vers celui qui est caché.
- Plan serré sur un objet vivant (`close`) = son visage remplit l'écran, comme le compteur de l'original. Varier : `close` → `medium` → `wide` d'un plan à l'autre.
- Un accessoire qui `appear` doit être **dans le cadre** : le placer à moins de ±0,3 m (close) ou ±0,5 m (medium) en x de la cible.
- Personnage assis sur le canapé du salon : `"at": [0, 0.95], "pose": "sit", "seat": "none"`.
- Pour « se cacher dans » un objet géant : accessoire `scale` 10 à 15 à la destination, `walk` jusqu'à lui (`to` 0,55), puis `sink` (0,6 → 0,85), caméra sur l'accessoire.

## Pièges déjà rencontrés

- Blender ne résout pas les chemins relatifs depuis le dossier courant (images écrites dans `C:\stills`) : `scene3d.py` passe tout en absolu.
- La caméra se cale sur la **position, l'orientation et l'échelle de départ** du personnage (`at0`, `face0`, `s`), et sa cible ne fait que **suivre la position** (contrainte Copy Location). Sinon, avec `walk` elle se retrouve derrière lui, avec `fall_forward` elle plonge sur lui, et avec `grow` elle recule.
- Les intérieurs ont leur propre ciel (`indoor`, plus doux). Avec le ciel `day` plus le plafonnier, ils étaient surexposés.
- `shell()` et le modificateur Solidify : l'épaisseur est en mètres réels. Une valeur comme 0,3 sur un petit objet le fait exploser (burger géant).
- `drawtext` de ffmpeg plante sous Windows (fontconfig absent) : les sous-titres passent par **libass** (`ass=captions.ass:fontsdir=fonts`), avec la police copiée dans le dossier de travail.
- MOSS-TTS-Nano ne donne pas le temps des mots : `tts.py` le retrouve avec faster-whisper puis recale le texte (un mot non entendu est placé entre ses voisins). Si les sous-titres décrochent sur un plan, changer `seed` et relancer ce plan.
- PowerShell 5.1 et Bash sous Windows abîment les accents et les `\` dans les heredocs : écrire les fichiers avec l'outil Write.
