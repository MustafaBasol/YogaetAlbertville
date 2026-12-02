#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Vérifie le paquet d'import en le rejouant comme LocalWP le fait :
# un WordPress « vierge » (autre base, AUTRE adresse) reçoit le wp-content du
# .zip et le .sql, puis l'adresse du paquet est remplacée par la nouvelle (wp
# search-replace), comme LocalWP le fait à l'import.
#
#   ./tools/localwp/verify-import-package.sh [paquet.zip]
#
# ⚠️ Ceci teste le CONTENU du paquet sur PHP + MariaDB/MySQL, PAS le logiciel
# LocalWP lui-même (non installable ici) : voir docs/windows-localwp-setup.md.
# ---------------------------------------------------------------------------
set -uo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib/common.sh"

yev_need php curl unzip mysqladmin
ZIP="${1:-$YEV_ROOT/dist/localwp/yoga-et-vie-demo-localwp-import.zip}"
[[ -f "$ZIP" ]] || die "Paquet introuvable : $ZIP (lancez d'abord build-import-package.sh)"

WORK="${WORK_DIR:-$YEV_ROOT/.localwp-build}/verify"
PORT="${PORT:-8899}"
BASE="http://localhost:$PORT"
SOCK="$WORK/db.sock"
PASS=0; FAIL=0
ok()   { PASS=$((PASS+1)); echo "  ✔ $*"; }
bad()  { FAIL=$((FAIL+1)); echo "  ✘ $*"; }
check(){ local d="$1"; shift; if "$@" >/dev/null 2>&1; then ok "$d"; else bad "$d"; fi; }

PHPPID=""
cleanup() { [[ -n "$PHPPID" ]] && kill "$PHPPID" 2>/dev/null; yev_db_stop "$SOCK"; }
trap cleanup EXIT

yev_fetch_tools "${WORK_DIR:-$YEV_ROOT/.localwp-build}/cache"
CACHE="${WORK_DIR:-$YEV_ROOT/.localwp-build}/cache"
WP="$CACHE/wpcli/vendor/bin/wp --path=$WORK/site --allow-root"

rm -rf "$WORK"; mkdir -p "$WORK"
cp -a "$CACHE/wordpress" "$WORK/site"
yev_db_start "$WORK/mysql" "$SOCK"
mysql --no-defaults --socket="$SOCK" -uroot -e "CREATE DATABASE local CHARACTER SET utf8mb4;"
$WP config create --dbname=local --dbuser=root --dbpass='' --dbhost="localhost:$SOCK" --skip-check --force --extra-php >/dev/null <<'PHP'
define( 'DISABLE_WP_CRON', true );
PHP
# « Site vierge » comme celui que crée LocalWP (autre adresse, autre compte).
$WP core install --url="$BASE" --title="Vierge" --admin_user=local-admin --admin_password="$(php -r 'echo bin2hex(random_bytes(8));')" --admin_email=x@example.test --skip-email >/dev/null

echo "== Import du paquet (zip → wp-content + base) =="
X="$WORK/unzipped"; mkdir -p "$X"; unzip -q "$ZIP" -d "$X"
SQLFILE="$(find "$X" -maxdepth 1 -name '*.sql' | head -1)"
check "le zip contient un .sql à la racine" test -n "$SQLFILE"
check "le zip contient wp-content/" test -d "$X/wp-content"
check "le zip ne contient QUE .sql + wp-content" test "$(ls -A "$X" | wc -l)" = 2
cp -a "$X/wp-content/." "$WORK/site/wp-content/"
$WP db import "$SQLFILE" >/dev/null 2>&1 && ok "import SQL (wp db import)" || bad "import SQL"
# LocalWP remplace l'adresse du paquet par celle du nouveau site ; on l'émule (wp search-replace).
$WP search-replace "http://yoga-et-vie-demo.local" "$BASE" --all-tables --quiet >/dev/null 2>&1 && ok "adresse remplacée par $BASE (comme LocalWP)" || bad "search-replace"

