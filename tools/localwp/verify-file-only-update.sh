#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Rejoue une mise à jour « fichiers seulement » d'une installation LocalWP
# existante : AUCUNE commande WP-CLI, aucune importation de base. Un paquet
# précédent sert d'installation existante (avec un pied de page personnalisé et
# une page modifiée) ; on copie le thème, l'extension et le mu-plugin actuels
# (miroir de windows/install-into-local-site.ps1), puis on vérifie que la base
# n'a pas bougé (sommes de contrôle) et que les nouveautés sont là.
#
#   PREV_ZIP=chemin/paquet-precedent.zip ./tools/localwp/verify-file-only-update.sh
# ---------------------------------------------------------------------------
set -uo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/common.sh"
yev_need php curl unzip mysqladmin node
PREV_ZIP="${PREV_ZIP:?Indiquez PREV_ZIP=paquet-precedent.zip}"
WORKROOT="${WORK_DIR:-$YEV_ROOT/.localwp-build}"
WORK="$WORKROOT/fileupdate"; CACHE="$WORKROOT/cache"
PORT="${PORT:-8895}"; BASE="http://localhost:$PORT"; SOCK="$WORK/db.sock"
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
X="$WORK/unzipped"; mkdir -p "$X"; unzip -q "$PREV_ZIP" -d "$X"
cp -a "$X/wp-content/." "$WORK/site/wp-content/"
$WP db import "$(find "$X" -maxdepth 1 -name '*.sql' | head -1)" >/dev/null 2>&1
$WP search-replace "http://yoga-et-vie-demo.local" "$BASE" --all-tables --quiet >/dev/null 2>&1

# L'installation existante : pied de page personnalisé dans l'éditeur du site + accueil modifié.
FOOT="$WORK/site/wp-content/themes/yoga-et-vie/parts/footer.html"
FID="$($WP post create --post_type=wp_template_part --post_status=publish --post_name=footer --post_title=Footer --post_content="$(sed 's#E-mail et téléphone à confirmer#Tél. 04 79 00 00 00 (pied de page personnalisé)#' "$FOOT")" --porcelain)"
$WP post term set "$FID" wp_theme yoga-et-vie >/dev/null; $WP post term set "$FID" wp_template_part_area footer >/dev/null
HID="$($WP post list --post_type=page --name=accueil --field=ID)"
$WP post update "$HID" --post_content="$($WP post get "$HID" --field=post_content)<!-- wp:paragraph --><p>TEXTE AJOUTÉ PAR L’ASSOCIATION</p><!-- /wp:paragraph -->" >/dev/null 2>&1
UI_PW="$(php -r 'echo bin2hex(random_bytes(10));')"; $WP user update demo-admin --user_pass="$UI_PW" >/dev/null 2>&1
( cd "$WORK/site" && exec php -S "localhost:$PORT" "$YEV_ROOT/tools/router.php" >"$WORK/php.log" 2>&1 ) & PHPPID=$!
for _ in $(seq 1 30); do curl -s -o /dev/null "$BASE/wp-login.php" && break; sleep 1; done

# Somme de contrôle des données qui comptent (hors transitoires / tâches planifiées).
snapshot() {
	{
		$WP db query "SELECT * FROM wp_posts ORDER BY ID" --skip-column-names 2>/dev/null
		$WP db query "SELECT * FROM wp_postmeta ORDER BY meta_id" --skip-column-names 2>/dev/null
		$WP db query "SELECT * FROM wp_users ORDER BY ID" --skip-column-names 2>/dev/null
		$WP db query "SELECT * FROM wp_terms ORDER BY term_id" --skip-column-names 2>/dev/null
		$WP db query "SELECT option_name,option_value FROM wp_options WHERE option_name NOT LIKE '%transient%' AND option_name NOT IN ('cron','recently_activated') ORDER BY option_name" --skip-column-names 2>/dev/null
	} | md5sum | cut -d' ' -f1
}
BEFORE_HTML="$(curl -s "$BASE/")"
BEFORE_SUM="$(snapshot)"
grep -q 'yev-admin-link' <<<"$BEFORE_HTML" && bad "le lien existait déjà avant la mise à jour ?" || ok "avant : pas de lien « Espace administration » (installation précédente)"
grep -q 'pied de page personnalisé' <<<"$BEFORE_HTML" && ok "avant : pied de page personnalisé bien affiché" || bad "pied de page personnalisé absent"

echo "== MISE À JOUR : copie des fichiers uniquement =="
C="$WORK/site/wp-content"
rm -rf "$C/themes/yoga-et-vie" "$C/plugins/yoga-et-vie-core"
cp -a "$YEV_ROOT/wordpress/wp-content/themes/yoga-et-vie" "$C/themes/"
cp -a "$YEV_ROOT/wordpress/wp-content/plugins/yoga-et-vie-core" "$C/plugins/"
cp "$YEV_LOCALWP/mu-plugins/yev-demo-support.php" "$C/mu-plugins/"
cp -a "$YEV_LOCALWP/seed/." "$C/yev-demo/"
cp "$YEV_ROOT/tools/seed-demo-content.php" "$YEV_ROOT/tools/fix-stored-content.php" "$C/yev-demo/"
sleep 3

AFTER_HTML="$(curl -s "$BASE/")"
[[ "$(grep -o 'class="yev-admin-link"' <<<"$AFTER_HTML" | wc -l)" == "1" ]] && ok "après : lien « Espace administration » présent (une seule fois)" || bad "après : lien absent ou en double"
grep -q "href=\"$BASE/wp-admin/\"" <<<"$AFTER_HTML" && ok "le lien utilise admin_url() ($BASE/wp-admin/)" || bad "href inattendu"
grep -q 'pied de page personnalisé' <<<"$AFTER_HTML" && ok "le pied de page personnalisé de l'utilisateur est conservé" || bad "pied de page personnalisé perdu"
grep -q 'TEXTE AJOUTÉ PAR L’ASSOCIATION' <<<"$AFTER_HTML" && ok "le texte ajouté par l'association est conservé" || bad "texte de l'association perdu"
[[ "$(snapshot)" == "$BEFORE_SUM" ]] && ok "base de données inchangée (articles, métadonnées, comptes, termes, réglages : somme de contrôle identique)" || bad "la base de données a changé !"
[[ "$($WP post list --post_type=wp_template_part --name=footer --post_status=any --format=count)" == "1" ]] && ok "le modèle de pied de page personnalisé existe toujours, non modifié" || bad "modèle de pied de page modifié"
PLAYWRIGHT_MODULE="${PLAYWRIGHT_MODULE:-playwright}" node "$YEV_ROOT/tools/qa/check-admin-link.mjs" "$BASE" "$WORK/shots" >"$WORK/link.log" 2>&1 && ok "contrôles du lien : comportement, accessibilité, mobile (4 largeurs)" || bad "contrôles du lien : $(grep '✘' "$WORK/link.log" | head -3)"
[[ "$(snapshot)" == "$BEFORE_SUM" ]] && ok "base toujours inchangée après les contrôles" || bad "la base a changé pendant les contrôles"
PLAYWRIGHT_MODULE="${PLAYWRIGHT_MODULE:-playwright}" node "$YEV_ROOT/tools/qa/validate-blocks.mjs" "$BASE" demo-admin "$UI_PW" >"$WORK/blocks.log" 2>&1 && ok "éditeur : aucun bloc invalide" || bad "blocs : $(tail -2 "$WORK/blocks.log")"

echo; echo "Résultat : $PASS réussis, $FAIL échoués"; [[ $FAIL -eq 0 ]]
