<#
.SYNOPSIS
  Vérifie les tests, construit une archive du DERNIER COMMIT (fichiers suivis par git uniquement :
  aucun secret) et la copie dans /tmp sur le VPS. N'exécute RIEN à distance : les commandes à lancer
  sur le serveur sont affichées à la fin.
.EXAMPLE
  .\pc\deploiement.ps1 -Hote 203.0.113.10 -Utilisateur ninop
.EXAMPLE
  .\pc\deploiement.ps1 -Hote 203.0.113.10 -Utilisateur ninop -Premiere
.EXAMPLE
  .\pc\deploiement.ps1 -Hote 203.0.113.10 -Utilisateur ninop -TousLesSkills -TousLesPlugins
  Envoie AUSSI les skills et plugins de ton PC, y compris ceux synchronisés depuis claude.ai,
  dans /tmp/agent-vps-extensions.tgz ; scripts/06_skills.sh les installe pour codeur.
.EXAMPLE
  .\pc\deploiement.ps1 -Hote 203.0.113.10 -Utilisateur ninop -Skills docx,pdf -Plugins engineering
  Seulement ceux-là (noms des dossiers sous ~\.claude\skills et ~\.claude\plugins).
  Les skills vidéo (video\skills du dépôt) ne sont jamais pris sur le PC : 08_video.sh installe
  leur version VPS depuis l'archive du dépôt.
.EXAMPLE
  .\pc\deploiement.ps1 -Hote 203.0.113.10 -Utilisateur ninop -Voix
  Envoie AUSSI la banque de voix (voix\banque\*.wav et *.txt) dans /tmp/agent-vps-voix.tgz ;
  scripts/08_video.sh l'installe.
#>
param(
    [Parameter(Mandatory = $true)][string]$Hote,
    [Parameter(Mandatory = $true)][string]$Utilisateur,
    [switch]$Premiere,
    [switch]$SansTests,
    [string[]]$Skills = @(),
    [string[]]$Plugins = @(),
    [switch]$TousLesSkills,
    [switch]$TousLesPlugins,
    [switch]$Voix
)
$ErrorActionPreference = "Stop"
$Racine = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $Racine

if (-not $SansTests) {
    Write-Host "==> Tests et linter" -ForegroundColor Cyan
    uv run ruff check .
    if ($LASTEXITCODE -ne 0) { throw "ruff a trouvé des problèmes : déploiement annulé." }
    uv run pytest -q
    if ($LASTEXITCODE -ne 0) { throw "des tests échouent : déploiement annulé." }
}
$modifs = git status --porcelain
if ($modifs) {
    Write-Warning "Modifications non commitées : elles ne seront PAS envoyées (archive = dernier commit)."
}

Write-Host "==> Archive du dernier commit" -ForegroundColor Cyan
$archive = Join-Path $env:TEMP "agent-vps.tgz"
git archive --format=tar.gz -o $archive HEAD
if ($LASTEXITCODE -ne 0) { throw "git archive a échoué." }

Write-Host "==> Copie vers ${Utilisateur}@${Hote}:/tmp/agent-vps.tgz" -ForegroundColor Cyan
scp $archive "${Utilisateur}@${Hote}:/tmp/agent-vps.tgz"
if ($LASTEXITCODE -ne 0) { throw "scp a échoué." }
Remove-Item $archive

# ------------------------------------------------------------- skills et plugins (facultatif)
# Ceux synchronisés depuis claude.ai ne se chargent pas sur le VPS (jeton setup-token) : on les copie.
$Claude = Join-Path $env:USERPROFILE ".claude"
$NomValide = '^[a-z0-9][a-z0-9._-]{0,63}$'

# Skills personnels (skills\<nom>) puis synchronisés (skills\synced\<id>\<nom>) ; le personnel l'emporte.
function Get-SkillsDuPc {
    $trouves = [ordered]@{}
    $racines = @(Join-Path $Claude "skills") +
        @(Get-ChildItem (Join-Path $Claude "skills\synced") -Directory -ErrorAction SilentlyContinue |
            ForEach-Object { $_.FullName })
    foreach ($r in $racines) {
        Get-ChildItem $r -Directory -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -ne "synced" -and (Test-Path (Join-Path $_.FullName "SKILL.md")) } |
            ForEach-Object { if (-not $trouves.Contains($_.Name)) { $trouves[$_.Name] = $_.FullName } }
    }
    return $trouves
}