# Lance un serveur HTTP (routeur du dépôt pour les permaliens).
( cd "$WORK/site" && exec php -S "localhost:$PORT" "$YEV_ROOT/tools/router.php" >"$WORK/php.log" 2>&1 ) &
PHPPID=$!
for _ in $(seq 1 30); do curl -s -o /dev/null "$BASE/wp-login.php" && break; sleep 1; done

get() { curl -s -L -m 60 "$BASE$1"; }
code() { curl -s -o /dev/null -w '%{http_code}' -m 60 "$BASE$1"; }

echo "== Réglages =="
opt() { $WP option get "$1" 2>/dev/null; }
[[ "$(opt timezone_string)" == "Europe/Paris" ]] && ok "fuseau Europe/Paris" || bad "fuseau"
[[ "$(opt WPLANG)" == "fr_FR" ]] && ok "langue du site fr_FR" || bad "langue fr_FR"
[[ "$(opt permalink_structure)" == "/%postname%/" ]] && ok "permaliens /%postname%/" || bad "permaliens"
[[ "$(opt show_on_front)" == "page" ]] && ok "page d'accueil statique" || bad "page d'accueil"
[[ "$(opt blog_public)" == "0" ]] && ok "moteurs de recherche : découragés" || bad "blog_public"
[[ "$($WP eval 'echo yev_setting("contact_enabled") ? "on" : "off";' 2>/dev/null)" == "off" ]] && ok "formulaire de contact : mode démonstration" || bad "contact"
[[ "$($WP eval 'echo wp_date("j F Y", strtotime("2026-12-02"));' 2>/dev/null)" == "2 décembre 2026" ]] && ok "dates en français (2 décembre 2026)" || bad "format de date français"
[[ "$($WP user get demo-admin --field=roles 2>/dev/null)" == *administrator* ]] && ok "compte demo-admin = administrateur" || bad "demo-admin"
[[ "$($WP user meta get demo-admin locale 2>/dev/null)" == "fr_FR" ]] && ok "demo-admin : administration en français" || bad "locale demo-admin"
[[ "$($WP post list --post_type=page --post_status=publish --format=count 2>/dev/null)" == "9" ]] && ok "9 pages publiées" || bad "pages"
[[ "$($WP post list --post_type=yev_cours --post_status=publish --format=count 2>/dev/null)" == "5" ]] && ok "5 cours" || bad "cours"
[[ "$($WP post list --post_type=post --post_status=publish --format=count 2>/dev/null)" == "4" ]] && ok "4 articles (3 événements + 1 actualité)" || bad "articles"

echo "== Pages publiques (site importé à une autre adresse) =="
for p in / /le-yoga/ /les-cours/ /association/ /evenements/ /infos-pratiques/ /contact/ /mentions-legales/ /politique-de-confidentialite/ \
	/cours/yoga-pour-tous/ /cours/yoga-doux/ /stage-respirer-sancrer/ /atelier-decouverte-respiration/ /assemblee-generale/ /bienvenue-nouveau-site/; do
	[[ "$(code "$p")" == "200" ]] && ok "200 $p" || bad "$p → $(code "$p")"
done

HOME_HTML="$(get /)"
HTML_ALL="$(for p in / /les-cours/ /evenements/ /contact/; do get "$p"; done)"
for l in /le-yoga/ /les-cours/ /association/ /evenements/ /infos-pratiques/ /contact/; do
	grep -q "href=\"[^\"]*${l}\"" <<<"$HOME_HTML" && ok "navigation : lien $l" || bad "navigation : lien $l"
