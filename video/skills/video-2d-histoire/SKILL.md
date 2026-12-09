---
name: video-2d-histoire
description: Fabrique des shorts verticaux 9:16 (TikTok, Reels, Shorts) de vulgarisation scientifique en motion design 2D (fond clair, cadres, schémas animés), avec un présentateur dessiné en bas de l'image qui explique, la voix clonée du créateur (ou une voix Azure) et des sous-titres mot à mot en gros caractères posés sur l'image. Chaque vidéo explique un phénomène ou un concept scientifique réel, avec des faits vérifiés et sourcés ; elle dure au moins une minute, et un sujet long peut être découpé en une série de 2 à 5 parties, toutes fabriquées dans la même tâche. Claude écrit le texte, dessine les schémas en SVG animé (code JavaScript), puis un navigateur sans écran rend la vidéo. À utiliser dès que je demande une vidéo, un short, un TikTok, une explication animée, une série en plusieurs parties, ou que je donne un thème pour une vidéo.
---

# Vulgarisation scientifique en motion design 2D (format TikTok)

Chaîne : **histoire.js** (écrit par Claude : phrases + dessin + animation) → **voix** de chaque phrase (`video.py voix`) → **images de contrôle** (`video.py images`) → **rendu** image par image par Chromium sans écran, puis montage ffmpeg avec la voix (`video.py rendu`, lancé par le système sur le VPS).

Rien ne demande de carte graphique : une minute de vidéo se rend en une à deux minutes sur processeur.

## Le format

- **Vertical 1080×1920, 30 images/s.**
- **Style « motion design », pour un public adulte** : fond clair uni (`PAL.fond`), traits et textes en encre foncée, un accent rouille (`PAL.accent`) et quelques couleurs qui gardent toujours le même sens (le bleu pour la lumière bleue…). Chaque scène a un **en-tête** (numéro « 01 » en accent, titre court en encre, en haut à gauche). Les schémas vivent dans des **cadres** blancs à bord foncé et ombre décalée (`cadre`), avec des **pastilles** pour les étiquettes (`pastille`) ; police Fira Sans partout. Le dessin **montre le mécanisme** : schémas, coupes, ondes, particules, flèches, courbes, barres, chiffres. Les éléments arrivent en fondu qui monte, en « pop » ou se tracent.
- **Le présentateur** : un personnage dessiné (le créateur de la chaîne, t-shirt blanc) occupe le bas de l'image pendant toute la vidéo. Le moteur l'anime seul : bouche calée sur la voix, clignements, respiration, un geste par phrase. Les gestes se choisissent avec `geste` dans une phrase (voir « Le présentateur ») ; sinon le moteur les alterne. Le présentateur suffit : pas d'autre personnage à visage.
- **Rien d'enfantin** : pas de visages sur les objets, pas de gros yeux, de joues roses, de bulles de bande dessinée ni de mascotte. Un humain dans un schéma est une silhouette simple (rond et traits), sans visage. `visage()` et `bulle()` existent dans le moteur, mais on ne s'en sert pas.
- **Un narrateur explique au grand public**, comme à un ami curieux qui n'a pas fait d'études scientifiques : clair, concret, sans ton de comptine ni blagues.
- **Sous-titres automatiques**, posés sur l'image entre les schémas et le présentateur : trois mots au plus à la fois, très gros, en encre avec un contour blanc, le mot dit en accent. Le moteur s'en charge.
- **Au moins 60 s par vidéo** (`video.py rendu` refuse en dessous). Viser 70 à 110 s par partie, soit environ **16 à 26 phrases** (une minute ≈ 150 mots).
- **Remplir l'image** : chaque scène occupe toute la largeur (x 60 à 1020) et toute la zone des schémas (y 250 à 1060, sous l'en-tête). Des schémas grands, pas un petit dessin au milieu du vide. Dès la première phrase d'une scène, son décor ou son cadre est en place (graphique vide, axes, encadrés), et les éléments arrivent ensuite dedans. Sur la planche, aucune zone de plus d'un tiers de l'image ne doit rester vide.
- **Toujours en mouvement** : ondes qui avancent, particules qui vibrent, flèches qui pulsent, courbes qui se tracent, lente rotation. Une image figée plus d'une seconde fait décrocher le spectateur.
- **Accroche dans les 3 premières secondes** : une question que tout le monde s'est posée, ou un fait vrai et surprenant (« Votre corps contient assez de fer pour faire un clou »).

### Série en plusieurs parties

