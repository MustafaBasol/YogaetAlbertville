<?php
/**
 * Met à niveau le contenu DÉJÀ enregistré en base (pages, articles, cours,
 * modèles personnalisés) pour qu'il corresponde au balisage actuel du thème.
 *
 * Pourquoi : certaines compositions étaient enregistrées avec un balisage que
 * l'éditeur de blocs jugeait périmé. Il le « réparait » alors en silence en
 * ouvrant la page (cartes d'événements/de cours empilées, images énormes) et
 * enregistrait cette version dégradée. Les compositions corrigées ne corrigent
 * pas les pages déjà créées : ce script s'en charge, sans rien réimporter.
 *
 * Usage (depuis le dossier de WordPress, thème et extension à jour ; dans LocalWP :
 * « wp eval-file wp-content/yev-demo/fix-stored-content.php [apply] ») :
 *   wp eval-file tools/fix-stored-content.php          → simulation, ne modifie rien
 *   wp eval-file tools/fix-stored-content.php apply     → applique les corrections
 *
 * Sûr et répétable : seuls les blocs concernés sont modifiés, le reste de la page
 * (vos textes, images, réglages) est conservé tel quel ; chaque page modifiée
 * garde son ancienne version dans l'historique des révisions.
 *
 * @package YogaEtVie
 */

if ( ! defined( 'WP_CLI' ) || ! WP_CLI ) {
	exit( "Ce script s'exécute uniquement avec WP-CLI.\n" );
}

/**
 * Query Loop: the inline "margin-top" on its wrapper becomes a CSS class.
 *
 * @param string $content Block markup.
 * @return string
 */
function yev_fix_query_margin( string $content ): string {
	return (string) preg_replace_callback(
		'/<!-- wp:query (\{.*?\}) -->(\s*)<div class="(wp-block-query[^"]*)" style="margin-top:var\(--wp--preset--spacing--(50|60)\)"/s',
		static function ( array $m ): string {
			$attrs = json_decode( $m[1], true );
			if ( ! is_array( $attrs ) ) {
				return $m[0];
			}
			$size = $m[4];
			unset( $attrs['style']['spacing']['margin']['top'] );
			if ( empty( $attrs['style']['spacing']['margin'] ) ) {
				unset( $attrs['style']['spacing']['margin'] );
			}
			if ( empty( $attrs['style']['spacing'] ) ) {
				unset( $attrs['style']['spacing'] );
			}
			if ( empty( $attrs['style'] ) ) {
				unset( $attrs['style'] );
			}
			$class              = 'yev-mt-' . $size;
			$attrs['className'] = trim( ( $attrs['className'] ?? '' ) . ' ' . $class );

			return '<!-- wp:query ' . serialize_block_attributes( $attrs ) . ' -->' . $m[2] . '<div class="' . $m[3] . ' ' . $class . '"';
		},
		$content
	);
}

/**
 * Contact form: the "[yev_contact_form]" shortcode block becomes the
 * "Formulaire de contact" block (same form, real preview in the editor).
 *
 * @param string $content Block markup.
 * @return string
 */
function yev_fix_contact_form_block( string $content ): string {
	return (string) preg_replace(
		'/<!-- wp:shortcode -->\s*\[yev_contact_form\]\s*<!-- \/wp:shortcode -->/',
		'<!-- wp:yoga-et-vie/contact-form /-->',
		$content
	);
}

/**
 * Every fix to apply, in order. Each takes and returns block markup.
 *
 * @return array<string, callable>
 */
function yev_stored_content_fixes(): array {
	return array(
		'Boucle de requête : espacement par classe (cartes en grille dans l’éditeur)' => 'yev_fix_query_margin',
		'Formulaire de contact : bloc dédié (aperçu réel dans l’éditeur)' => 'yev_fix_contact_form_block',
	);
}

$apply   = in_array( 'apply', $args, true );
$changed = 0;

kses_remove_filters(); // Block markup must be stored verbatim.

$ids = get_posts(
	array(
		'post_type'      => array( 'page', 'post', 'yev_cours', 'wp_template', 'wp_template_part', 'wp_block' ),
		'post_status'    => 'any',
		'posts_per_page' => -1,
		'fields'         => 'ids',
		'no_found_rows'  => true,
	)
);

foreach ( $ids as $post_id ) {
	$original = (string) get_post_field( 'post_content', $post_id );
	$content  = $original;
	$applied  = array();
	foreach ( yev_stored_content_fixes() as $label => $fix ) {
		$next = $fix( $content );
		if ( $next !== $content ) {
			$applied[] = $label;
			$content   = $next;
		}
	}
	if ( ! $applied ) {
		continue;
	}
	++$changed;
	WP_CLI::log( sprintf( '%s %s « %s » (#%d)', $apply ? 'Corrigé :' : 'À corriger :', get_post_type( $post_id ), get_the_title( $post_id ), $post_id ) );
	foreach ( $applied as $label ) {
		WP_CLI::log( '   · ' . $label );
	}
	if ( $apply ) {
		$result = wp_update_post(
			wp_slash(
				array(
					'ID'           => $post_id,
					'post_content' => $content,
				)
			),
			true
		);
		if ( is_wp_error( $result ) ) {
			WP_CLI::warning( $result->get_error_message() );
		}
	}
}

if ( ! $changed ) {
	WP_CLI::success( 'Rien à corriger : le contenu enregistré est déjà à jour.' );
} elseif ( $apply ) {
	WP_CLI::success( "$changed contenu(s) mis à jour. Anciennes versions disponibles dans les révisions." );
} else {
	WP_CLI::warning( "$changed contenu(s) à corriger. Relancez avec « apply » pour les mettre à jour." );
}
