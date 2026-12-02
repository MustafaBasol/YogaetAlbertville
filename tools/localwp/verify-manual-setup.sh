#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Vérifie la méthode « manuelle » (docs/windows-localwp-setup.md, partie B) :
# site WordPress vierge créé avec un administrateur « demo-admin » (comme
# l'assistant de LocalWP), copie des fichiers selon la table de
# tools/localwp/windows/install-into-local-site.ps1, puis la commande
#   wp eval-file wp-content/yev-demo/setup-demo.php
#
#   ./tools/localwp/verify-manual-setup.sh
# ---------------------------------------------------------------------------
set -uo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/common.sh"
yev_need php curl mysqladmin
WORKROOT="${WORK_DIR:-$YEV_ROOT/.localwp-build}"
WORK="$WORKROOT/manual"; CACHE="$WORKROOT/cache"
PORT="${PORT:-8897}"; BASE="http://localhost:$PORT"; SOCK="$WORK/db.sock"
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "  ✔ $*"; }
bad() { FAIL=$((FAIL+1)); echo "  ✘ $*"; }
PHPPID=""; trap '[[ -n "$PHPPID" ]] && kill "$PHPPID" 2>/dev/null; yev_db_stop "$SOCK"' EXIT

yev_fetch_tools "$CACHE"
rm -rf "$WORK"; mkdir -p "$WORK"; cp -a "$CACHE/wordpress" "$WORK/site"
yev_db_start "$WORK/mysql" "$SOCK"
mysql --no-defaults --socket="$SOCK" -uroot -e "CREATE DATABASE local CHARACTER SET utf8mb4;"
WP="$CACHE/wpcli/vendor/bin/wp --path=$WORK/site --allow-root"
$WP config create --dbname=local --dbuser=root --dbpass='' --dbhost="localhost:$SOCK" --skip-check --force >/dev/null
$WP core install --url="$BASE" --title="Mon site" --admin_user=demo-admin --admin_password="$(php -r 'echo bin2hex(random_bytes(8));')" --admin_email=x@example.test --skip-email >/dev/null
HASH_BEFORE="$($WP user get demo-admin --field=user_pass)"

# --- Copie des fichiers (miroir de install-into-local-site.ps1) ---
C="$WORK/site/wp-content"; mkdir -p "$C/mu-plugins" "$C/yev-demo"
cp -a "$YEV_ROOT/wordpress/wp-content/themes/yoga-et-vie" "$C/themes/"
cp -a "$YEV_ROOT/wordpress/wp-content/plugins/yoga-et-vie-core" "$C/plugins/"
cp "$YEV_LOCALWP/mu-plugins/yev-demo-support.php" "$C/mu-plugins/"
cp -a "$YEV_LOCALWP/seed/." "$C/yev-demo/"
cp "$YEV_ROOT/tools/seed-demo-content.php" "$YEV_ROOT/tools/fix-stored-content.php" "$C/yev-demo/"
cp -a "$YEV_ROOT/tools/demo-content" "$C/yev-demo/demo-content"
cp -a "$YEV_LOCALWP/demo-photos" "$C/yev-demo/demo-photos"

echo "== wp eval-file wp-content/yev-demo/setup-demo.php =="
SETUP_OUT="$( cd "$WORK/site" && $WP eval-file wp-content/yev-demo/setup-demo.php 2>&1 )"
tail -3 <<<"$SETUP_OUT"
[[ "$($WP user get demo-admin --field=user_pass)" == "$HASH_BEFORE" ]] && ok "mot de passe du compte existant inchangé" || bad "mot de passe modifié"
[[ "$($WP option get stylesheet)" == "yoga-et-vie" ]] && ok "thème activé" || bad "thème"
$WP plugin is-active yoga-et-vie-core && ok "extension activée" || bad "extension"
[[ "$($WP post list --post_type=page --format=count)" == "9" ]] && ok "9 pages" || bad "pages"
[[ "$($WP post list --post_type=yev_cours --format=count)" == "5" ]] && ok "5 cours" || bad "cours"
[[ "$($WP option get timezone_string)" == "Europe/Paris" ]] && ok "fuseau Europe/Paris" || bad "fuseau"
[[ "$($WP option get yev_demo_mode)" == "1" ]] && ok "mode démonstration actif" || bad "mode démo"
FR="$($WP eval 'echo yev_demo_french_status();')"
if [[ "$FR" == "complete" ]]; then ok "traduction française complète téléchargée"
elif grep -q "Traduction française" <<<"$SETUP_OUT"; then ok "pas d'Internet ici : état du français « $FR », avertissement affiché comme prévu"
else bad "état du français « $FR » sans avertissement"; fi
( cd "$WORK/site" && exec php -S "localhost:$PORT" "$YEV_ROOT/tools/router.php" >"$WORK/php.log" 2>&1 ) & PHPPID=$!
for _ in $(seq 1 30); do curl -s -o /dev/null "$BASE/wp-login.php" && break; sleep 1; done
for p in / /les-cours/ /evenements/ /contact/ /cours/yoga-doux/; do
	[[ "$(curl -s -o /dev/null -w '%{http_code}' "$BASE$p")" == "200" ]] && ok "200 $p" || bad "$p"
done
PLAN="$(curl -s "$BASE/les-cours/")"
grep -q "18h30" <<<"$PLAN" && ok "planning d'exemple affiché" || bad "planning"
echo; echo "Résultat : $PASS réussis, $FAIL échoués"; [[ $FAIL -eq 0 ]]
