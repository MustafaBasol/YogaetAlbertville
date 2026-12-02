#!/usr/bin/env bash
# Fonctions communes aux scripts tools/localwp/*.sh (à sourcer, pas à exécuter).
#
# Elles démarrent une base MariaDB/MySQL PRIVÉE et jetable (socket Unix, pas de
# réseau, aucun mot de passe : elle n'existe que le temps du script), et
# préparent WordPress + WP-CLI dans un dossier de travail ignoré par git.

YEV_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
YEV_LOCALWP="$YEV_ROOT/tools/localwp"
WP_VERSION="${WP_VERSION:-7.1.2}"
export COMPOSER_ALLOW_SUPERUSER=1

die() { echo "✘ $*" >&2; exit 1; }
say() { echo "→ $*"; }

yev_need() {
	local missing=0 c
	for c in "$@"; do
		command -v "$c" >/dev/null 2>&1 || { echo "✘ Outil manquant : $c" >&2; missing=1; }
	done
	[[ $missing -eq 0 ]] || die "Installez les outils manquants (voir docs/windows-localwp-setup.md, section « Reconstruire le paquet »)."
}

# Téléchargement (une seule fois) de WordPress et de WP-CLI dans $1 (cache).
yev_fetch_tools() {
	local cache="$1"
	mkdir -p "$cache"
	if [[ ! -f "$cache/wordpress/wp-load.php" ]]; then
		say "Téléchargement de WordPress $WP_VERSION…"
		composer create-project --no-interaction --no-scripts --quiet johnpbloch/wordpress-core "$cache/wordpress" "$WP_VERSION"
		rm -rf "$cache/wordpress/vendor" "$cache/wordpress/composer.json" "$cache/wordpress/composer.lock"
	fi
	if [[ ! -f "$cache/wpcli/vendor/bin/wp" ]]; then
		say "Téléchargement de WP-CLI…"
		mkdir -p "$cache/wpcli"
		(
			cd "$cache/wpcli"
			echo '{}' > composer.json
			composer config --no-plugins allow-plugins.composer/installers false
			composer require --no-interaction --quiet wp-cli/wp-cli-bundle
		)
	fi
}

# Démarre une base privée : yev_db_start <datadir> <socket>
yev_db_start() {
	local data="$1" sock="$2" me daemon
	me="$(id -un)"
	daemon="$(command -v mariadbd || command -v mysqld)" || die "mariadbd/mysqld introuvable."
	mkdir -p "$data"
	if [[ ! -d "$data/mysql" ]]; then
		if command -v mariadb-install-db >/dev/null 2>&1; then
			mariadb-install-db --no-defaults --user="$me" --datadir="$data" --auth-root-authentication-method=normal >/dev/null 2>&1
		else
			"$daemon" --no-defaults --initialize-insecure --user="$me" --datadir="$data" >/dev/null 2>&1
		fi
	fi
	"$daemon" --no-defaults --user="$me" --datadir="$data" --socket="$sock" --skip-networking \
		--pid-file="$data/db.pid" --log-error="$data/error.log" >/dev/null 2>&1 &
	local i
	for i in $(seq 1 60); do
		if mysqladmin --no-defaults --socket="$sock" -uroot ping >/dev/null 2>&1; then
			return 0
		fi
		sleep 1
	done
	die "La base privée ne démarre pas (voir $data/error.log)."
}

yev_db_stop() {
	local sock="$1"
	mysqladmin --no-defaults --socket="$sock" -uroot shutdown >/dev/null 2>&1 || true
}
