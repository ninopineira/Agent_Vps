---
name: video-2d-histoire
description: Fabrique des shorts verticaux 9:16 (TikTok, Reels, Shorts) en dessin animé 2D vectoriel, racontés par une voix neuronale Azure et sous-titrés mot à mot en gros caractères. Chaque vidéo dure au moins une minute ; une histoire longue peut être découpée en une série de 2 à 5 parties, toutes fabriquées dans la même tâche. Claude écrit l'histoire, dessine personnages et décors en SVG animé (code JavaScript), puis un navigateur sans écran rend la vidéo. À utiliser dès que je demande une vidéo, un short, un TikTok, une histoire animée ou racontée, une série en plusieurs parties, ou que je donne un thème ou des personnages pour une vidéo.
---

# Histoires en dessin animé 2D (format TikTok)

Chaîne : **histoire.js** (écrit par Claude : phrases + dessin + animation) → **voix Azure** de chaque phrase (`video.py voix`) → **images de contrôle** (`video.py images`) → **rendu** image par image par Chromium sans écran, puis montage ffmpeg avec la voix (`video.py rendu`, lancé par le système sur le VPS).

Rien ne demande de carte graphique : une minute de vidéo se rend en une à deux minutes sur processeur.

## Le format

- **Vertical 1080×1920, 30 images/s.** Dessin plat : contours foncés épais (`INK`, 6 à 10 px), formes arrondies, couleurs vives et douces, gros yeux expressifs. Pas de dégradés compliqués ni de détails minuscules.
- **Un narrateur raconte** ; les personnages ne parlent pas avec leur propre voix (leurs paroles passent par le narrateur ou par une bulle dessinée).
- **Sous-titres automatiques** : trois mots au plus à la fois, très gros, blancs à contour noir, le mot dit en jaune. Le moteur s'en charge.
- **Au moins 60 s par vidéo** (`video.py rendu` refuse en dessous). Viser 70 à 110 s par partie, soit environ **18 à 28 phrases** (une minute ≈ 150 mots).
- **Toujours en mouvement** : clignements, respiration, vagues, nuages, décor qui défile. Une image figée plus d'une seconde fait décrocher le spectateur.
- **Accroche dans les 3 premières secondes** : la première phrase pose le personnage et son problème, ou une situation absurde.

### Série en plusieurs parties

Si l'histoire mérite plus de 2 min, la découper en **2 à 5 parties** (5 au plus sur le VPS, réglage `video.parties_max`). Toutes les parties sont écrites, vérifiées et rendues **dans la même tâche** ; elles arrivent ensemble sur Telegram.

- Chaque partie est une vidéo complète d'au moins 60 s, qui se comprend seule.
- **Partie 2 et suivantes** : la première ou les deux premières phrases résument ce qui précède (« Dans la partie précédente, Gérard avait quitté sa cuisine… »).
- **Toutes sauf la dernière** finissent sur un suspense, puis une phrase d'annonce (« La suite dans la partie 2. »).
- Le moteur affiche seul « PARTIE 1/3 » au début et « SUITE : PARTIE 2 » à la fin (`partie`, `parties` dans `HISTOIRE`).
- Mêmes personnages, mêmes décors et même voix dans toutes les parties : les mettre dans **`commun.js`** (dossier de la série), chargé avant chaque `histoire.js`.

## Règle n° 1 : la voix (Azure)

- Voix neuronales de l'API Azure Speech. Le **texte des phrases part chez Microsoft**, rien d'autre.
- `voix` dans `HISTOIRE` : une voix Azure. Choisir selon le ton ; **la même pour toutes les parties** d'une série.

| Voix | Genre | Ton |
|---|---|---|
| `fr-FR-RemyMultilingualNeural` | Masculin | expressif, vivant : **par défaut** pour l'humour |
| `fr-FR-HenriNeural` | Masculin | posé, conteur |
| `fr-FR-VivienneMultilingualNeural` | Féminin | expressive, chaleureuse |
| `fr-FR-DeniseNeural` | Féminin | claire, neutre |
| `fr-FR-EloiseNeural` | Féminin | jeune |
| `fr-BE-GerardNeural`, `fr-CH-FabriceNeural`, `fr-CA-AntoineNeural` | Masculin | accents belge, suisse, québécois |

