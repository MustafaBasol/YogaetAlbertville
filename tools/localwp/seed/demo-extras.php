<?php
/**
 * Compléments de la démonstration locale, appliqués APRÈS le contenu de base
 * (tools/seed-demo-content.php) :
 *
 *  - un planning d'exemple (jour + horaires) pour que « Les cours » et la page
 *    d'accueil montrent un vrai planning hebdomadaire ;
 *  - des dates d'exemple pour les trois événements.
 *
 * ⚠️ Tout est FICTIF : ce ne sont pas les horaires de l'association. Le contenu
 * du dépôt (aperçu Vercel, seed de base) laisse volontairement « à confirmer ».
 * Ces valeurs n'existent que dans la démonstration locale.
 *
 * @package YogaEtVieDemo
 */

defined( 'ABSPATH' ) || exit;

/**
 * Applies the example schedule and event dates.
 */
function yev_demo_extras(): void {
	// slug => [ jour, début, fin ].
	$schedule = array(
		'yoga-pour-tous'          => array( 'lundi', '18:30', '19:45' ),
		'yoga-doux'               => array( 'mardi', '09:30', '10:45' ),
		'yoga-debutants'          => array( 'mercredi', '18:00', '19:15' ),
		'respiration-relaxation'  => array( 'jeudi', '12:15', '13:15' ),
		'yoga-pratique-reguliere' => array( 'vendredi', '18:30', '19:45' ),
	);

	foreach ( $schedule as $slug => list( $day, $start, $end ) ) {
		$course = get_page_by_path( $slug, OBJECT, 'yev_cours' );
		if ( ! $course ) {
			continue;
		}
		update_post_meta( $course->ID, 'yev_day', $day );
		update_post_meta( $course->ID, 'yev_start', $start );
		update_post_meta( $course->ID, 'yev_end', $end );
	}

	// slug => [ jours à partir d'aujourd'hui, horaire, lieu ].
	$events = array(
		'stage-respirer-sancrer'         => array( 17, '14h – 17h', 'Albertville (salle à confirmer)' ),
		'atelier-decouverte-respiration' => array( 31, '18h30 – 20h', 'Albertville (salle à confirmer)' ),
		'assemblee-generale'             => array( 60, '19h', 'Albertville (salle à confirmer)' ),
	);

	foreach ( $events as $slug => list( $days, $time, $place ) ) {
		$event = get_page_by_path( $slug, OBJECT, 'post' );
		if ( ! $event ) {
			continue;
		}
		update_post_meta( $event->ID, 'yev_event_date', wp_date( 'Y-m-d', strtotime( '+' . $days . ' days' ) ) );
		update_post_meta( $event->ID, 'yev_event_time', $time );
		update_post_meta( $event->ID, 'yev_event_place', $place );
	}
}
