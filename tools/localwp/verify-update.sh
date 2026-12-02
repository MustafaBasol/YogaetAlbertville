#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Rejoue la MISE À JOUR d'une installation LocalWP existante (sans réimporter
# la base) : un ANCIEN paquet est importé, une page est modifiée « comme le ferait
# l'association », puis on copie les nouveaux fichiers du thème/extension (miroir
# de windows/install-into-local-site.ps1) et on lance fix-stored-content.php.
#
#   OLD_ZIP=chemin/ancien-paquet.zip ./tools/localwp/verify-update.sh
#
# Vérifie : bug présent avant, absent après ; modifications de l'utilisateur
# conservées ; comptes et réglages intacts ; parité éditeur / site.
# ---------------------------------------------------------------------------
set -uo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/common.sh"
yev_need php curl unzip mysqladmin node
OLD_ZIP="${OLD_ZIP:?Indiquez OLD_ZIP=ancien-paquet.zip}"
WORKROOT="${WORK_DIR:-$YEV_ROOT/.localwp-build}"
WORK="$WORKROOT/update"; CACHE="$WORKROOT/cache"
PORT="${PORT:-8896}"; BASE="http://localhost:$PORT"; SOCK="$WORK/db.sock"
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
$WP core install --url="$BASE" --title="Vierge" --admin_user=local-admin --admin_password="$(php -r 'echo bin2hex(random_bytes(8));')" --admin_email=x@example.test --skip-email >/dev/null
X="$WORK/unzipped"; mkdir -p "$X"; unzip -q "$OLD_ZIP" -d "$X"
cp -a "$X/wp-content/." "$WORK/site/wp-content/"
$WP db import "$(find "$X" -maxdepth 1 -name '*.sql' | head -1)" >/dev/null 2>&1
$WP search-replace "http://yoga-et-vie-demo.local" "$BASE" --all-tables --quiet >/dev/null 2>&1
UI_PW="$(php -r 'echo bin2hex(random_bytes(10));')"
$WP user update demo-admin --user_pass="$UI_PW" >/dev/null 2>&1
( cd "$WORK/site" && exec php -S "localhost:$PORT" "$YEV_ROOT/tools/router.php" >"$WORK/php.log" 2>&1 ) & PHPPID=$!
for _ in $(seq 1 30); do curl -s -o /dev/null "$BASE/wp-login.php" && break; sleep 1; done

# L'association a déjà modifié l'accueil et ajouté une page.
HID="$($WP post list --post_type=page --name=accueil --field=ID)"
CONTENT="$($WP post get "$HID" --field=post_content)"
$WP post update "$HID" --post_content="${CONTENT/Yoga et Vie/Yoga et Vie (TEXTE MODIFIÉ PAR L’ASSOCIATION)}" >/dev/null 2>&1
$WP post create --post_type=page --post_status=publish --post_title='Page de l’association' --post_content='<!-- wp:paragraph --><p>Texte à conserver</p><!-- /wp:paragraph -->' >/dev/null 2>&1
HASH_BEFORE="$($WP user get demo-admin --field=user_pass)"; TZ_BEFORE="$($WP option get timezone_string)"

export PLAYWRIGHT_MODULE="${PLAYWRIGHT_MODULE:-playwright}"
echo "== AVANT la mise à jour (ancien thème/extension) : le défaut doit être visible =="
node "$YEV_ROOT/tools/qa/validate-blocks.mjs" "$BASE" demo-admin "$UI_PW" >"$WORK/before.log" 2>&1
grep -q "silencieusement" "$WORK/before.log" && ok "l'éditeur « répare » silencieusement un bloc (défaut reproduit)" || bad "défaut non reproduit : $(tail -2 "$WORK/before.log")"

echo "== MISE À JOUR : copie des fichiers (thème, extension, mu-plugin, yev-demo) — base non touchée =="
C="$WORK/site/wp-content"
rm -rf "$C/themes/yoga-et-vie" "$C/plugins/yoga-et-vie-core"
cp -a "$YEV_ROOT/wordpress/wp-content/themes/yoga-et-vie" "$C/themes/"
cp -a "$YEV_ROOT/wordpress/wp-content/plugins/yoga-et-vie-core" "$C/plugins/"
cp "$YEV_LOCALWP/mu-plugins/yev-demo-support.php" "$C/mu-plugins/"
cp -a "$YEV_LOCALWP/seed/." "$C/yev-demo/"
cp "$YEV_ROOT/tools/seed-demo-content.php" "$YEV_ROOT/tools/fix-stored-content.php" "$C/yev-demo/"
sleep 3
DRY="$(cd "$WORK/site" && $WP eval-file wp-content/yev-demo/fix-stored-content.php 2>&1)"
grep -q "À corriger" <<<"$DRY" && ok "simulation : liste les pages à corriger sans rien modifier" || bad "simulation : $DRY"
[[ "$($WP post get "$HID" --field=post_content | grep -c 'yev-mt-50')" == "0" ]] && ok "la simulation n'a rien écrit" || bad "la simulation a modifié la base"
APPLY="$(cd "$WORK/site" && $WP eval-file wp-content/yev-demo/fix-stored-content.php apply 2>&1)"
grep -q "mis à jour" <<<"$APPLY" && ok "correction appliquée" || bad "application : $APPLY"
AGAIN="$(cd "$WORK/site" && $WP eval-file wp-content/yev-demo/fix-stored-content.php 2>&1)"
grep -q "Rien à corriger" <<<"$AGAIN" && ok "relancer le script ne change plus rien (répétable)" || bad "non idempotent : $AGAIN"

echo "== APRÈS =="
$WP post get "$HID" --field=post_content | grep -q "TEXTE MODIFIÉ PAR L’ASSOCIATION" && ok "texte modifié par l'association conservé" || bad "texte de l'utilisateur perdu"
[[ "$($WP post list --post_type=page --post_status=publish --name=page-de-lassociation --format=count)" == "1" ]] && ok "page ajoutée par l'association conservée" || bad "page ajoutée perdue"
[[ "$($WP user get demo-admin --field=user_pass)" == "$HASH_BEFORE" ]] && ok "mot de passe du compte inchangé" || bad "mot de passe modifié"
[[ "$($WP option get timezone_string)" == "$TZ_BEFORE" && "$($WP option get yev_demo_mode)" == "1" ]] && ok "réglages inchangés" || bad "réglages modifiés"
[[ "$($WP post list --post_type=revision --post_status=any --post_parent="$HID" --format=count 2>/dev/null)" -ge 1 ]] && ok "ancienne version de l'accueil conservée dans les révisions" || bad "pas de révision"
node "$YEV_ROOT/tools/qa/validate-blocks.mjs" "$BASE" demo-admin "$UI_PW" >"$WORK/after.log" 2>&1 && ok "plus aucun bloc invalide ni réparé en silence" || bad "validation des blocs : $(tail -3 "$WORK/after.log")"
PARITY_PAGES=accueil,les-cours,contact PARITY_WIDTHS=1440 node "$YEV_ROOT/tools/qa/editor-parity.mjs" "$BASE" demo-admin "$UI_PW" "$WORK/parity" >"$WORK/parity.log" 2>&1 && ok "parité éditeur / site (accueil, les cours, contact)" || bad "parité : $(grep -E '✘|·' "$WORK/parity.log" | head -5)"

echo; echo "Résultat : $PASS réussis, $FAIL échoués"; [[ $FAIL -eq 0 ]]
