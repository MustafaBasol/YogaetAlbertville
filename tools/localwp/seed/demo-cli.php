<?php
/**
 * Commande WP-CLI « wp yev-demo reset » (chargée par le mu-plugin).
 *
 * @package YogaEtVieDemo
 */

defined( 'ABSPATH' ) || exit;

/**
 * Commandes de la démonstration Yoga et Vie.
 */
class YEV_Demo_CLI {
	/**
	 * Restaure le contenu de démonstration d'origine.
	 *
	 * ## OPTIONS
	 *
	 * [--yes]
	 * : Ne pas demander de confirmation.
	 *
	 * @param array<int, string>   $args  Arguments.
	 * @param array<string, mixed> $assoc Options.
	 */
	public function reset( $args, $assoc ) {
		WP_CLI::confirm( 'Toutes les modifications faites pendant la démonstration vont être effacées. Continuer ?', $assoc );
		yev_demo_reset();
		WP_CLI::success( 'Démonstration réinitialisée.' );
	}
}

WP_CLI::add_command( 'yev-demo', 'YEV_Demo_CLI' );
