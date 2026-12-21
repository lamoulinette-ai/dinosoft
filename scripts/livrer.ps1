<#
.SYNOPSIS
    Livre les changements en cours : branche, commit, push, pull request et fusion automatique.
.DESCRIPTION
    Part de main à jour, crée une branche nommée d'après le message, commite (pre-commit
    s'exécute), pousse, ouvre la pull request et active la fusion automatique en squash.
    La pull request se fusionne seule quand les vérifications passent ; le script revient
    sur main sans attendre. Nécessite GitHub CLI (gh) connecté.
.PARAMETER Path
    Dossiers ou fichiers à livrer. Sans valeur, tous les changements en cours sont livrés ;
    avec une valeur, les autres changements restent en attente d'une livraison suivante.
.PARAMETER Attendre
    Suit les vérifications de la pull request, attend sa fusion puis lance synchro.ps1 :
    le dossier est à jour à la fin de la commande.
.EXAMPLE
    .\scripts\livrer.ps1 "feat(recipe): modèles du brut" -Attendre
.EXAMPLE
    .\scripts\livrer.ps1 "feat(part): import SVG et DXF" backend
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Message,

    [Parameter(Position = 1)]
    [string[]]$Path = @(),

    [switch]$Attendre
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)

$ConventionalPattern = '^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(([a-z0-9-]+)\))?!?: .+'
$MaxSlugLength = 40
$MergePollSeconds = 10
$MergeTimeoutSeconds = 600

function Invoke-Native {
    param([Parameter(Mandatory = $true)][string]$Exe, [string[]]$Arguments = @())
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Échec de « $Exe $($Arguments -join ' ') » (code $LASTEXITCODE)."
    }
}

function Get-NativeOutput {
    param([Parameter(Mandatory = $true)][string]$Exe, [string[]]$Arguments = @())
    $output = & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Échec de « $Exe $($Arguments -join ' ') » (code $LASTEXITCODE)."
    }
    return (($output | Out-String).Trim())
}

function ConvertTo-Slug {
    param([Parameter(Mandatory = $true)][string]$Text)
    $decomposed = $Text.Normalize([Text.NormalizationForm]::FormD)
    $ascii = -join ($decomposed.ToCharArray() | Where-Object {
            [Globalization.CharUnicodeInfo]::GetUnicodeCategory($_) -ne [Globalization.UnicodeCategory]::NonSpacingMark
        })
    $slug = ($ascii.ToLowerInvariant() -replace '[^a-z0-9]+', '-').Trim('-')
    if ($slug.Length -gt $MaxSlugLength) {
        $slug = $slug.Substring(0, $MaxSlugLength).Trim('-')
    }
    return $slug
}

if ($Message -notmatch $ConventionalPattern) {
    throw "Message hors Conventional Commits. Exemple : « feat(recipe): modèles du brut »."
}
$type = $Matches[1]
$scope = if ($Matches[3]) { $Matches[3] + '-' } else { '' }
$description = $Message.Substring($Message.IndexOf(': ') + 2)
$branch = "$type/$scope$(ConvertTo-Slug $description)"

if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    throw 'GitHub CLI introuvable : winget install GitHub.cli ; gh auth login'
}
if ((Get-NativeOutput git @('branch', '--show-current')) -ne 'main') {
    throw 'Lancez ce script depuis la branche main (.\scripts\synchro.ps1).'
}
$pathspec = @('--') + $(if ($Path.Count -gt 0) { $Path } else { @('.') })
if (-not (Get-NativeOutput git (@('status', '--porcelain') + $pathspec))) {
    throw 'Rien à livrer : aucun changement en cours.'
}
Invoke-Native git @('fetch', '--quiet', 'origin', 'main')
if ((Get-NativeOutput git @('rev-list', '--count', 'HEAD..origin/main')) -ne '0') {
    throw 'main est en retard sur GitHub : lancez .\scripts\synchro.ps1 puis relancez.'
}
if (Get-NativeOutput git @('branch', '--list', $branch)) {
    throw "La branche $branch existe déjà : changez le message ou lancez .\scripts\synchro.ps1."
}

Write-Host "Branche : $branch"
Invoke-Native git @('switch', '--create', $branch)
Invoke-Native git (@('add', '--all') + $pathspec)
& git commit --message $Message
if ($LASTEXITCODE -ne 0) {
    Invoke-Native git @('switch', 'main')
    Invoke-Native git @('branch', '--delete', '--force', $branch)
    throw 'Commit refusé (pre-commit) : corrigez puis relancez. Vos changements sont conservés.'
}

Invoke-Native git @('push', '--set-upstream', 'origin', $branch)
Invoke-Native gh @('pr', 'create', '--base', 'main', '--head', $branch, '--title', $Message,
    '--body-file', '.github/pull_request_template.md')
& gh pr merge $branch --auto --squash --delete-branch
if ($LASTEXITCODE -ne 0) {
    Write-Warning 'Fusion automatique non activée : cochez « Allow auto-merge » (Settings > General), puis fusionnez depuis la page de la pull request.'
}
Invoke-Native git @('switch', 'main')
if (-not $Attendre) {
    Write-Host 'Pull request ouverte. Elle se fusionnera seule quand les vérifications passeront.'
    Write-Host 'Avant de reprendre le travail : .\scripts\synchro.ps1'
    return
}

Write-Host 'Suivi des vérifications…'
Start-Sleep -Seconds $MergePollSeconds
& gh pr checks $branch --watch --fail-fast
if ($LASTEXITCODE -ne 0) {
    throw "Vérifications en échec : voir « gh pr checks $branch » ou la page de la pull request."
}
$deadline = (Get-Date).AddSeconds($MergeTimeoutSeconds)
while ((Get-NativeOutput gh @('pr', 'view', $branch, '--json', 'state', '--jq', '.state')) -ne 'MERGED') {
    if ((Get-Date) -gt $deadline) {
        throw 'La pull request n''est pas fusionnée : vérifiez la fusion automatique sur sa page.'
    }
    Start-Sleep -Seconds $MergePollSeconds
}
Write-Host 'Pull request fusionnée.'
& (Join-Path $PSScriptRoot 'synchro.ps1')