Si le sujet mérite plus de 2 min, la découper en **2 à 5 parties** (5 au plus sur le VPS, réglage `video.parties_max`). Toutes les parties sont écrites, vérifiées et rendues **dans la même tâche** ; elles arrivent ensemble sur Telegram.

- Chaque partie est une vidéo complète d'au moins 60 s, qui se comprend seule.
- **Partie 2 et suivantes** : la première ou les deux premières phrases résument ce qui précède (« Dans la partie précédente, on a vu que la lumière blanche mélange toutes les couleurs… »).
- **Toutes sauf la dernière** finissent sur une question ouverte (« Mais alors, pourquoi les couchers de soleil sont-ils rouges ? »), puis une phrase d'annonce (« La suite dans la partie 2. »).
- Le moteur affiche seul « PARTIE 1/3 » au début et « SUITE : PARTIE 2 » à la fin (`partie`, `parties` dans `HISTOIRE`).
- Même palette, mêmes éléments récurrents (fonctions de dessin, couleurs) et même voix dans toutes les parties : les mettre dans **`commun.js`** (dossier de la série), chargé avant chaque `histoire.js`.

## Règle n° 1 : la voix

Sur le VPS, la voix est réglée par le système, pas par toi :
- **Voix clonée du créateur** : `video.py voix` répond « Voix clonée : faite au rendu final » et donne une **durée estimée** de la partie (règle des 60 s sur cette estimation). Rien n'est synthétisé pendant ton travail : la vraie voix est calculée au rendu final (plusieurs minutes par phrase), et les animations calées avec `sc.c`, `sc.v` et `sc.a` suivent toutes seules. `voix` et `debit` d'`HISTOIRE` sont alors ignorés ; `dire` sert toujours.
- **Voix Azure** sinon, comme ci-dessous.

Voix Azure :
- Voix neuronales de l'API Azure Speech. Le **texte des phrases part chez Microsoft**, rien d'autre.
- `voix` dans `HISTOIRE` : **la voix donnée par la consigne** (le bot Contrôle la fait tourner d'une vidéo à l'autre), sauf si l'utilisateur en demande une autre. **La même pour toutes les parties** d'une série. Sans voix dans la consigne, en choisir une dans ce tableau, en variant :

| Voix | Genre |
|---|---|
| `fr-FR-HenriNeural`, `fr-FR-LucienMultilingualNeural`, `fr-FR-RemyMultilingualNeural`, `fr-FR-JeromeNeural` | Masculin |
| `fr-FR-DeniseNeural`, `fr-FR-VivienneMultilingualNeural`, `fr-FR-JosephineNeural`, `fr-FR-CoralieNeural` | Féminin |
| `fr-BE-GerardNeural`, `fr-CH-FabriceNeural`, `fr-CA-AntoineNeural` | Masculin, accents belge, suisse, québécois |

- `debit` : `"+0%"` par défaut, de `"-8%"` (passage dense, chiffres) à `"+5%"`.
- `dire` : prononciation, paires `["écrit", "à dire"]` (`["ADN", "A D N"]`, `["CO2", "C O 2"]`, `["km/s", "kilomètres par seconde"]`). Les sous-titres gardent la forme écrite.
- Une phrase modifiée est la seule resynthétisée (cache dans `voix/`).

## Sur le VPS (tâche lancée par l'exécuteur)

La consigne donne le **dossier de travail** (`/home/codeur/rendus/<n° de tâche>`). La skill est dans `/home/codeur/.claude/skills/video-2d-histoire`. Tu ne peux pas faire `cd` : donne toujours des chemins absolus.