- `debit` : `"+0%"` par défaut, de `"-10%"` (frisson) à `"+8%"` (humour rapide).
- `dire` : prononciation, paires `["écrit", "à dire"]` (`["SNCF", "S N C F"]`). Les sous-titres gardent la forme écrite.
- Une phrase modifiée est la seule resynthétisée (cache dans `voix/`).

## Sur le VPS (tâche lancée par l'exécuteur)

La consigne donne le **dossier de travail** (`/home/codeur/rendus/<n° de tâche>`). La skill est dans `/home/codeur/.claude/skills/video-2d-histoire`. Tu ne peux pas faire `cd` : donne toujours des chemins absolus.

1. **Choisir l'histoire** (voir « Écrire l'histoire ») et le **nombre de parties** (1 si elle tient en 2 min).
2. **Écrire** avec l'outil Write : `<dossier>/commun.js` (personnages, décors partagés ; facultatif pour une seule partie), puis `<dossier>/partie-1/histoire.js`, `<dossier>/partie-2/histoire.js`… Regarder d'abord `assets/exemple/histoire.js` (Gérard le grille-pain : 3 scènes, 11 phrases, 44 s, trop court pour un rendu) pour la syntaxe et le niveau de détail attendu, **pas pour son sujet**.
3. Pour chaque partie : `python3 <skill>/scripts/video.py voix <dossier>/partie-N`. Affiche la durée de chaque phrase et **la durée de la partie** : sous 60 s, ajouter des phrases.
4. `python3 <skill>/scripts/video.py images <dossier>/partie-N` → une image par phrase (instant où elle se termine) dans `images/pNN.jpg`, et **`planche.jpg`** (toutes en vignettes). Regarder la planche (Read), puis les images douteuses en grand. Corriger, puis relancer seulement les phrases fautives : `--phrases 3,7`.
5. Quand toutes les parties sont bonnes, écrire `<dossier>/rendu.json` :
   `{"skill": "video-2d-histoire", "titre": "<titre de la série>", "parties": <N>}`.
   **Ne lance pas `video.py rendu`** : le système rend toutes les parties après toi, puis les envoie sur Telegram.
6. Dans le dépôt, commiter seulement le texte : `episodes/<n° de tâche>/commun.js` et `episodes/<n° de tâche>/partie-N.js` (copies). Jamais d'image, d'audio ni de vidéo.