done
grep -q 'yoga-et-vie-demo.local' <<<"$HTML_ALL" && bad "adresse du paquet encore présente dans le HTML" || ok "aucune adresse figée (indépendant du domaine)"
grep -qi 'lang="fr-FR"' <<<"$HOME_HTML" && ok "<html lang=fr-FR>" || bad "lang"
grep -q 'custom-logo\|site-logo' <<<"$HOME_HTML" && ok "logo présent dans l'en-tête" || bad "logo"
LOGO="$(grep -oE 'src="[^"]*yoga-et-vie-logo[^"]*"' <<<"$HOME_HTML" | head -1 | sed 's/src="//;s/"$//')"
[[ -n "$LOGO" && "$(curl -s -o /dev/null -w '%{http_code}' "${LOGO/#\//$BASE/}")" == "200" ]] && ok "logo officiel chargé ($LOGO)" || bad "logo officiel introuvable"
# Aucune ressource (script, feuille de style, image, police) hors du site.
EXT="$(grep -oE '(src|href)="https?://[^"]+"' <<<"$HTML_ALL" | grep -vE "https?://(localhost|127\.0\.0\.1)" | grep -E 'src=|\.css|\.js|\.woff' || true)"
[[ -z "$EXT" ]] && ok "aucune ressource externe (CSS/JS/image/police)" || bad "ressources externes : $EXT"
grep -qiE 'google-analytics|googletagmanager|gravatar|fonts\.g|facebook\.net|doubleclick' <<<"$HTML_ALL" && bad "traceur détecté" || ok "aucun traceur"

echo "== Planning et événements =="
COURSES="$(get /les-cours/)"
for t in Lundi "18h30" Mardi "9h30" Mercredi Jeudi Vendredi; do grep -q "$t" <<<"$COURSES" && ok "planning : $t" || bad "planning : $t"; done
EV="$(get /evenements/)"
grep -qE 'janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre' <<<"$EV$(get /stage-respirer-sancrer/)" && ok "dates d'événement en français" || bad "dates d'événement"

echo "== Le planning se met à jour tout seul =="
ID="$($WP post list --post_type=yev_cours --name=yoga-doux --field=ID 2>/dev/null)"
$WP post meta update "$ID" yev_day samedi >/dev/null 2>&1; $WP post meta update "$ID" yev_start 07:15 >/dev/null 2>&1
AFTER="$(get /les-cours/)"
grep -q '7h15' <<<"$AFTER" && ok "nouvel horaire « 7h15 » visible" || bad "horaire modifié non visible"
grep -q 'Samedi' <<<"$AFTER" && ok "nouveau jour « Samedi » visible" || bad "jour modifié non visible"
NEW="$($WP post create --post_type=yev_cours --post_status=publish --post_title='Yoga du dimanche (test)' --porcelain 2>/dev/null)"
$WP post meta update "$NEW" yev_day dimanche >/dev/null 2>&1; $WP post meta update "$NEW" yev_start 10:00 >/dev/null 2>&1
grep -q 'Yoga du dimanche (test)' <<<"$(get /les-cours/)" && ok "nouveau cours ajouté au planning" || bad "nouveau cours absent du planning"

echo "== Aucun trafic externe, aucun e-mail (côté serveur web) =="
cat > "$WORK/site/wp-content/mu-plugins/zz-verify.php" <<'PHP'
<?php
add_action( 'init', function () {
	if ( ! isset( $_GET['yev_verify'] ) ) { return; }
	$http = wp_remote_get( 'https://example.org/' );
	header( 'Content-Type: text/plain' );
	echo 'http=' . ( is_wp_error( $http ) ? $http->get_error_code() : 'ALLOWED' ) . "\n";
	echo 'mail=' . ( wp_mail( 'x@example.test', 's', 'b' ) ? 'SENT' : 'blocked' ) . "\n";
	echo 'avatars=' . ( get_option( 'show_avatars' ) ? 'on' : 'off' ) . "\n";
	exit;
}, 99 );
PHP
RES="$(get '/?yev_verify=1')"
grep -q 'http=yev_demo_offline' <<<"$RES" && ok "requête externe bloquée" || bad "requête externe non bloquée ($RES)"
grep -q 'mail=blocked' <<<"$RES" && ok "wp_mail bloqué" || bad "wp_mail non bloqué"
grep -q 'avatars=off' <<<"$RES" && ok "avatars (Gravatar) désactivés" || bad "avatars"
rm -f "$WORK/site/wp-content/mu-plugins/zz-verify.php"

echo "== Administration en français =="
FRS="$($WP eval 'echo yev_demo_french_status();' 2>/dev/null)"
case "$FRS" in
	complete) ok "pack français COMPLET (administration + éditeur)" ;;
	partial)  ok "pack français PARTIEL embarqué (.mo) — à compléter avec install-french.php, avec Internet" ;;
	*)        bad "aucun pack français" ;;
