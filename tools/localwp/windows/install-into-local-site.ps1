<#
.SYNOPSIS
  Copie le thème, l'extension et les fichiers de démonstration Yoga et Vie dans un
  site LocalWP existant : première installation (méthode « manuelle » / de secours) OU
  mise à jour du thème et de l'extension d'un site déjà en place (relancer le même script).

.DESCRIPTION
  À lancer dans PowerShell depuis le dossier du dépôt (ou du ZIP GitHub décompressé).
  Le script ne touche qu'à wp-content de CE site Local ; il n'écrit aucun mot de passe
  et n'accède pas à Internet.

.PARAMETER SitePath
  Dossier du site Local, celui qui contient « app » et « conf » ; Local l'affiche avec
  « Go to site folder ». Exemple : "C:\Users\Moi\Local Sites\yoga-et-vie-demo"

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\tools\localwp\windows\install-into-local-site.ps1 -SitePath "C:\Users\Moi\Local Sites\yoga-et-vie-demo"

  Non testé sous Windows par l'auteur (voir docs/windows-localwp-setup.md) : en cas de
  doute, la copie manuelle décrite dans le document produit exactement le même résultat.
#>
param(
	[Parameter(Mandatory = $true)][string]$SitePath
)

$ErrorActionPreference = 'Stop'
$Repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$Public = Join-Path $SitePath 'app\public'
$Content = Join-Path $Public 'wp-content'

if (-not (Test-Path (Join-Path $Public 'wp-config.php'))) {
	throw "Dossier de site Local introuvable : '$SitePath' (attendu : un dossier contenant app\public\wp-config.php)."
}

# source (dans le dépôt) -> destination (dans wp-content du site Local)
$Copies = @(
	@('wordpress\wp-content\themes\yoga-et-vie',          'themes\yoga-et-vie'),
	@('wordpress\wp-content\plugins\yoga-et-vie-core',    'plugins\yoga-et-vie-core'),
	@('tools\localwp\mu-plugins\yev-demo-support.php',    'mu-plugins\yev-demo-support.php'),
	@('tools\localwp\seed',                               'yev-demo'),
	@('tools\seed-demo-content.php',                      'yev-demo\seed-demo-content.php'),
	@('tools\fix-stored-content.php',                     'yev-demo\fix-stored-content.php'),
	@('tools\demo-content',                               'yev-demo\demo-content'),
	@('tools\localwp\demo-photos',                        'yev-demo\demo-photos')
)

New-Item -ItemType Directory -Force -Path (Join-Path $Content 'mu-plugins') | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Content 'yev-demo')   | Out-Null

foreach ($c in $Copies) {
	$from = Join-Path $Repo $c[0]
	$to   = Join-Path $Content $c[1]
	if (-not (Test-Path $from)) { throw "Source introuvable : $from" }
	if (Test-Path $from -PathType Container) {
		New-Item -ItemType Directory -Force -Path $to | Out-Null
		Copy-Item -Path (Join-Path $from '*') -Destination $to -Recurse -Force
	} else {
		Copy-Item -Path $from -Destination $to -Force
	}
	Write-Host "OK  $($c[1])"
}

Write-Host ''
Write-Host 'Fichiers copiés (la base de données et vos réglages ne sont PAS touchés). Étape suivante : dans Local,'
Write-Host 'clic droit sur le site > Open site shell, puis :'
Write-Host '  - première installation :   wp eval-file wp-content/yev-demo/setup-demo.php'
Write-Host '  - mise à jour d''un site déjà installé :'
Write-Host '        wp eval-file wp-content/yev-demo/fix-stored-content.php          (simulation)'
Write-Host '        wp eval-file wp-content/yev-demo/fix-stored-content.php apply    (application)'
