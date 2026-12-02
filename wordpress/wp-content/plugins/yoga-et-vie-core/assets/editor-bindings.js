/**
 * Éditeur de blocs uniquement (aucun JavaScript côté visiteur).
 *
 * Donne à la source de liaison « yoga-et-vie/field » son équivalent dans
 * l'éditeur : au lieu du libellé générique « Fiche Yoga et Vie », les blocs
 * liés affichent le jour, l'horaire, le niveau, le lieu ou la date de
 * l'événement réels — comme sur le site. Ces valeurs se modifient dans
 * l'encadré « Informations pratiques » de la fiche, pas dans la page.
 *
 * ⚠️ Doit rester synchronisé avec yev_course_value() (includes/block-bindings.php).
 */
( function ( wp ) {
	if ( ! wp || ! wp.blocks || ! wp.blocks.registerBlockBindingsSource ) {
		return;
	}

	var DAYS = {
		lundi: 'Lundi',
		mardi: 'Mardi',
		mercredi: 'Mercredi',
		jeudi: 'Jeudi',
		vendredi: 'Vendredi',
		samedi: 'Samedi',
		dimanche: 'Dimanche',
	};

	/** "18:30" → "18h30", "09:00" → "9h". */
	function formatTime( time ) {
		var m = /^(\d{2}):(\d{2})$/.exec( time || '' );
		if ( ! m ) {
			return '';
		}
		return String( parseInt( m[ 1 ], 10 ) ) + ( m[ 2 ] === '00' ? 'h' : 'h' + m[ 2 ] );
	}

	function eventDate( date ) {
		if ( ! date || ! /^\d{4}-\d{2}-\d{2}$/.test( date ) ) {
			return '';
		}
		var text = wp.date.dateI18n( 'l j F Y', new Date( date + 'T12:00:00' ) );
		return text.charAt( 0 ).toUpperCase() + text.slice( 1 );
	}

	function join( a, b ) {
		return ( a + ( a && b ? ' · ' : '' ) + b ).trim();
	}

	/** Same keys, formats and French fallbacks as the PHP side. */
	function value( key, meta, isEvent ) {
		var day = DAYS[ meta.yev_day ] || '';
		var start = formatTime( meta.yev_start );
		var end = formatTime( meta.yev_end );
		var time = start && end ? start + ' – ' + end : start;
		var date = eventDate( meta.yev_event_date );

		switch ( key ) {
			case 'day':
				return day || 'Jour à confirmer';
			case 'time':
				return time || 'Horaire à confirmer';
			case 'when':
				return join( day, time ) || ( day ? day + ' · horaire à confirmer' : 'Jour et horaire à confirmer' );
			case 'level':
				return meta.yev_level || 'Public à préciser';
			case 'teacher':
				return meta.yev_teacher || 'Enseignant·e à confirmer';
			case 'place':
				return meta.yev_place || 'Lieu à confirmer';
			case 'info':
				return meta.yev_info || '';
			case 'event_when':
				// Sur le site, le badge n'apparaît que pour un événement.
				return isEvent ? join( date, meta.yev_event_time || '' ) || 'Date à confirmer' : '';
			case 'event_place':
				return meta.yev_event_place || 'Lieu à confirmer';
			case 'event_cta_label':
				return meta.yev_event_cta_label || 'En savoir plus';
			case 'event_cta_url':
				return meta.yev_event_cta_url || '';
			default:
				return '';
		}
	}

	wp.blocks.registerBlockBindingsSource( {
		name: 'yoga-et-vie/field',
		label: 'Fiche Yoga et Vie',
		usesContext: [ 'postId', 'postType' ],
		getValues: function ( args ) {
			var select = args.select;
			var bindings = args.bindings;
			var context = args.context || {};
			var record = context.postId && context.postType
				? select( 'core' ).getEditedEntityRecord( 'postType', context.postType, context.postId )
				: null;
			var meta = ( record && record.meta ) || {};

			var isEvent = [ 'yev_event_date', 'yev_event_time', 'yev_event_place', 'yev_event_cta_label', 'yev_event_cta_url' ].some( function ( k ) {
				return !! meta[ k ];
			} );
			if ( ! isEvent && record && record.categories ) {
				var cats = select( 'core' ).getEntityRecords( 'taxonomy', 'category', { slug: 'evenements', per_page: 1 } );
				isEvent = !! ( cats && cats[ 0 ] && record.categories.indexOf( cats[ 0 ].id ) !== -1 );
			}

			var values = {};
			Object.keys( bindings ).forEach( function ( attribute ) {
				var key = bindings[ attribute ].args && bindings[ attribute ].args.key;
				values[ attribute ] = value( key, meta, isEvent );
			} );
			return values;
		},
		// Ces valeurs se changent dans l'encadré « Informations pratiques » de la fiche.
		canUserEditValue: function () {
			return false;
		},
	} );
} )( window.wp );
