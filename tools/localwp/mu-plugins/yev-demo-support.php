<?php
/**
 * Plugin Name: Yoga et Vie — support de démonstration locale
 * Description: Mu-plugin réservé à la démonstration hors ligne (LocalWP) : bloque toute requête réseau externe, désactive l'envoi d'e-mails, les avatars et les services distants de l'éditeur, et ajoute « Outils › Démo : réinitialiser ». Inactif tant que l'option « yev_demo_mode » n'est pas activée.
 * Version:     0.1.0
 * Author:      Yoga et Vie Albertville
 * License:     GPL-2.0-or-later
 *
 * NE PAS INSTALLER SUR UN SITE EN LIGNE : ce fichier ne sert qu'à la démonstration locale.
 * Il n'est volontairement pas dans le dossier de l'extension « yoga-et-vie-core ».
 *
 * @package YogaEtVieDemo
 */

defined( 'ABSPATH' ) || exit;

/**
 * Hosts on which demo mode may run. A live host never matches, which makes
 * the reset button and the URL rewriting impossible to trigger in production.
 *
 * @param string $host Host name, with or without port.
 * @return bool
 */
function yev_demo_is_local_host( string $host ): bool {
	$host = strtolower( preg_replace( '/:\d+$/', '', trim( $host, '[]' ) ) );
	if ( in_array( $host, array( 'localhost', '127.0.0.1', '::1' ), true ) ) {
		return true;
	}
	return (bool) preg_match( '/\.(local|test|localhost)$/', $host );
}

/**
 * Is the demo mode active ? (option set by tools/localwp/seed/setup-demo.php,
 * and only on a local host name.)
 *
 * @return bool
 */
function yev_demo_active(): bool {
	static $active = null;
	if ( null === $active ) {
		$host   = isset( $_SERVER['HTTP_HOST'] ) ? sanitize_text_field( wp_unslash( $_SERVER['HTTP_HOST'] ) ) : (string) wp_parse_url( (string) get_option( 'home' ), PHP_URL_HOST ); // phpcs:ignore WordPress.Security.ValidatedSanitizedInput.InputNotValidated
		$active = (bool) get_option( 'yev_demo_mode' ) && yev_demo_is_local_host( $host );
	}
	return $active;
}

// Command line (WP-CLI): only the reset command, nothing else is altered.
if ( defined( 'WP_CLI' ) && WP_CLI ) {
	require_once __DIR__ . '/../yev-demo/demo-lib.php';
	require_once __DIR__ . '/../yev-demo/demo-cli.php';
	return;
}

add_action(
	'plugins_loaded',
	static function () {
		if ( ! yev_demo_active() ) {
			return;
		}

		// --- 1. Aucun trafic réseau sortant (démo hors ligne, aucun traceur). ---
		add_filter(
			'pre_http_request',
			static function ( $pre, $args, $url ) {
				$host = (string) wp_parse_url( $url, PHP_URL_HOST );
				$home = (string) wp_parse_url( (string) get_option( 'home' ), PHP_URL_HOST );
				if ( '' !== $host && ( $host === $home || yev_demo_is_local_host( $host ) ) ) {
					return $pre; // The site itself (loopback) is allowed.
				}
				return new WP_Error( 'yev_demo_offline', 'Requête externe bloquée : démonstration hors ligne.' );
			},
			1,
			3
		);

		// --- 2. Aucun e-mail réel, quoi qu'il arrive. ---
		add_filter( 'pre_wp_mail', '__return_false', 1 );

		// --- 3. Pas de vérification de mises à jour (api.wordpress.org). ---
		foreach ( array( 'core', 'plugins', 'themes' ) as $kind ) {
			add_filter(
				'pre_site_transient_update_' . $kind,
				static function () {
					return (object) array(
						'last_checked'    => time(),
						'version_checked' => $GLOBALS['wp_version'] ?? '',
						'updates'         => array(),
					);
				}
			);
		}
		add_filter( 'auto_update_core', '__return_false' );
		add_filter( 'auto_update_plugin', '__return_false' );
		add_filter( 'auto_update_theme', '__return_false' );
		add_filter( 'automatic_updater_disabled', '__return_true' );

		// --- 4. Pas d'avatars (Gravatar), pas d'Openverse, pas de motifs distants. ---
		add_filter( 'pre_option_show_avatars', '__return_zero' );
		add_filter( 'should_load_remote_block_patterns', '__return_false' );
		add_filter(
			'block_editor_settings_all',
			static function ( $settings ) {
				$settings['enableOpenverseMediaCategory'] = false;
				return $settings;
			}
		);

		// --- 5. Éditeur : pas de guide de bienvenue (il charge une image sur s.w.org). ---
		add_action(
			'admin_enqueue_scripts',
			static function () {
				// Après les valeurs par défaut propres à chaque éditeur (elles remettent le guide à « vrai »).
				$off = static function ( string $scope, array $keys ): string {
					$code = '';
					foreach ( $keys as $key ) {
						$code .= sprintf( 'wp.data.dispatch("core/preferences").set("%s","%s",false);', $scope, $key );
					}
					return $code;
				};
				$js  = array(
					'wp-edit-post' => $off( 'core/edit-post', array( 'welcomeGuide', 'welcomeGuideTemplate' ) ),
					'wp-edit-site' => $off( 'core/edit-site', array( 'welcomeGuide', 'welcomeGuideStyles', 'welcomeGuidePage', 'welcomeGuideTemplate' ) ),
				);
				foreach ( $js as $handle => $code ) {
					wp_add_inline_script( $handle, $code );
				}
			},
			20
		);
	},
	0
);

