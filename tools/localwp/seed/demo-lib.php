<?php
/**
 * Bibliothèque de la démonstration locale (LocalWP) : installation, contenu
 * additionnel et réinitialisation. Chargée par setup-demo.php (WP-CLI) et par
 * le mu-plugin yev-demo-support.php (bouton « Outils › Démo : réinitialiser »).
 *
 * Fichiers voisins attendus (copiés à côté par le script de construction) :
 *   seed-demo-content.php   ← tools/seed-demo-content.php (identique, non modifié)
 *   demo-content/images/    ← tools/demo-content/images/
 *   demo-extras.php         ← horaires d'exemple, dates d'événements
 *
 * Rien ici n'est du contenu final : les horaires et dates sont FICTIFS.
 *
 * @package YogaEtVieDemo
 */

defined( 'ABSPATH' ) || exit;

// Minimal WP-CLI stand-in so the (unchanged) CLI seeder also runs from the admin "reset" button.
if ( ! class_exists( 'WP_CLI' ) ) {
	require_once __DIR__ . '/wp-cli-stub.php';
}

/**
 * State of the French translation on disk.
 *
 * "complete" = the full pack from wordpress.org (.po + JavaScript .json files,
 * i.e. the block editor is French too); "partial" = only .mo files (a bundled
 * fallback: admin pages are mostly French, the block editor stays English);
 * "none" = no French at all.
 *
 * @return string complete|partial|none
 */
function yev_demo_french_status(): string {
	$dir = WP_LANG_DIR;
	if ( is_file( $dir . '/fr_FR.po' ) && glob( $dir . '/fr_FR-*.json' ) ) {
		return 'complete';
	}
	return is_file( $dir . '/fr_FR.mo' ) ? 'partial' : 'none';
}

/**
 * Downloads the complete French pack (needs Internet) and selects French.
 *
 * @return string Status after the attempt, see yev_demo_french_status().
 */
function yev_demo_install_french(): string {
	if ( 'complete' !== yev_demo_french_status() ) {
		require_once ABSPATH . 'wp-admin/includes/file.php';
		require_once ABSPATH . 'wp-admin/includes/translation-install.php';
		wp_download_language_pack( 'fr_FR' );
	}
	if ( 'none' !== yev_demo_french_status() ) {
		update_option( 'WPLANG', 'fr_FR' );
	}
	return yev_demo_french_status();
}

/**
 * Deletes everything an editor can create or change during a demonstration.
 * Users are kept.
 */
function yev_demo_wipe(): void {
	$types = array( 'page', 'post', 'yev_cours', 'attachment', 'wp_navigation', 'wp_template', 'wp_template_part', 'wp_global_styles', 'wp_block', 'nav_menu_item' );
	foreach ( $types as $type ) {
		$ids = get_posts(
			array(
				'post_type'      => $type,
				'post_status'    => 'any',
				'posts_per_page' => -1,
				'fields'         => 'ids',
				'no_found_rows'  => true,
			)
		);
		foreach ( $ids as $id ) {
			'attachment' === $type ? wp_delete_attachment( (int) $id, true ) : wp_delete_post( (int) $id, true );
		}
	}

	// Editors' own categories and tags (the default category is kept by WordPress).
	foreach ( array( 'category', 'post_tag' ) as $taxonomy ) {
		$terms = get_terms(
			array(
				'taxonomy'   => $taxonomy,
				'hide_empty' => false,
				'fields'     => 'ids',
			)
		);
		foreach ( is_wp_error( $terms ) ? array() : $terms as $term_id ) {
			wp_delete_term( (int) $term_id, $taxonomy ); // Fails silently for the default category.
		}
	}

	delete_option( 'yev_settings' );
	delete_option( 'theme_mods_yoga-et-vie' );
	delete_option( 'site_icon' );
}

/**
 * Site-wide settings of the demonstration (French, Paris, no tracking).
 */
function yev_demo_apply_settings(): void {
	update_option( 'timezone_string', 'Europe/Paris' );
	update_option( 'gmt_offset', '' );
	update_option( 'date_format', 'j F Y' );
	update_option( 'time_format', 'G\hi' );
	update_option( 'start_of_week', 1 );
	update_option( 'blogname', 'Yoga et Vie Albertville' );
	update_option( 'blogdescription', 'Association de yoga à Albertville' );
	update_option( 'admin_email', 'demo@example.test' ); // Reserved ".test" domain: never deliverable.
	update_option( 'blog_public', 0 );               // Ask search engines not to index.
	update_option( 'show_avatars', 0 );              // No Gravatar request.
	update_option( 'users_can_register', 0 );
	update_option( 'default_comment_status', 'closed' );
	update_option( 'default_ping_status', 'closed' );
	update_option( 'permalink_structure', '/%postname%/' );
	update_option( 'yev_demo_mode', 1 );

	$settings                    = (array) get_option( 'yev_settings', array() );
	$settings['demo_notice']     = true;   // "Site en préparation" banner.
	$settings['contact_enabled'] = false;  // Contact form stays in demonstration mode.
	$settings['contact_email']   = '';
	update_option( 'yev_settings', $settings );
}

/**
 * Makes stored page content independent of the local domain: absolute links to
 * the site itself become root-relative (/wp-content/…), so a change of local
 * address cannot break the pictures inside pages. (WordPress' own settings —
 * logo, theme and upload URLs — still follow the site address stored in the
 * database; see docs/windows-localwp-setup.md if the address ever differs.)
 */
function yev_demo_relativize_urls(): void {
	global $wpdb;
	$home = untrailingslashit( (string) get_option( 'home' ) );

	$parts = wp_parse_url( $home );
	if ( empty( $parts['host'] ) ) {
		return;
	}
	$authority = $parts['host'] . ( isset( $parts['port'] ) ? ':' . $parts['port'] : '' );
	foreach ( array( 'http://', 'https://' ) as $scheme ) {
		$needle = $scheme . $authority;
		// phpcs:ignore WordPress.DB.DirectDatabaseQuery
		$wpdb->query( $wpdb->prepare( "UPDATE {$wpdb->posts} SET post_content = REPLACE(post_content, %s, '') WHERE post_content LIKE %s", $needle, '%' . $wpdb->esc_like( $needle ) . '%' ) );
	}
	clean_post_cache( 0 );
}

/**
 * Runs the base seeder (unchanged CLI script), then the demo extras.
 */
function yev_demo_seed(): void {
	if ( ! defined( 'WP_CLI' ) ) {
		define( 'WP_CLI', true ); // phpcs:ignore WordPress.NamingConventions.PrefixAllGlobals -- The base seeder refuses to run without it.
	}
	require_once ABSPATH . 'wp-admin/includes/image.php';
	require_once ABSPATH . 'wp-admin/includes/file.php';
	require_once ABSPATH . 'wp-admin/includes/media.php';

	// phpcs:ignore WordPress.PHP.NoSilencedErrors, WordPress.PHP.DevelopmentFunctions
	require_once __DIR__ . '/seed-demo-content.php';
	require_once __DIR__ . '/demo-extras.php';
	yev_demo_extras();
	yev_demo_apply_settings();
	yev_demo_relativize_urls();
	flush_rewrite_rules( false );
}

/**
 * Restores the original demonstration content.
 */
function yev_demo_reset(): void {
	if ( function_exists( 'wp_raise_memory_limit' ) ) {
		wp_raise_memory_limit( 'image' );
	}
	yev_demo_wipe();
	yev_demo_seed();
}
