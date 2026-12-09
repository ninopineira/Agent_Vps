# Installation pas à pas

Compte environ 1 h la première fois. Chaque script explique ce qu'il va faire et demande confirmation. Tu peux les relancer sans risque.

**Prérequis** : un VPS Ubuntu 24.04 avec ton utilisateur sudo (c'est déjà le cas pour le bot de trading) et 8 Go de RAM conseillés (Ollama + Claude Code + trading). Sur ton PC : `git`, `uv` et un client SSH.

> Si le bot de trading tourne déjà sur le VPS, ne lance **pas** son `vps/scripts/06_install_hermes.sh` : Hermes est désormais installé par ce dépôt (`05_hermes.sh`), et le trading devient un projet branché dessus (voir [AJOUTER_UN_PROJET.md](AJOUTER_UN_PROJET.md)).

---

## Étape 1 — Préparer les comptes (sur ton téléphone ou ton PC)

### 1a. Deux bots Telegram

Dans Telegram, ouvre **@BotFather** et tape `/newbot` deux fois :

| Bot | Exemple de nom | Sert à |
|---|---|---|
| Hermes | `Lonio Hermes` | discuter avec l'agent |
| Contrôle | `Lonio Contrôle` | confirmer les tâches, recevoir les résultats |

Garde les deux tokens. Écris ensuite à **@userinfobot** pour connaître ton **identifiant numérique** (ex. `123456789`).

### 1b. Clé API Claude (conversation d'Hermes)

1. [platform.claude.com](https://platform.claude.com) → **API keys** → crée une clé `agent-vps`.
2. **Billing** : achète un petit crédit prépayé (ex. 5 $) et **désactive le rechargement automatique**. C'est le deuxième plafond : même en cas de bug du proxy, tu ne peux pas dépenser plus que ce crédit.

### 1c. Jeton GitHub (pull requests)

GitHub → **Settings → Developer settings → Fine-grained tokens → Generate new token** :

- **Expiration** : 1 an (note la date dans ton agenda).
- **Repository access** :
  - **All repositories** si tu veux que l'agent crée lui-même les dépôts des nouveaux projets (`creer_depots: true`) ;
  - sinon **Only select repositories**, et tu crées les dépôts toi-même (mets alors `creer_depots: false`).
- **Permissions → Repository** : *Contents* : Read and write ; *Pull requests* : Read and write ; *Administration* : Read and write **seulement** pour la création de dépôts (*Metadata* : Read est ajouté d'office).

Le jeton reste chez l'utilisateur `agent` : Claude Code ne le voit jamais.

### 1d. Jeton de ton abonnement Claude (Claude Code)

Sur ton **PC**, dans un terminal :

```powershell
claude setup-token
```

Valide dans le navigateur et copie le jeton affiché. Il vaut **un an**, et il utilise ton abonnement Pro/Max, pas l'API.

---

## Étape 2 — Envoyer le code sur le VPS (depuis ton PC)

```powershell
cd C:\Projets\Agent_Vps
.\pc\deploiement.ps1 -Hote <IP_du_VPS> -Utilisateur <ton_utilisateur> -Premiere
```

Le script lance les tests, archive le **dernier commit** (aucun secret), le copie dans `/tmp` et affiche les commandes à lancer.

## Étape 3 — Installer (sur le VPS)

Connecte-toi en SSH, puis :

```bash
cd /tmp
sudo rm -rf /tmp/agent-vps-maj && mkdir /tmp/agent-vps-maj && tar -xzf /tmp/agent-vps.tgz -C /tmp/agent-vps-maj
```

### 3a. Système, utilisateurs, dossiers

```bash
sudo bash /tmp/agent-vps-maj/scripts/01_systeme.sh
```

### 3b. Modèle local de secours

```bash
sudo bash /tmp/agent-vps-maj/scripts/02_modele_local.sh
```

Le modèle est choisi selon la RAM (`qwen2.5:7b` à partir de 14 Go, sinon `qwen2.5:3b`). Tu peux en imposer un autre, par exemple `... 02_modele_local.sh qwen2.5:3b 32768`. Le script finit par un test : la réponse « OK » doit s'afficher.

### 3c. Claude Code

```bash
sudo bash /tmp/agent-vps-maj/scripts/03_claude_code.sh
sudo nano /etc/agent-vps/claude.env        # CLAUDE_CODE_OAUTH_TOKEN=<jeton de l'étape 1d>
```

Test :

```bash
sudo -u codeur bash -c 'set -a; . /etc/agent-vps/claude.env; cd /tmp && claude -p "Réponds uniquement OK"'
```

### 3d. Application (proxy, MCP, bot Contrôle, exécuteur)

```bash
sudo bash /tmp/agent-vps-maj/scripts/04_application.sh
sudo nano /etc/agent-vps/config.yaml       # github.proprietaire: ton identifiant GitHub
sudo nano /etc/agent-vps/budget.env        # ANTHROPIC_API_KEY=<clé de l'étape 1b>
sudo nano /etc/agent-vps/agent.env         # TELEGRAM_CONTROLE_TOKEN, TELEGRAM_CHAT_ID, GITHUB_TOKEN
sudo systemctl restart agent-budget agent-mcp agent-controle agent-executeur
```

Dans Telegram, envoie `/aide` au **bot Contrôle**. Il doit répondre. Envoie aussi `/budget`.

### 3e. Hermes

```bash
sudo bash /tmp/agent-vps-maj/scripts/05_hermes.sh
sudo -u hermes nano /home/hermes/.hermes/.env     # TELEGRAM_BOT_TOKEN (bot Hermes), TELEGRAM_ALLOWED_USERS
sudo -u hermes -i hermes tools                     # DÉCOCHE terminal, file, code_execution, browser
sudo -u hermes -i hermes config check              # les clés de /etc/hermes doivent apparaître
sudo systemctl start hermes-gateway
```

### 3f. Skills et plugins de Claude Code (facultatif)

Envoie-les depuis le PC avec `.\pc\deploiement.ps1 … -TousLesSkills -TousLesPlugins`, puis :

```bash
sudo bash /tmp/agent-vps-maj/scripts/06_skills.sh
```

Le script autorise aussi l'outil `Skill` dans `codeur.conf` si ce n'est pas déjà fait (installations antérieures). Détails : `docs/UTILISATION.md`, section « Skills et plugins ».

### 3g. Vidéos 2D (facultatif)

`sudo bash /tmp/agent-vps-maj/scripts/08_video.sh`, la clé Azure dans `/etc/agent-vps/azure-voix.env`, puis la section `video` de `config.yaml`. Pas à pas : `docs/UTILISATION.md`, section « Vidéos 2D à la demande ».

## Étape 4 — Vérifier

```bash
sudo bash /opt/agent-vps/scripts/verifier.sh
```

Tout doit être **OK**. Ensuite, essai complet sur Telegram :

1. Au **bot Hermes** : « Crée un nouveau projet test-agent avec un README qui dit bonjour. »
2. Hermes te propose la tâche, et le **bot Contrôle** affiche « 📝 Tâche proposée » avec **Lancer / Refuser**.
3. **Lancer**. Quelques minutes plus tard, « ✅ Tâche n°1 terminée » arrive avec le lien de la pull request.
4. Ouvre la PR dans l'application GitHub, puis fusionne-la ou ferme-la.

Ensuite, tu peux supprimer `/tmp/agent-vps-maj` et `/tmp/agent-vps.tgz` (`sudo rm -rf` **sur ces deux chemins exacts**).

## En cas de problème

| Symptôme | Où regarder |
|---|---|
| Un service ne démarre pas | `journalctl -u <service> -n 50` (ex. `agent-budget`) |
| « variable d'environnement manquante » | le fichier `.env` correspondant n'est pas rempli |
| Hermes ne répond pas | `journalctl -u hermes-gateway -f` ; `TELEGRAM_ALLOWED_USERS` = ton identifiant |
| Hermes répond « modèle non autorisé » | `model.default` de `/etc/hermes/config.yaml` absent de `budget.tarifs` |
| Le bot Contrôle ne reçoit pas les propositions | `journalctl -u agent-controle -f` ; `TELEGRAM_CHAT_ID` = ton identifiant |
| Tâche en échec « Login expired » | jeton d'abonnement expiré : refais `claude setup-token` (étape 1d) |
| Tâche en échec côté GitHub (401/403/404) | droits ou date d'expiration du jeton GitHub (étape 1c) |