# Plugins installés (plugins\installed_plugins.json, dernière version) puis synchronisés
# (plugins\synced\<id>\<nom>). Clé : nom du plugin sur ce PC.
function Get-PluginsDuPc {
    $trouves = [ordered]@{}
    $installes = Join-Path $Claude "plugins\installed_plugins.json"
    if (Test-Path $installes) {
        $json = Get-Content $installes -Raw -Encoding UTF8 | ConvertFrom-Json
        foreach ($p in $json.plugins.PSObject.Properties) {
            $nom = $p.Name.Split("@")[0]
            $chemin = @($p.Value)[-1].installPath
            if ($chemin -and (Test-Path $chemin) -and -not $trouves.Contains($nom)) { $trouves[$nom] = $chemin }
        }
    }
    Get-ChildItem (Join-Path $Claude "plugins\synced") -Directory -ErrorAction SilentlyContinue |
        ForEach-Object { Get-ChildItem $_.FullName -Directory } |
        Where-Object { Test-Path (Join-Path $_.FullName ".claude-plugin\plugin.json") } |
        ForEach-Object { if (-not $trouves.Contains($_.Name)) { $trouves[$_.Name] = $_.FullName } }
    return $trouves
}

# Copie sans liens ni jonctions (/XJ), sans dépôt git, dépendances installées ni marqueurs d'usage.
function Copy-Extension($source, $cible) {
    robocopy $source $cible /E /XJ /XD .git .in_use node_modules /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "copie échouée : $source" }
    $global:LASTEXITCODE = 0
}

if ($TousLesSkills -or $TousLesPlugins -or $Skills.Count -or $Plugins.Count) {
    $attente = Join-Path $env:TEMP "agent-vps-extensions"
    if (Test-Path $attente) { Remove-Item -Recurse -Force $attente }
    New-Item -ItemType Directory $attente | Out-Null

    $dispo = Get-SkillsDuPc
    # Version VPS dans le dépôt (voix locale, Linux) : la version Windows du PC ne doit pas l'écraser.
    $duDepot = @(Get-ChildItem (Join-Path $Racine "video\skills") -Directory | ForEach-Object { $_.Name })
    $choix = if ($TousLesSkills) { @($dispo.Keys) } else { $Skills }
    $ecartes = @($choix | Where-Object { $duDepot -contains $_ })
    if ($ecartes.Count) {
        Write-Warning "Skills du dépôt, non pris sur le PC (installés par 08_video.sh) : $($ecartes -join ', ')"
    }
    $choix = @($choix | Where-Object { $duDepot -notcontains $_ })
    foreach ($nom in $choix) {
        if ($nom -notmatch $NomValide) { throw "nom de skill invalide : $nom" }
        if (-not $dispo.Contains($nom)) { throw "skill introuvable sur ce PC : $nom" }
        Copy-Extension $dispo[$nom] (Join-Path $attente "skills\$nom")
    }
    if ($choix.Count) { Write-Host "==> Skills ($($choix.Count)) : $($choix -join ', ')" -ForegroundColor Cyan }

    $dispo = Get-PluginsDuPc
    $choix = if ($TousLesPlugins) { @($dispo.Keys) } else { $Plugins }
    $envoyes = @()
    foreach ($nom in $choix) {
        if (-not $dispo.Contains($nom)) { throw "plugin introuvable sur ce PC : $nom" }
        $manifeste = Join-Path $dispo[$nom] ".claude-plugin\plugin.json"
        if (-not (Test-Path $manifeste)) {
            Write-Warning "$nom : pas de .claude-plugin\plugin.json (décrit par sa marketplace), non copiable : ignoré."
            continue
        }
        # Sur le VPS, le dossier porte le nom déclaré dans plugin.json (exigé par la marketplace).
        $nomPlugin = (Get-Content $manifeste -Raw -Encoding UTF8 | ConvertFrom-Json).name
        if ($nomPlugin -notmatch $NomValide) { throw "nom de plugin invalide : $nomPlugin" }
        Copy-Extension $dispo[$nom] (Join-Path $attente "plugins\$nomPlugin")
        $envoyes += $nomPlugin
    }
    if ($envoyes.Count) { Write-Host "==> Plugins ($($envoyes.Count)) : $($envoyes -join ', ')" -ForegroundColor Cyan }

    $dossiers = @("skills", "plugins" | Where-Object { Test-Path (Join-Path $attente $_) })
    if (-not $dossiers.Count) { throw "aucun skill ni plugin à envoyer." }
    $archiveExt = Join-Path $env:TEMP "agent-vps-extensions.tgz"
    tar -czf $archiveExt -C $attente $dossiers
    if ($LASTEXITCODE -ne 0) { throw "tar a échoué (skills et plugins)." }
    scp $archiveExt "${Utilisateur}@${Hote}:/tmp/agent-vps-extensions.tgz"
    if ($LASTEXITCODE -ne 0) { throw "scp a échoué (skills et plugins)." }
    Remove-Item $archiveExt
    Remove-Item -Recurse -Force $attente
    $extensions = $true
}

