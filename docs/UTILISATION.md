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
| `/budget` | dépense API du mois, mode actuel d'Hermes |
| `/local on` / `/local off` | forcer le modèle local pour Hermes, ou revenir à l'API |
| `/aide` | aide |

## Relire et fusionner (depuis le téléphone)

L'application **GitHub** suffit : ouvre la PR, regarde *Files changed*, puis **Merge** ou **Close**. Pour demander une correction, dis-le à Hermes (« sur la tâche 4, le bouton est trop petit ») : il proposera une nouvelle tâche.

Pour récupérer le code sur ton PC : `git clone https://github.com/<toi>/<projet>`, puis `git pull` les fois suivantes.

## Mettre en ligne

Ce n'est **jamais automatique**. Pour un site statique, le plus simple est d'activer **GitHub Pages** (ou Netlify, Cloudflare Pages) sur le dépôt : chaque fusion dans `main` publie alors le site. C'est toi qui décides quand fusionner.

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