1. **Choisir le sujet** (voir « Écrire le texte ») et le **nombre de parties** (1 s'il tient en 2 min).
2. **Vérifier les faits** (voir « Exactitude scientifique ») et écrire `<dossier>/sources.md` : chaque chiffre et chaque affirmation non évidente, avec la source qui la confirme (titre et adresse).
3. **Écrire** avec l'outil Write : `<dossier>/commun.js` (palette, fonctions de dessin partagées ; facultatif pour une seule partie), puis `<dossier>/partie-1/histoire.js`, `<dossier>/partie-2/histoire.js`… Regarder d'abord `assets/exemple/histoire.js` (« Pourquoi le ciel est bleu » : 5 scènes, 12 phrases, environ 1 min 07) pour la syntaxe, le style et le niveau de détail attendus, **pas pour son sujet**.
4. Pour chaque partie : `python3 <skill>/scripts/video.py voix <dossier>/partie-N`. Affiche la durée de chaque phrase et **la durée de la partie** (estimée avec la voix clonée) : sous 60 s, ajouter des phrases.
5. `python3 <skill>/scripts/video.py images <dossier>/partie-N` → une image par phrase (instant où elle se termine) dans `images/pNN.jpg`, et **`planche.jpg`** (toutes en vignettes). Regarder la planche (Read), puis les images douteuses en grand. Corriger, puis relancer seulement les phrases fautives : `--phrases 3,7`.
6. Quand toutes les parties sont bonnes, écrire `<dossier>/rendu.json` :
   `{"skill": "video-2d-histoire", "titre": "<titre de la série>", "parties": <N>}`.
   **Ne lance pas `video.py rendu`** : le système rend toutes les parties après toi, puis les envoie sur Telegram.
7. Dans le dépôt, commiter seulement le texte : `episodes/<n° de tâche>/sources.md`, `episodes/<n° de tâche>/commun.js` et `episodes/<n° de tâche>/partie-N.js` (copies). Jamais d'image, d'audio ni de vidéo.

Vérifications avant `rendu.json` : chaque partie ≥ 60 s avec la voix, aucune erreur JavaScript, sous-titres lisibles (rien d'important derrière), chaque fait du texte présent dans `sources.md`, aucun visage ni personnage mignon à l'image en dehors du présentateur, et rien d'important derrière lui.

Économiser les tours : écrire chaque fichier en entier d'un coup, regarder la planche plutôt que chaque image, corriger plusieurs défauts à la fois.

## Écrire le texte

**Sans thème** (« thème libre ») : choisir un phénomène ou un concept scientifique réel (physique, astronomie, biologie, chimie, géologie, médecine, mathématiques, technique), qui répond à une question concrète ou bouscule une intuition. Lire d'abord les titres des épisodes déjà faits (`episodes/` du dépôt) et ne pas en refaire un proche. **Avec un thème** : en tirer le concept scientifique réel qui s'y rattache ; si le thème est une fiction (un personnage, une situation), expliquer la science qu'il y a derrière (« Un humain pourrait-il survivre sur Mars ? »).

Structure d'une partie :
- **Accroche** (1 ou 2 phrases) : la question, ou le fait surprenant.
- **L'intuition**, puis **le mécanisme pas à pas** : un seul concept par scène, du plus simple au plus fin. Peu de chiffres (deux ou trois par vidéo), toujours traduits en image de la vie courante (« six fois plus », « la taille d'un terrain de foot », « le tour de la Terre en une seconde »), jamais une unité savante (nanomètres, pascals, joules) dans la narration.
- **Une conséquence ou un prolongement surprenant** (« et c'est pour ça que les couchers de soleil sont rouges »), puis une phrase de fin qui boucle sur l'accroche.

Le ton :
- **Phrases courtes et parlées** (8 à 25 mots), au présent, avec les **mots de tous les jours**. Pas de jargon : on dit « des vagues plus serrées » plutôt que « une longueur d'onde plus courte », « la lumière rebondit » plutôt que « diffusion de Rayleigh », « les minuscules briques de l'air » plutôt que « molécules de diazote ». Test : un collégien comprendrait-il la phrase sans l'arrêter ? Sinon, la réécrire.
- **Un mot savant au plus par vidéo**, seulement s'il est utile à retenir, dit après l'idée qu'il nomme (« ce phénomène a un nom : … »). Pas de noms de savants, de formules ni de notations à l'oral.
- **Des images mentales** : comparer à des choses connues (une balle qui rebondit, une vague, une foule, une cuisine).
- Pas de « Salut les amis », pas de blagues, pas d'onomatopées, pas de personnages fictifs : le sujet est le héros.
- **Une phrase = un événement visible** : chaque phrase déclenche quelque chose à l'écran (schéma qui se construit, flèche, chiffre, zoom, comparaison).
- **Ne pas recopier** le texte, les schémas ou la charte graphique d'une chaîne de vulgarisation existante : reprendre le genre, inventer le contenu.

### Exactitude scientifique

- **Chaque fait est vérifié** avec WebSearch et WebFetch avant d'être écrit : chiffres, dates, noms, mécanismes. Sources sûres : organismes de recherche et agences (CNRS, Inserm, NASA, ESA, CNES, INRAE…), universités, revues scientifiques, encyclopédies (Britannica, Wikipédia avec ses références). Pas de site de « faits insolites », de blog sans source ni de réseau social. Pour un fait important ou étonnant, deux sources indépendantes.
- **Arrondir honnêtement** : « environ 450 nanomètres », « près de six fois ». Ne jamais inventer un chiffre pour faire joli ; sans source, pas de chiffre.
- **Distinguer** ce qui est établi, ce qui est probable et ce qui reste débattu (« les chercheurs pensent que… », « on ne sait pas encore… »). Aucun mythe répandu présenté comme vrai (« on n'utilise que 10 % du cerveau ») : le démonter, c'est un bon sujet.
- **Simplifier sans fausser** : une image du quotidien peut remplacer un mécanisme si elle ne fait pas croire quelque chose de faux. Les étiquettes à l'écran restent aussi simples que la narration (« BLEU », « ROUGE », pas « 450 nm »). Un schéma peut exagérer une échelle s'il le dit (« ÉPAISSEUR EXAGÉRÉE »), et une courbe peut être schématique si elle garde la bonne forme.
- Budget : 4 à 8 recherches suffisent pour un sujet ; ne pas y passer la moitié des tours.

## histoire.js : référence

```js
HISTOIRE({
  titre: "Pourquoi le ciel est bleu",
  partie: 1, parties: 3,                         // série : bandeaux automatiques
  voix: "fr-FR-HenriNeural", debit: "+0%",       // la voix donnée par la consigne
  dire: [["CO2", "C O 2"]],
  scenes: [
    {
      phrases: [
        "La lumière du Soleil est blanche.",      // dite et sous-titrée
        {texte: "Pourquoi ?", pause: 1.2},        // silence en plus après la phrase
        {texte: "…", sous_titre: false},          // dite sans sous-titre
        {texte: "Regardez.", geste: "montre"},    // geste du présentateur pour cette phrase
      ],
      fin: 0.5,                                   // temps après la dernière phrase (s)
      construire(g, sc) {                         // dessine UNE fois dans le groupe SVG g
        E("rect", {width: 1080, height: 1920, fill: PAL.fond}, g);
        const c = cadre(g, 80, 270, 920, 790);    // le cadre est là dès le début de la scène
        const o = onde(c, PAL.bleu);              // fonction de dessin (voir l'exemple)
        return (lt, t) => {                       // appelée à CHAQUE image
          // lt = temps depuis le début de la scène, t = temps de la vidéo
          o.set(120, 120 + 780 * sm(seg(lt, sc.a(1, 0), sc.a(1, .8))), 660, 90, 30, t * 6);
        };
      },
    },
  ],
});
```

**Minutage dans une scène** (en temps de scène `lt`) : `sc.c[i]` = début de la phrase i de la scène, `sc.v[i]` = durée de sa voix, **`sc.a(i, f)`** = instant où la fraction `f` de la phrase i est dite (0 = premier mot, 1 = dernier ; un mot au milieu de la phrase 1 → `sc.a(1, .5)`), `sc.d` = durée de la scène. Ces valeurs suivent la vraie voix : ne jamais écrire de secondes en dur pour caler un geste sur un mot.

**Outils du moteur** (globaux) :

| Outil | Rôle |
|---|---|
| `E(tag, attributs, parent)` | crée un élément SVG |
| `TR(el, "translate(…) rotate(…) scale(…)")` | change la transformation |
| `seg(t, a, b)` | 0 avant a, 1 après b, linéaire entre les deux |
| `sm(x)`, `back(x)` | adoucit (ease) ; rebond qui dépasse un peu (apparition « pop ») |
| `bosse(t, a, b)` | 0 → 1 → 0 entre a et b (sursaut, saut) |
| `lerp(a, b, p)`, `clamp(x, a, b)`, `wrap(x, w)` | interpolation, bornes, boucle (décor qui défile) |
| `alea(graine)` | tirage pseudo-aléatoire **reproductible** (jamais `Math.random`) |
| `cligne(t, phase)` | vrai pendant un clignement (toutes les 3,3 s) |
| `nuage(parent, x, y, s)` | nuage blanc |
| `eclat(parent, couleur)` | étincelle ou choc : `.set(x, y, progression 0..1)` |
| `PAL` | palette : `fond`, `surface`, `gris`, `encre`, `doux` (texte secondaire), `bord`, `accent`, `accentPale`, `ocre`, `ocrePale`, `vert`, `vertPale`, `bleu`, `bleuPale`, `rouge`, `violet` |
| `cadre(parent, x, y, largeur, hauteur, {fond, r})` | encadré blanc à bord foncé et ombre décalée ; renvoie son groupe (dessiner dedans) |
| `pastille(parent, x, y, "…", {fond, bord, couleur, taille})` | étiquette arrondie centrée en (x, y) ; son groupe a déjà une translation : pour l'animer, refaire `translate(x y) …` |
| `texte(parent, x, y, "…", taille, couleur, ancre, poids)` | texte en Fira Sans (poids 700 par défaut, 500 pour un texte courant) |
| `position(el, g)` | position d'un élément dans le repère de g (accrocher un fil, un objet tenu) |
| `INK` | encre (`#1F1A17`), comme `PAL.encre` |

**Recettes** (toutes dans l'exemple) : élément animé = fonction qui dessine une fois puis renvoie `set(...)` (`onde`) ; trait qui s'allonge = extrémité en `lerp(début, fin, sm(seg(...)))` ; courbe qui se trace = chemin recalculé jusqu'à la fraction `p` ; éventail ou barre qui grandit = `scale` ou `width` animés ; apparition = `scale(back(seg(...)))` ; ondes qui se propagent = cercles dont le rayon suit `wrap(t…)` et dont l'opacité baisse ; pointillés qui avancent = `stroke-dashoffset` lié à `t` ; fondu entre deux états d'un schéma = deux groupes en opacité croisée ; couleur qui vire = `melange(a, b, p)` ; géométrie calculée (intersection d'un rayon et d'un cercle) plutôt que des positions au jugé.

### Le présentateur

Le créateur de la chaîne, en illustration (six poses dans `assets/presentateur/`), au-dessus des scènes, de y ≈ 1300 jusqu'en bas. Le moteur passe d'une pose à l'autre en fondu au début de chaque phrase, colle une bouche ouverte ou fermée selon le volume de la voix, fait cligner les yeux et respirer. Gestes (`geste` dans une phrase) :

| Geste | Pose | Quand |
|---|---|---|
| `salut` | main qui salue | bonjour, au revoir (automatique sur la première phrase) |
| `ouvert` | bras ouverts | accueil, conclusion, « de partout » |
| `explique` | mains devant la poitrine | explication posée |
| `montre`, `doigt` | index levé | « regardez », un élément qui apparaît, un point important, un chiffre |
| `question` | paumes vers le haut | une question (automatique sur une phrase finie par « ? ») |
| `joie` | main qui salue | une révélation, une fin enthousiaste |
| `neutre` | bras le long du corps | une pause |

Sans `geste`, le moteur alterne `explique`, `montre`, `doigt` et `ouvert`. `presentateur: false` dans `HISTOIRE` le retire (rare). Sans `assets/presentateur/pres.json`, le moteur dessine à la place un présentateur vectoriel, avec les mêmes gestes.

### Zones de l'image

- **En-tête** : y ≈ 110 à 230 (numéro et titre de la scène).
- **Schémas** : y ≈ 250 à 1060, x 60 à 1020. Rien d'important plus bas.
- **Sous-titres** : y ≈ 1090 à 1300, posés sur l'image. Ne rien y dessiner d'important.
- **Présentateur** : y ≈ 1300 à 1920. Le fond de la scène peut continuer derrière lui, mais pas un schéma.
- **Bandeau de série** : y ≈ 150 à 230, pendant les 3 premières et les 3 dernières secondes (il passe sur l'en-tête).
- **Interface TikTok** : colonne de boutons à droite (x > 930, y 1000 à 1700) et légende en bas (y > 1700) en partie couvertes : le présentateur y est, rien d'autre.

## Pièges

- **Tout doit être déterministe** : pas de `Math.random`, `Date`, `performance.now`, ni de `setTimeout` dans histoire.js ; tout se calcule à partir de `lt` et `t`.
- **Aucune ressource externe** : le réseau est coupé pendant le rendu. Tout est dessiné en SVG (pas d'images ni de polices téléchargées).
- **Symboles** : Fira Sans a les lettres grecques, `² ³ × ± °` ; les indices, autres exposants et `→ ≈ √` viennent d'une police de secours plus grasse, et `∝` et l'exposant moins `⁻` manquent : un caractère absent s'affiche mal, le vérifier sur les images.
- Les identifiants SVG (`clipPath`, `linearGradient`) sont communs à toute la page : les préfixer par la scène (`id: "s2-ciel"`).
- Les noms déclarés dans `commun.js` (`const`, `function`) ne doivent pas être redéclarés dans `histoire.js`.
- Une erreur JavaScript arrête `video.py` avec le message et la ligne de `page.html` (fichier assemblé à côté de histoire.js) : la chercher là.
- Après un changement de phrases, relancer `voix` avant `images` : sinon les durées sont estimées (message « durées estimées »).
- Sur le PC (Windows), PowerShell et Bash abîment les accents dans les heredocs : écrire les fichiers avec l'outil Write.
