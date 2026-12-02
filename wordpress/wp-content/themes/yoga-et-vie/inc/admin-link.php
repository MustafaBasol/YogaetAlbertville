<?php
/**
 * Discreet "Espace administration" link in the footer's bottom bar.
 *
 * The link is added when the footer is rendered (not stored in the footer
 * template part), so it:
 *  - always uses admin_url() — correct on any address or sub-folder install;
 *  - appears whether the footer comes from the theme file or has been
 *    customised in the Site Editor, without touching the database or any
 *    existing content;
 *  - can be recognised and removed from the static client preview (the
 *    export script strips every element with the class "yev-admin-link":
 *    a static export has no WordPress behind it).
 *
 * @package YogaEtVie
 */

defined( 'ABSPATH' ) || exit;

/**
 * Markup of the link: a small decorative lock (inline SVG, nothing loaded
 * from elsewhere) and the visible text. Opens in the same tab.
 *
 * @return string
 */
function yev_admin_link_html(): string {
	$icon = '<svg class="yev-admin-link__icon" xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="4" y="11" width="16" height="10" rx="2"></rect><path d="M8 11V7a4 4 0 0 1 8 0v4"></path></svg>';

	return sprintf(
		'<p class="yev-admin-link"><a href="%s" rel="nofollow">%s<span>%s</span></a></p>',
		esc_url( admin_url() ),
		$icon, // Static, trusted markup (see above).
		esc_html__( 'Espace administration', 'yoga-et-vie' )
	);
}

/**
 * Inserts the link at the end of the footer's bottom bar (".yev-footer-bottom").
 *
 * @param string               $content Rendered template part.
 * @param array<string, mixed> $block   Parsed block.
 * @return string
 */
function yev_footer_admin_link( string $content, array $block ): string {
	if ( 'footer' !== ( $block['attrs']['slug'] ?? '' ) || str_contains( $content, 'yev-admin-link' ) ) {
		return $content;
	}

	// Opening tag of the bottom bar; if an editor removed it, add nothing.
	if ( ! preg_match( '/<div\b[^>]*\bclass="[^"]*\byev-footer-bottom\b[^"]*"[^>]*>/', $content, $open, PREG_OFFSET_CAPTURE ) ) {
		return $content;
	}
	$start = $open[0][1] + strlen( $open[0][0] );

	// Its matching closing tag: count nested <div> up to depth 0.
	if ( ! preg_match_all( '#<(/?)div\b[^>]*>#', substr( $content, $start ), $tags, PREG_OFFSET_CAPTURE | PREG_SET_ORDER ) ) {
		return $content;
	}
	$depth = 1;
	foreach ( $tags as $tag ) {
		$depth += '' === $tag[1][0] ? 1 : -1;
		if ( 0 === $depth ) {
			return substr_replace( $content, yev_admin_link_html(), $start + $tag[0][1], 0 );
		}
	}

	return $content;
}
add_filter( 'render_block_core/template-part', 'yev_footer_admin_link', 10, 2 );
