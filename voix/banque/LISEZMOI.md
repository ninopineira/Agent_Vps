# Banque de voix des vidéos

Les vidéos du VPS sont parlées par **MOSS-TTS-Nano** (local, gratuit, Apache-2.0), qui **imite la voix d'un extrait de référence**. Ce dossier contient ces extraits, préparés une fois sur le PC. Ils ne sont **jamais commités** (`.gitignore`) : `pc/deploiement.ps1 -Voix` les envoie au VPS, puis `scripts/08_video.sh` les installe dans `/usr/local/share/agent-vps/voix` (root, lecture seule).

## Une voix = deux fichiers

| Fichier | Contenu |
|---|---|
| `<nom>.wav` | l'extrait de référence |
| `<nom>.txt` | **1re ligne** : la description que Claude lit pour choisir la voix (langue, genre, âge, ton). Les lignes suivantes sont libres (origine, licence…). |

`<nom>` : minuscules, chiffres, `-` et `_` (ex. `conteur-grave`, `narratrice_douce`). C'est ce nom qui va dans `"voice"` de story.json.

Exemple de `conteur-grave.txt` :

```
fr — homme, 50 ans, conteur posé et chaleureux, voix grave, débit lent
Créée avec VoiceStudio (VoxCPM2, Apache-2.0) le 2026-12-08.
```

## Faire un bon extrait (sur le PC, avec VoiceStudio de bureau)

1. Crée la voix voulue (par description avec VoxCPM2, dont la licence Apache-2.0 permet un usage commercial), puis fais-lui lire **un texte du même style que les vidéos** (un passage de conte pour un conteur).
2. Exporte en WAV : **10 à 20 secondes**, une seule voix, **sans musique, bruit ni écho**, sans blanc au début ou à la fin. Mono, 24 ou 48 kHz.
3. Le ton de l'extrait se retrouve dans toutes les vidéos : s'il est monocorde, la vidéo le sera.
4. N'imite pas la voix d'une personne réelle sans son accord écrit.

Écoute un essai avant d'utiliser une voix : `08_video.sh` produit `/tmp/video-essai-voix.wav` avec la première voix de la banque (ordre alphabétique).

## Envoyer la banque

```powershell
.\pc\deploiement.ps1 -Hote <ip> -Utilisateur <toi> -Voix
```

Sur le VPS : `sudo bash /tmp/agent-vps-maj/scripts/08_video.sh` (les voix du même nom sont remplacées, les autres gardées).