Vérifications avant `rendu.json` : chaque partie ≥ 60 s avec la voix, aucune erreur JavaScript, sous-titres lisibles (rien d'important derrière), personnages reconnaissables d'une partie à l'autre.

Économiser les tours : écrire chaque fichier en entier d'un coup, regarder la planche plutôt que chaque image, corriger plusieurs défauts à la fois.

## Écrire l'histoire

**Sans thème** (« thème libre ») : inventer le thème, les personnages et la chute. Lire d'abord les titres des épisodes déjà faits (`episodes/` du dépôt) et ne pas en refaire un proche.

Ce qui marche en short :
- **Un héros improbable** avec un **désir clair** : un grille-pain qui veut voir la mer, un pigeon qui veut devenir chef étoilé, une chaussette qui cherche sa jumelle.
- **Des obstacles qui montent**, chacun sur une scène, puis une **chute** qui surprend (twist absurde, tendre ou ironique).
- Des **phrases courtes et parlées** (6 à 25 mots), au présent ou au passé, avec des répétitions comiques et des détails concrets. L'humour vient de la situation, pas des blagues expliquées.
- **Une phrase = un événement visible** : chaque phrase déclenche quelque chose à l'écran (geste, expression, objet qui apparaît, changement de décor).
- **Ne pas recopier** les personnages, histoires ou chutes d'un créateur existant : reprendre le format, inventer le contenu.

## histoire.js : référence

```js
HISTOIRE({
  titre: "Gérard veut voir la mer",
  partie: 1, parties: 3,                         // série : bandeaux automatiques
  voix: "fr-FR-RemyMultilingualNeural", debit: "+0%",
  dire: [["SNCF", "S N C F"]],
  scenes: [
    {
      phrases: [
        "Voici Gérard.",                          // dite et sous-titrée
        {texte: "Il attend.", pause: 1.2},        // silence en plus après la phrase
        {texte: "…", sous_titre: false},          // dite sans sous-titre
      ],
      fin: 0.5,                                   // temps après la dernière phrase (s)
      construire(g, sc) {                         // dessine UNE fois dans le groupe SVG g
        E("rect", {width: 1080, height: 1920, fill: "#FFE4BA"}, g);
        const heros = monPerso(g);
        return (lt, t) => {                       // appelée à CHAQUE image
          // lt = temps depuis le début de la scène, t = temps de la vidéo
          heros.set({x: 540, y: 1600, humeur: lt > sc.c[1] ? "triste" : "content", t});
        };
      },
    },
  ],
});
```

**Minutage dans une scène** (en temps de scène `lt`) : `sc.c[i]` = début de la phrase i de la scène, `sc.v[i]` = durée de sa voix, **`sc.a(i, f)`** = instant où la fraction `f` de la phrase i est dite (0 = premier mot, 1 = dernier ; « La mer le regarde » au milieu de la phrase → `sc.a(1, .5)`), `sc.d` = durée de la scène. Ces valeurs suivent la vraie voix : ne jamais écrire de secondes en dur pour caler un geste sur un mot.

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
| `visage(parent, {x, y, s, phase})` | yeux + sourcils + bouche + joues ; `.set({humeur, regard: [dx, dy], t})`. Humeurs : `content`, `reveur`, `decide`, `agace`, `fixe`, `panique` (goutte de sueur), `triste`. Origine = milieu des yeux, prévu pour un corps de ~300 px |
| `nuage(parent, x, y, s)` | nuage blanc |
| `bulle(parent, largeur, hauteur, qx, qy)` | bulle de dialogue centrée en (0,0), queue vers (qx, qy) ; dessiner dedans |
| `eclat(parent, couleur)` | étincelle ou choc : `.set(x, y, progression 0..1)` |
| `texte(parent, x, y, "…", taille, couleur)` | texte dans le décor (panneau, enseigne), police des sous-titres |
| `position(el, g)` | position d'un élément dans le repère de g (accrocher un fil, un objet tenu) |
| `INK` | couleur des contours |

**Recettes** (toutes dans l'exemple) : personnage = fonction qui dessine une fois puis renvoie `set(...)` ; marche = deux jambes qui alternent avec un sinus et le corps qui rebondit ; saut = `lerp` horizontal + parabole `4p(1-p)` + écrasement à l'atterrissage ; décor qui défile = distance parcourue précalculée et `wrap` par couche (parallaxe) ; apparition = `scale(back(seg(...)))` ; objet lancé = arc et rotation ; coucher de soleil = rectangle orangé dont l'opacité monte.

### Zones de l'image

- **Sous-titres** : bande y ≈ 1170 à 1420. Ne pas y mettre un visage ni un détail important.
- **Bandeau de série** : y ≈ 150 à 230, pendant les 3 premières et les 3 dernières secondes.
- **Interface TikTok** : colonne de boutons à droite (x > 930, y 1000 à 1700) et légende en bas (y > 1700) en partie couvertes. Garder l'action entre x 60 et 900, et les visages au-dessus de y 1700.

## Pièges

- **Tout doit être déterministe** : pas de `Math.random`, `Date`, `performance.now`, ni de `setTimeout` dans histoire.js ; tout se calcule à partir de `lt` et `t`.
- **Aucune ressource externe** : le réseau est coupé pendant le rendu. Tout est dessiné en SVG (pas d'images ni de polices téléchargées).
- Les identifiants SVG (`clipPath`, `linearGradient`) sont communs à toute la page : les préfixer par la scène (`id: "s2-ciel"`).
- Les noms déclarés dans `commun.js` (`const`, `function`) ne doivent pas être redéclarés dans `histoire.js`.
- Une erreur JavaScript arrête `video.py` avec le message et la ligne de `page.html` (fichier assemblé à côté de histoire.js) : la chercher là.
- Après un changement de phrases, relancer `voix` avant `images` : sinon les durées sont estimées (message « durées estimées »).
- Sur le PC (Windows), PowerShell et Bash abîment les accents dans les heredocs : écrire les fichiers avec l'outil Write.
