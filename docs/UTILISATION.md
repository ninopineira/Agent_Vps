# Utilisation au quotidien

## Demander quelque chose à Hermes

Parle-lui normalement, dans le bot **Hermes** :

- « Fais-moi un site vitrine pour le club de foot : accueil, calendrier des matchs, contact. »
- « Dans le projet portfolio, ajoute une page projets qui lit un fichier JSON. »
- « Le dépôt lonio/budget-app a un bug sur le total du mois, corrige-le et ajoute un test. »
- « Où en est la tâche 4 ? » / « Quel est mon budget API ce mois-ci ? »

Hermes pose 1 à 3 questions si la demande est floue, car Claude Code ne pourra pas en poser. Il rédige ensuite une consigne complète et la **propose**. Un gros projet est découpé en plusieurs tâches successives.

## Confirmer dans le bot Contrôle

Chaque proposition arrive avec :
- le projet (et s'il sera créé ou cloné) ;
- le titre et la consigne ;
- les limites (tours, durée) ;
- les boutons **✅ Lancer** et **❌ Refuser**.

Sans réponse, elle expire au bout de 30 minutes. Une fois la tâche lancée, tu reçois « ⏳ Claude Code travaille… », puis le résultat : branche, nombre de commits, lien de la **pull request** et résumé.

| Commande | Effet |
|---|---|
| `/taches` | dernières tâches |
| `/tache 4` | détail de la tâche 4 |
| `/annuler 4` | refuse (proposée), annule (en attente) ou arrête Claude Code (en cours) |
| `/video_ville [thème]`, `/video_absurde [thème]` | vidéo 3D lancée tout de suite, sans passer par Hermes (voir « Vidéos 3D à la demande ») |
| `/budget` | dépense API du mois, mode actuel d'Hermes |
| `/local on` / `/local off` | forcer le modèle local pour Hermes, ou revenir à l'API |
| `/aide` | aide |

## Relire et fusionner (depuis le téléphone)

L'application **GitHub** suffit : ouvre la PR, regarde *Files changed*, puis **Merge** ou **Close**. Pour demander une correction, dis-le à Hermes (« sur la tâche 4, le bouton est trop petit ») : il proposera une nouvelle tâche.

Pour récupérer le code sur ton PC : `git clone https://github.com/<toi>/<projet>`, puis `git pull` les fois suivantes.

## Mettre en ligne

Par défaut, rien n'est mis en ligne. Pour un site statique, tu peux activer **GitHub Pages** (ou Netlify, Cloudflare Pages) sur le dépôt : chaque fusion dans `main` publie alors le site.

**Mise en ligne automatique sur le VPS** (pages statiques) : à la fin de chaque tâche, les fichiers commités dans le dossier publié, sur la branche de la tâche, remplacent ceux en ligne, **sans relecture**. Le résumé du bot Contrôle indique « 🌐 Mis en ligne » (avec le lien) ou « ⚠️ Mise en ligne impossible ».

*Pour tous les projets, réglage unique* (`publication_auto`) : tout projet dont la branche contient `public/` est servi à `https://<site>/<projet>/`, sans rien faire de plus. Sur le VPS, une seule fois :

1. `sudo install -d -o agent -g agent -m 755 /var/www/sites` ;
2. dans `/etc/agent-vps/config.yaml`, remplace `publication_auto: null` par :
   ```yaml
   publication_auto:
     racine: /var/www/sites
     source: public
     url: https://<nom>.duckdns.org   # adresse publique du site
   ```
   puis `sudo systemctl restart agent-executeur` ;
3. dans le Caddyfile, remplace le dernier bloc `handle { respond "Introuvable" 404 }` par le bloc ci-dessous, puis `sudo caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile && sudo systemctl reload caddy`. Les blocs plus précis (`/trading`, `/edt`) restent prioritaires, et une adresse inconnue répond toujours 404.
   ```caddy
   handle {
       root * /var/www/sites
       file_server
   }
   ```

*Pour un projet particulier* (autre dossier ou autre adresse, comme `edt-page` → `/edt/`), utilise la section `publication`, qui l'emporte sur `publication_auto`. Sur le VPS :

1. `sudo install -d -o agent -g agent -m 755 /var/www/<nom>` (ou `sudo chown agent:agent` sur un dossier existant) ;
2. dans `/etc/agent-vps/config.yaml`, remplace `publication: {}` par :
   ```yaml
   publication:
     <projet>:
       source: web/<nom>        # dossier du dépôt
       cible: /var/www/<nom>
   ```
3. sers `cible` avec Caddy (`handle_path /<nom>/* { root * /var/www/<nom>  file_server }`), puis `sudo systemctl restart agent-executeur`.

La page publiée partage l'origine du reste du site (`/trading` compris) : son JavaScript n'est relu par personne.

## Ce qui consomme quoi

| Activité | Coût |
|---|---|
| Discuter avec Hermes | API Claude Haiku, plafond **5 €/mois**, puis modèle local gratuit |
| Travail de Claude Code | ton **abonnement** (fenêtre glissante de 5 h + limite hebdomadaire), aucun surcoût API |
| Modèle local | gratuit, mais plus lent et moins capable |

Quand le plafond est atteint, le bot Contrôle te prévient (50 %, 80 %, 100 %). Hermes continue alors en local jusqu'au 1er du mois suivant. Il sera plus limité, mais les tâches qu'il propose sont toujours réalisées par Claude Code avec ton abonnement.

Limites par défaut, dans `/etc/agent-vps/config.yaml` :
- 6 propositions par heure ;
- 10 exécutions par jour ;
- 25 tours (60 au maximum) et 45 minutes par tâche.

Si tu veux économiser le quota de l'abonnement, mets `claude_code.modele: sonnet`.

## Mettre à jour l'agent

Sur le PC : commit, puis `.\pc\deploiement.ps1 -Hote <IP> -Utilisateur <toi>`. Sur le VPS :

```bash
cd /tmp
sudo rm -rf /tmp/agent-vps-maj && mkdir /tmp/agent-vps-maj && tar -xzf /tmp/agent-vps.tgz -C /tmp/agent-vps-maj
sudo bash /tmp/agent-vps-maj/scripts/mise_a_jour.sh
```

La mise à jour sauvegarde les bases, garde tes secrets et ta configuration, puis redémarre les services. Une tâche en cours serait interrompue : vérifie `/taches` avant.

## Skills et plugins de Claude Code

Claude Code tourne sous `codeur` sur le VPS, avec le jeton `setup-token`. Il ne voit donc ni les skills et plugins de ton PC, ni ceux synchronisés depuis claude.ai (`docx`, `pdf`, `engineering`…) : avec ce jeton, la synchronisation est coupée. On les copie depuis le PC :

```powershell
.\pc\deploiement.ps1 -Hote <IP> -Utilisateur <toi> -TousLesSkills -TousLesPlugins
# ou au choix : -Skills docx,pdf -Plugins engineering,frontend-design
```

Puis, sur le VPS, après la mise à jour : `sudo bash /tmp/agent-vps-maj/scripts/06_skills.sh`. Un skill ou plugin déjà présent sous le même nom est remplacé, les autres sont gardés. Pour suivre les nouvelles versions, relance les deux commandes.

- Les skills vont dans `/home/codeur/.claude/skills`. Les plugins vont dans une marketplace locale, `/usr/local/share/agent-vps/plugins` (root), la seule autorisée : Claude Code peut les lire, pas les modifier.
- **Neutralisés** : `allowed-tools` (il accorderait des outils hors de la liste `OUTILS`, par exemple `eas` chez `expo`, qui publie des mises à jour) et les hooks des plugins (commandes lancées sans contrôle de permission). Le reste du skill fonctionne.
- **Sans effet sur le VPS** : les serveurs MCP des plugins (`chrome-devtools-mcp`, `dart-flutter`, ceux d'`engineering`), ignorés par `--strict-mcp-config`, et les skills qui pilotent ton navigateur, ton bureau ou tes connecteurs claude.ai (`chrome-browser`, `built-in-browser`, `computer-use`, `google-workspace`, `docs`, `morning`).
- **Non copiable** : `typescript-lsp`, qui n'a pas de fichiers propres (il est décrit par sa marketplace) et demanderait en plus l'outil `LSP` et le serveur de langage.
- **Skills propres à un projet** : mets-les dans le dépôt, sous `.claude/skills/<nom>/SKILL.md`. Claude Code les charge à chaque tâche, sans rien installer sur le VPS.

## Vidéos : voix locale

Projet vidéo, étape 1 (`docs/DECISIONS.md`, D22 et D23). Après la mise à jour, sur le VPS :

```bash
sudo bash /tmp/agent-vps-maj/scripts/07_voix.sh
```

Le script supprime VoiceStudio et Docker s'ils sont présents (il demande confirmation pour chacun). Il installe ensuite MOSS-TTS-Nano en ONNX dans `/opt/moss-tts-nano`, avec le lanceur `voix-nano`. Il finit par un essai : la durée et la mémoire s'affichent, et le son est écrit dans `/tmp/voix-essai.wav`. Cet essai utilise une voix intégrée au modèle, pour test seulement.

Pour écouter l'essai, rapatrie-le sur le PC :

```powershell
scp <toi>@<IP>:/tmp/voix-essai.wav .
```

Pour essayer un texte plus long avec une voix de référence (un extrait de 5 à 15 s, en WAV) :

```bash
voix-nano --text-file texte.txt --prompt-speech voix_fr.wav --output sortie.wav
```

**La voix de la série** se crée sur le PC, une seule fois. Installe l'appli de bureau VoiceStudio, puis :

1. Dans le catalogue de modèles, installe **VoxCPM2**.
2. Crée une voix par description, par exemple « homme, voix grave, conteur, légèrement chuchoté ».
3. Exporte un extrait de 10 à 15 s en français, et un autre en anglais.

N'utilise ni OmniVoice (licence CC-BY-NC), ni la voix d'une vraie personne sans son accord.

## Vidéos 3D à la demande

Deux skills, versions VPS dans `video/skills/` (`docs/DECISIONS.md`, D24) : `video-3d-ville` (histoire racontée dans un monde de personnages en blocs, 60 à 90 s) et `video-3d-absurde` (humour absurde, 15 à 30 s). Elles sont en français seulement, à la demande ; la tâche de nuit viendra plus tard.

### Installer (une fois)

1. **Banque de voix, sur le PC** : place les extraits dans `voix\banque\` (une voix = `<nom>.wav` + `<nom>.txt`, voir `voix\banque\LISEZMOI.md`).
2. **Envoi** : `.\pc\deploiement.ps1 -Hote <IP> -Utilisateur <toi> -Voix` (après commit : l'archive est le dernier commit).
3. **Sur le VPS**, dans l'ordre :
   ```bash
   cd /tmp && sudo rm -rf /tmp/agent-vps-maj && mkdir /tmp/agent-vps-maj && tar -xzf /tmp/agent-vps.tgz -C /tmp/agent-vps-maj
   sudo bash /tmp/agent-vps-maj/scripts/mise_a_jour.sh     # lanceur agent-codeur, exécuteur (6 Go), bot Contrôle
   sudo bash /tmp/agent-vps-maj/scripts/08_video.sh        # Blender, Whisper, voix, skills, droits, mesure
   ```
   `08_video.sh` mesure le rendu final avec les réglages de `/etc/agent-vps/video.conf` (Cycles, image à 50 % agrandie au montage, 8 échantillons, une image sur deux : D25) et affiche l'estimation pour 30 s et 90 s de vidéo. Rapatrie l'image de contrôle pour juger la netteté : `scp <toi>@<IP>:/tmp/video-mesure.jpg .` (et `/tmp/video-essai-voix.wav`, `/tmp/video-essai-image.jpg` pour l'essai complet).
4. **Activer le projet** dans `/etc/agent-vps/config.yaml` (`sudo nano /etc/agent-vps/config.yaml`), en remplaçant `video: null` (ou en ajoutant à la fin) :
   ```yaml
   video:
     projets: [videos]
     rendus: /home/codeur/rendus
     envois: /srv/agent/videos
     duree_max_rendu_min: 480
   ```
   puis `sudo systemctl restart agent-executeur agent-controle`.

### Demander une vidéo

À Hermes, par exemple : « Fais une vidéo video-3d-ville : la légende d'un boulanger qui pétrit la nuit avec un chat lumineux, ton tendre, voix conteur-grave. » Il propose une tâche sur le projet `videos` ; tu la lances dans le bot Contrôle.

Ou directement dans le bot Contrôle, sans Hermes ni bouton à confirmer : `/video_ville` ou `/video_absurde`, suivi si tu veux du thème (`/video_ville la légende d'un boulanger et d'un chat lumineux, voix conteur-grave`). Sans thème, Claude Code choisit l'histoire, les personnages et la voix. La tâche part en file d'attente aussitôt, sur le premier projet de `video.projets`.

1. Claude Code (45 min au plus) écrit l'histoire et `story.json` dans `/home/codeur/rendus/<n°>/`, rend une image par plan, les vérifie, puis écrit `rendu.json`. Seule l'histoire est commitée (`episodes/<n°>.json`, pull request comme d'habitude).
2. L'exécuteur lance ensuite le **rendu final sans Claude** (`agent-codeur rendre`, priorité basse, `duree_max_rendu_min` au plus). Pendant ce temps, les autres tâches attendent.
3. Le bot Contrôle envoie le résultat, puis la vidéo (recompressée sous 48 Mo si besoin, limite des bots Telegram). La vidéo complète reste dans `/home/codeur/rendus/<n°>/video.mp4`.

`/annuler <n°>` arrête aussi le rendu. Pour retirer un dossier de travail : `sudo -u codeur rm -rf /home/codeur/rendus/<n°>`.

## Journaux utiles

```bash
journalctl -u agent-executeur -f      # ce que fait l'exécuteur
journalctl -u agent-budget -n 50      # requêtes vers l'API ou le local
sudo sqlite3 -readonly -header -column /srv/agent/agent.db \
  "SELECT id, projet, statut, branche, erreur FROM taches ORDER BY id DESC LIMIT 10;"
```

## Rappels annuels

- Jeton d'abonnement (`claude setup-token`) : valable 1 an.
- Jeton GitHub : selon l'expiration choisie.
- Crédit prépayé de l'API : à recharger à la main si besoin.