esac
INSTALL_OUT="$($WP eval-file "$WORK/site/wp-content/yev-demo/install-french.php" 2>&1)"
if [[ "$FRS" == "complete" ]] || grep -q "COMPLÈTE\|PARTIELLE" <<<"$INSTALL_OUT"; then ok "install-french.php : message clair ($(tail -1 <<<"$INSTALL_OUT" | cut -c1-80))"; else bad "install-french.php : $INSTALL_OUT"; fi
LOGIN="$(get /wp-login.php)"
grep -qi 'lang="fr-FR"' <<<"$LOGIN" && ok "page de connexion en français" || bad "connexion non française"
grep -q 'Mot de passe' <<<"$LOGIN" && ok "« Mot de passe » (libellé français)" || bad "libellé"

echo "== Réinitialisation (wp yev-demo reset) =="
$WP post create --post_type=page --post_status=publish --post_title='Page ajoutée pendant la démo' >/dev/null 2>&1
HID="$($WP post list --post_type=page --name=accueil --field=ID 2>/dev/null)"
$WP post update "$HID" --post_content='<p>TEXTE MODIFIÉ PENDANT LA DÉMO</p>' >/dev/null 2>&1
$WP yev-demo reset --yes >/dev/null 2>&1 && ok "commande de réinitialisation exécutée" || bad "réinitialisation en échec"
grep -q 'TEXTE MODIFIÉ' <<<"$(get /)" && bad "texte modifié toujours présent" || ok "accueil restauré"
[[ "$($WP post list --post_type=page --post_status=any --format=count 2>/dev/null)" == "9" ]] && ok "9 pages après reset (page ajoutée supprimée)" || bad "pages après reset"
[[ "$($WP post list --post_type=yev_cours --post_status=any --format=count 2>/dev/null)" == "5" ]] && ok "5 cours après reset" || bad "cours après reset"
AFTER2="$(get /les-cours/)"
grep -q '18h30' <<<"$AFTER2" && ! grep -q 'Yoga du dimanche' <<<"$AFTER2" && ok "planning d'origine restauré" || bad "planning non restauré"
$WP user get demo-admin >/dev/null 2>&1 && ok "compte demo-admin conservé" || bad "demo-admin supprimé par le reset"

if [[ "${RUN_UI:-0}" == "1" ]]; then
	echo "== Scénarios de démonstration dans l'administration (Playwright) =="
	UI_PW="$(php -r 'echo bin2hex(random_bytes(10));')"   # mot de passe jetable de CE site de test uniquement
	$WP user update demo-admin --user_pass="$UI_PW" >/dev/null 2>&1
	if YEV_SHOTS="$WORK/shots" node "$YEV_LOCALWP/tests/admin-scenarios.mjs" "$BASE" demo-admin "$UI_PW" "$YEV_LOCALWP/demo-photos"; then
		ok "scénarios de démonstration (voir détails ci-dessus)"
	else
		bad "scénarios de démonstration"
	fi
	# Les scénarios se terminent par une réinitialisation : contenu d'origine, donc le bon moment pour la parité.
	echo "== Parité éditeur / site public + validité des blocs =="
	export PLAYWRIGHT_MODULE="${PLAYWRIGHT_MODULE:-playwright}"
	if node "$YEV_ROOT/tools/qa/validate-blocks.mjs" "$BASE" demo-admin "$UI_PW" >"$WORK/blocks.log" 2>&1; then ok "aucun bloc invalide ni réparé en silence ($(head -1 "$WORK/blocks.log"))"; else bad "blocs : $(tail -3 "$WORK/blocks.log")"; fi
	if PARITY_PAGES=accueil,le-yoga,les-cours,association,infos-pratiques,contact PARITY_WIDTHS=1440,1000 node "$YEV_ROOT/tools/qa/editor-parity.mjs" "$BASE" demo-admin "$UI_PW" "$WORK/parity" >"$WORK/parity.log" 2>&1; then ok "parité éditeur / site : 6 pages × 2 largeurs"; else bad "parité : $(grep -E '✘|·' "$WORK/parity.log" | head -6)"; fi
fi

echo
echo "Résultat : $PASS réussis, $FAIL échoués"
[[ $FAIL -eq 0 ]]