// --- Tableau de bord : on retire ce qui appelle Internet, on ajoute des raccourcis. ---
add_action(
	'wp_dashboard_setup',
	static function () {
		if ( ! yev_demo_active() ) {
			return;
		}
		foreach ( array( 'dashboard_primary', 'dashboard_site_health', 'dashboard_php_nag', 'dashboard_browser_nag' ) as $widget ) {
			remove_meta_box( $widget, 'dashboard', 'normal' );
			remove_meta_box( $widget, 'dashboard', 'side' );
		}
		remove_action( 'welcome_panel', 'wp_welcome_panel' );

		wp_add_dashboard_widget(
			'yev_demo_shortcuts',
			'Démonstration — raccourcis',
			static function () {
				$links = array(
					array( 'Modifier la page d’accueil', admin_url( 'edit.php?post_type=page' ) ),
					array( 'Ajouter un cours', admin_url( 'post-new.php?post_type=yev_cours' ) ),
					array( 'Modifier un cours (jour et horaire)', admin_url( 'edit.php?post_type=yev_cours' ) ),
					array( 'Créer un événement (article)', admin_url( 'post-new.php' ) ),
					array( 'Médiathèque (envoyer une photo)', admin_url( 'upload.php' ) ),
					array( 'Ajouter une page', admin_url( 'post-new.php?post_type=page' ) ),
					array( 'Voir le site public', home_url( '/' ) ),
					array( 'Réinitialiser la démonstration', admin_url( 'tools.php?page=yev-demo-reset' ) ),
				);
				echo '<ul style="margin:0;padding-left:1.2em;list-style:disc">';
				foreach ( $links as $link ) {
					printf( '<li style="margin:.35em 0"><a href="%s">%s</a></li>', esc_url( $link[1] ), esc_html( $link[0] ) );
				}
				echo '</ul>';
			}
		);
	}
);

// --- Outils › Démo : réinitialiser ---
add_action(
	'admin_menu',
	static function () {
		if ( ! yev_demo_active() ) {
			return;
		}
		add_management_page(
			'Démo : réinitialiser',
			'Démo : réinitialiser',
			'manage_options',
			'yev-demo-reset',
			static function () {
				echo '<div class="wrap"><h1>Démo : réinitialiser le site</h1>';
				// phpcs:ignore WordPress.Security.NonceVerification.Recommended
				if ( isset( $_GET['yev_reset_done'] ) ) {
					echo '<div class="notice notice-success"><p><strong>Le contenu de démonstration d’origine a été restauré.</strong></p></div>';
				}
				echo '<p>Cette action <strong>efface toutes les modifications</strong> faites pendant la démonstration (pages, cours, événements, photos envoyées, textes du pied de page…) et remet le contenu de départ. Les comptes administrateurs ne sont pas touchés.</p>';
				echo '<p>Elle peut durer une ou deux minutes. Ne fermez pas la page.</p>';
				echo '<form method="post" action="' . esc_url( admin_url( 'admin-post.php' ) ) . '">';
				echo '<input type="hidden" name="action" value="yev_demo_reset">';
				wp_nonce_field( 'yev_demo_reset' );
				echo '<p><label><input type="checkbox" name="yev_confirm" value="1" required> Oui, je veux restaurer le contenu d’origine.</label></p>';
				submit_button( 'Réinitialiser la démonstration', 'primary', 'submit', false );
				echo '</form></div>';
			}
		);
	}
);

add_action(
	'admin_post_yev_demo_reset',
	static function () {
		if ( ! yev_demo_active() || ! current_user_can( 'manage_options' ) ) {
			wp_die( 'Action non autorisée.', '', array( 'response' => 403 ) );
		}
		check_admin_referer( 'yev_demo_reset' );
		if ( empty( $_POST['yev_confirm'] ) ) {
			wp_safe_redirect( admin_url( 'tools.php?page=yev-demo-reset' ) );
			exit;
		}

		// phpcs:ignore Squiz.PHP.DiscouragedFunctions.Discouraged
		set_time_limit( 600 );
		require_once __DIR__ . '/../yev-demo/demo-lib.php';
		yev_demo_reset();

		wp_safe_redirect( admin_url( 'tools.php?page=yev-demo-reset&yev_reset_done=1' ) );
		exit;
	}
);
