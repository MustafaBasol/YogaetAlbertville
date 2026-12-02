#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Fabrique le paquet d'import LocalWP de la démonstration Yoga et Vie.
#
#   ./tools/localwp/build-import-package.sh
#
# Résultat (ignoré par git — il contient une base de données) :
#   dist/localwp/yoga-et-vie-demo-localwp-import.zip       (+ .sha256)
#
# Contenu du .zip — exactement ce que LocalWP documente pour un import :
#   yoga-et-vie-demo.sql      base de données WordPress (préfixe wp_)
#   wp-content/               thème, extension, mu-plugin de démo, médias, langues
#
# Principe : un WordPress jetable + une base MariaDB privée sont créés dans
# .localwp-build/ (git-ignoré), la démonstration y est installée par
# tools/localwp/seed/setup-demo.php, puis la base est exportée.
#
# Variables : WP_VERSION (7.1.2), SITE_URL (http://yoga-et-vie-demo.local),
#             YEV_LANG_DIR (dossier contenant fr_FR.mo, admin-fr_FR.mo… à embarquer ;
#             sinon le pack fr_FR est téléchargé depuis wordpress.org s'il est joignable).
# Prérequis : php 8.2+, composer, zip, mariadbd ou mysqld (+ clients mysql/mysqldump).
# Aucun mot de passe n'est lu, écrit ou affiché : le compte administrateur est
# créé avec un mot de passe aléatoire non conservé (voir docs/windows-localwp-setup.md).
# ---------------------------------------------------------------------------
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/common.sh"

yev_need php composer zip mysqladmin mysqldump
[[ -n "$(command -v mariadbd || command -v mysqld)" ]] || die "mariadbd ou mysqld requis."

SITE_URL="${SITE_URL:-http://yoga-et-vie-demo.local}"
WORK="${WORK_DIR:-$YEV_ROOT/.localwp-build}"
OUT="$YEV_ROOT/dist/localwp"
NAME="yoga-et-vie-demo-localwp-import"
SOCK="$WORK/db.sock"

mkdir -p "$WORK" "$OUT"
yev_fetch_tools "$WORK/cache"
WPCLI="$WORK/cache/wpcli/vendor/bin/wp"

# Site jetable (repart de zéro à chaque construction).
SITE="$WORK/site"
rm -rf "$SITE" "$WORK/mysql"
cp -a "$WORK/cache/wordpress" "$SITE"
trap 'yev_db_stop "$SOCK"' EXIT
say "Démarrage de la base privée…"
yev_db_start "$WORK/mysql" "$SOCK"
mysql --no-defaults --socket="$SOCK" -uroot -e "CREATE DATABASE local CHARACTER SET utf8mb4;"

WP="$WPCLI --path=$SITE --allow-root"
$WP config create --dbname=local --dbuser=root --dbpass='' --dbhost="localhost:$SOCK" --dbprefix=wp_ --skip-check --force \
	--extra-php <<'PHP' >/dev/null
define( 'WP_ENVIRONMENT_TYPE', 'local' );
define( 'DISABLE_WP_CRON', true );
PHP

say "Installation de WordPress (anglais ; le français est appliqué ensuite)…"
TMP_PASS="$(php -r 'echo bin2hex(random_bytes(16));')"   # jamais affiché, jamais conservé
$WP core install --url="$SITE_URL" --title="Yoga et Vie Albertville" \
	--admin_user=demo-admin --admin_password="$TMP_PASS" --admin_email=demo-admin@example.test --skip-email >/dev/null
unset TMP_PASS