# ------------------------------------------------------------- banque de voix (facultatif)
# Extraits de référence pour MOSS-TTS-Nano (voix\banque\LISEZMOI.md) : jamais dans git.
if ($Voix) {
    $banque = Join-Path $Racine "voix\banque"
    $fichiers = @(Get-ChildItem $banque -File -ErrorAction SilentlyContinue |
        Where-Object { $_.Extension -in ".wav", ".txt" })
    foreach ($f in $fichiers) {
        if ($f.Name -cnotmatch '^[a-z0-9][a-z0-9_-]{0,40}\.(wav|txt)$') {
            throw "nom refusé dans la banque (minuscules, chiffres, - et _) : $($f.Name)"
        }
        # Une voix = <nom>.wav + <nom>.txt (description lue par Claude) : un essai non renommé
        # (conteur-grave-1000.wav à côté de conteur-grave.txt) serait sinon une voix sans description.
        $jumeau = Join-Path $banque ($f.BaseName + $(if ($f.Extension -eq ".wav") { ".txt" } else { ".wav" }))
        if (-not (Test-Path $jumeau)) {
            throw "$($f.Name) sans $(Split-Path $jumeau -Leaf) dans la banque (une voix = <nom>.wav + <nom>.txt)"
        }
    }
    if (-not @($fichiers | Where-Object { $_.Extension -eq ".wav" }).Count) {
        throw "aucune voix (.wav) dans $banque"
    }
    Write-Host "==> Banque de voix : $(@($fichiers | Where-Object { $_.Extension -eq '.wav' } | ForEach-Object { $_.BaseName }) -join ', ')" -ForegroundColor Cyan
    $archiveVoix = Join-Path $env:TEMP "agent-vps-voix.tgz"
    tar -czf $archiveVoix -C $banque @($fichiers | ForEach-Object { $_.Name })
    if ($LASTEXITCODE -ne 0) { throw "tar a échoué (voix)." }
    scp $archiveVoix "${Utilisateur}@${Hote}:/tmp/agent-vps-voix.tgz"
    if ($LASTEXITCODE -ne 0) { throw "scp a échoué (voix)." }
    Remove-Item $archiveVoix
}

Write-Host ""
Write-Host "Copie terminée. Sur le VPS (relis d'abord ce que fait chaque script) :" -ForegroundColor Green
Write-Host "  cd /tmp && sudo rm -rf /tmp/agent-vps-maj && mkdir /tmp/agent-vps-maj && tar -xzf /tmp/agent-vps.tgz -C /tmp/agent-vps-maj"
if ($Premiere) {
    Write-Host "  sudo bash /tmp/agent-vps-maj/scripts/01_systeme.sh"
    Write-Host "  sudo bash /tmp/agent-vps-maj/scripts/02_modele_local.sh"
    Write-Host "  sudo bash /tmp/agent-vps-maj/scripts/03_claude_code.sh"
    Write-Host "  sudo bash /tmp/agent-vps-maj/scripts/04_application.sh"
    Write-Host "  sudo bash /tmp/agent-vps-maj/scripts/05_hermes.sh"
    Write-Host "  (détail : docs/INSTALLATION.md)"
} else {
    Write-Host "  sudo bash /tmp/agent-vps-maj/scripts/mise_a_jour.sh"
}
if ($extensions) {
    Write-Host "  sudo bash /tmp/agent-vps-maj/scripts/06_skills.sh      # skills et plugins de codeur"
}
Write-Host "  sudo bash /tmp/agent-vps-maj/scripts/08_video.sh       # vidéos : skills, voix, Blender (si besoin)"
