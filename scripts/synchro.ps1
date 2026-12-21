<#
.SYNOPSIS
    Remet le dossier à jour avec GitHub et supprime les branches locales déjà fusionnées.
.DESCRIPTION
    Revient sur main, récupère les derniers commits, supprime les branches locales dont la
    branche distante a disparu (fusionnées puis supprimées sur GitHub) et affiche l'état
    des pull requests en cours.
.EXAMPLE
    .\scripts\synchro.ps1
#>
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)

function Invoke-Native {
    param([Parameter(Mandatory = $true)][string]$Exe, [string[]]$Arguments = @())
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Échec de « $Exe $($Arguments -join ' ') » (code $LASTEXITCODE)."
    }
}

Invoke-Native git @('switch', 'main')
Invoke-Native git @('pull', '--ff-only', '--prune')

$refs = & git for-each-ref --format '%(refname:short)|%(upstream:track)' refs/heads
if ($LASTEXITCODE -ne 0) {
    throw 'Échec de la lecture des branches locales.'
}
foreach ($ref in $refs) {
    $name, $track = $ref -split '\|', 2
    if ($track -eq '[gone]') {
        Invoke-Native git @('branch', '--delete', '--force', $name)
    }
}

if (Get-Command gh -ErrorAction SilentlyContinue) {
    & gh pr status
}