# Fichiers de la démonstration.
C="$SITE/wp-content"
rm -rf "$C/plugins/akismet" "$C/plugins/hello.php"
cp -a "$YEV_ROOT/wordpress/wp-content/themes/yoga-et-vie" "$C/themes/"
cp -a "$YEV_ROOT/wordpress/wp-content/plugins/yoga-et-vie-core" "$C/plugins/"
mkdir -p "$C/mu-plugins" "$C/yev-demo" "$C/languages"
cp "$YEV_LOCALWP/mu-plugins/yev-demo-support.php" "$C/mu-plugins/"
cp "$YEV_LOCALWP/seed/"*.php "$C/yev-demo/"
cp "$YEV_ROOT/tools/seed-demo-content.php" "$C/yev-demo/seed-demo-content.php"   # le seeder existant, non modifié
cp "$YEV_ROOT/tools/fix-stored-content.php" "$C/yev-demo/fix-stored-content.php"   # mise à niveau du contenu déjà enregistré
cp -a "$YEV_ROOT/tools/demo-content" "$C/yev-demo/demo-content"
cp -a "$YEV_LOCALWP/demo-photos" "$C/yev-demo/demo-photos"

# Langue : pack embarqué si fourni, sinon téléchargement.
if [[ -n "${YEV_LANG_DIR:-}" ]]; then
	say "Langues fr_FR depuis $YEV_LANG_DIR"
	cp "$YEV_LANG_DIR"/*fr_FR* "$C/languages/"
fi

say "Installation de la démonstration (thème, extension, contenu, planning)…"
YEV_DEMO_PASSWORD_MODE=discard $WP eval-file "$C/yev-demo/setup-demo.php"

# Nettoyage avant export.
$WP transient delete --all >/dev/null 2>&1 || true
$WP user session destroy demo-admin --all >/dev/null 2>&1 || true
$WP cache flush >/dev/null 2>&1 || true

say "Export de la base…"
SQL="$WORK/yoga-et-vie-demo.sql"
$WP db export "$SQL" --default-character-set=utf8mb4 --add-drop-table >/dev/null
# Rend le dump lisible par MySQL 5.7/8 comme par MariaDB (lignes propres à MariaDB retirées).
sed -i '/^\/\*M!/d' "$SQL"
grep -qiE 'uca1400|ENGINE=Aria|PAGE_CHECKSUM' "$SQL" && die "Le dump contient une syntaxe propre à MariaDB (uca1400/Aria)."

# Garde-fous : rien d'hérité de Joomla ni de secret.
if grep -qiE 'joomla|DB_PASSWORD|AUTH_KEY|BEGIN (RSA|OPENSSH|PRIVATE)' "$SQL"; then
	die "Motif sensible trouvé dans le dump — vérifiez avant de continuer."
fi

# Assemblage : uniquement le .sql et wp-content (format d'import documenté par LocalWP).
STAGE="$WORK/stage"
rm -rf "$STAGE"
mkdir -p "$STAGE/wp-content"
cp "$SQL" "$STAGE/yoga-et-vie-demo.sql"
mkdir -p "$STAGE/wp-content/themes" "$STAGE/wp-content/plugins"
cp -a "$C/themes/yoga-et-vie" "$STAGE/wp-content/themes/"            # seul thème embarqué (Local fournit les siens)
cp -a "$C/plugins/yoga-et-vie-core" "$STAGE/wp-content/plugins/"     # seule extension embarquée
for d in mu-plugins yev-demo uploads languages; do
	[[ -d "$C/$d" ]] && cp -a "$C/$d" "$STAGE/wp-content/$d"
done
find "$STAGE" -name '.DS_Store' -delete
rm -f "$OUT/$NAME.zip" "$OUT/$NAME.zip.sha256"
(cd "$STAGE" && zip -qr -X "$OUT/$NAME.zip" yoga-et-vie-demo.sql wp-content)
(cd "$OUT" && sha256sum "$NAME.zip" > "$NAME.zip.sha256")

say "Paquet prêt : $OUT/$NAME.zip ($(du -h "$OUT/$NAME.zip" | cut -f1))"
echo "   Sauvegardez-le hors du dépôt : il n'est pas versionné (base de données)."
