<?php
/**
 * Installe (ou complète) la traduction française de WordPress.
 *
 * À lancer UNE FOIS, avec Internet, depuis le « Site Shell » de LocalWP :
 * wp eval-file wp-content/yev-demo/install-french.php
 *
 * Après cela, la démonstration fonctionne entièrement hors ligne.
 *
 * @package YogaEtVieDemo
 */

if ( ! defined( 'WP_CLI' ) || ! WP_CLI ) {
	exit( "Ce script s'exécute uniquement avec WP-CLI.\n" );
}

require_once __DIR__ . '/demo-lib.php';

$status = yev_demo_install_french();
foreach ( get_users( array( 'role' => 'administrator' ) ) as $admin ) {
	update_user_meta( $admin->ID, 'locale', 'fr_FR' );
}

if ( 'complete' === $status ) {
	WP_CLI::success( 'Traduction française COMPLÈTE installée (administration et éditeur). Plus besoin d’Internet.' );
} elseif ( 'partial' === $status ) {
	WP_CLI::error( 'Traduction PARTIELLE seulement : le téléchargement depuis wordpress.org a échoué. Vérifiez votre connexion Internet puis relancez cette commande.' );
} else {
	WP_CLI::error( 'Aucune traduction française trouvée et téléchargement impossible : vérifiez votre connexion Internet.' );
}
