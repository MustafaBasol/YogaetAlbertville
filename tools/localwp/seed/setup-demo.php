<?php
/**
 * Installe la démonstration complète sur un WordPress vide (WP-CLI).
 *
 * Commande : wp eval-file wp-content/yev-demo/setup-demo.php
 *
 * Variables d'environnement facultatives (aucune n'est nécessaire) :
 *   YEV_DEMO_ADMIN_LOGIN     identifiant de l'administrateur de démo (défaut : demo-admin)
 *   YEV_DEMO_ADMIN_PASSWORD  mot de passe à utiliser s'il faut créer le compte
 *   YEV_DEMO_PASSWORD_MODE   « discard » : mot de passe aléatoire jamais affiché ni enregistré
 *                            (utilisé pour fabriquer le paquet d'import ; voir docs)
 *
 * Aucun mot de passe n'est écrit dans ce dépôt. Si le compte existe déjà (créé
 * par vous dans l'assistant de LocalWP), son mot de passe n'est PAS modifié.
 *
 * @package YogaEtVieDemo
 */

if ( ! defined( 'WP_CLI' ) || ! WP_CLI ) {
	exit( "Ce script s'exécute uniquement avec WP-CLI.\n" );
}

require_once __DIR__ . '/demo-lib.php';

// Aucun e-mail réel pendant l'installation non plus.
add_filter( 'pre_wp_mail', '__return_false', 1 );

// 1. Thème et extension. Les compositions du thème ne sont enregistrées qu'au
// démarrage de WordPress : si le thème vient d'être activé, on relance ce
// script dans un nouveau processus.
require_once ABSPATH . 'wp-admin/includes/plugin.php';
if ( 'yoga-et-vie' !== get_stylesheet() || ! is_plugin_active( 'yoga-et-vie-core/yoga-et-vie-core.php' ) ) {
	switch_theme( 'yoga-et-vie' );
	$activated = activate_plugin( 'yoga-et-vie-core/yoga-et-vie-core.php' );
	if ( is_wp_error( $activated ) ) {
		WP_CLI::error( $activated->get_error_message() );
	}
	WP_CLI::runcommand(
		'eval-file ' . escapeshellarg( __FILE__ ),
		array(
			'launch'     => true,
			'exit_error' => true,
		)
	);
	return;
}

// 2. Langue : pack français complet (Internet requis, une seule fois).
$french = yev_demo_install_french();
if ( 'complete' !== $french ) {
	WP_CLI::warning( 'Traduction française ' . ( 'partial' === $french ? 'PARTIELLE (pack embarqué)' : 'ABSENTE' ) . ' : connectez-vous à Internet puis lancez  wp eval-file wp-content/yev-demo/install-french.php  pour obtenir l’administration entièrement en français.' );
}

// 3. Administrateur de démonstration.
$login = getenv( 'YEV_DEMO_ADMIN_LOGIN' );
$login = $login ? $login : 'demo-admin';
$user  = get_user_by( 'login', $login );
if ( ! $user ) {
	$mode     = getenv( 'YEV_DEMO_PASSWORD_MODE' );
	$password = getenv( 'YEV_DEMO_ADMIN_PASSWORD' );
	$password = $password ? $password : wp_generate_password( 20, false );
	$user_id  = wp_insert_user(
		array(
			'user_login'   => $login,
			'user_pass'    => $password,
			'user_email'   => 'demo-admin@example.test',
			'display_name' => 'Administrateur démo',
			'first_name'   => 'Administrateur',
			'last_name'    => 'démo',
			'role'         => 'administrator',
			'locale'       => 'fr_FR',
		)
	);
	if ( is_wp_error( $user_id ) ) {
		WP_CLI::error( $user_id->get_error_message() );
	}
	$user = get_user_by( 'id', $user_id );
	if ( 'discard' === $mode ) {
		WP_CLI::log( "Compte « $login » créé avec un mot de passe aléatoire non conservé (définissez le vôtre : wp user update $login --user_pass=…)." );
	} elseif ( getenv( 'YEV_DEMO_ADMIN_PASSWORD' ) ) {
		WP_CLI::log( "Compte « $login » créé avec le mot de passe fourni." );
	} else {
		WP_CLI::log( "Compte « $login » créé. Mot de passe généré (notez-le, il ne sera plus affiché) : $password" );
	}
} else {
	if ( ! in_array( 'administrator', (array) $user->roles, true ) ) {
		$user->set_role( 'administrator' );
	}
	update_user_meta( $user->ID, 'locale', 'fr_FR' );
	WP_CLI::log( "Compte « $login » déjà présent : mot de passe inchangé." );
}
wp_set_current_user( $user->ID );

// 4. Contenu, planning d'exemple, réglages.
yev_demo_seed();

WP_CLI::success( 'Démonstration installée. Administrateur : ' . $login . ' — site : ' . home_url( '/' ) );
