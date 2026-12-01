<#
.SYNOPSIS
  Vérifie les tests, construit une archive du DERNIER COMMIT (fichiers suivis par git uniquement :
  aucun secret) et la copie dans /tmp sur le VPS. N'exécute RIEN à distance : les commandes à lancer
  sur le serveur sont affichées à la fin.
.EXAMPLE
  .\pc\deploiement.ps1 -Hote 203.0.113.10 -Utilisateur ninop
.EXAMPLE
  .\pc\deploiement.ps1 -Hote 203.0.113.10 -Utilisateur ninop -Premiere
#>
param(
    [Parameter(Mandatory = $true)][string]$Hote,
    [Parameter(Mandatory = $true)][string]$Utilisateur,
    [switch]$Premiere,
    [switch]$SansTests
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
