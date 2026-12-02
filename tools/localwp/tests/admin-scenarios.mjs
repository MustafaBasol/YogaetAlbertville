/**
 * Rejoue, dans le VRAI panneau d'administration (navigateur Chromium piloté par
 * Playwright), les scénarios de la démonstration, puis vérifie le site public.
 *
 *   node tools/localwp/tests/admin-scenarios.mjs <baseUrl> <login> <motDePasse> <dossierPhotos>
 *
 * Utilisé par verify-import-package.sh (RUN_UI=1). Ne dépend pas de la langue de
 * l'éditeur (identifiants et API de l'éditeur, pas de libellés).
 */
import fs from 'node:fs';
import path from 'node:path';

import { createRequire } from 'node:module';

const { chromium } = createRequire( import.meta.url )( process.env.PLAYWRIGHT_MODULE || 'playwright' );

const base = process.argv[ 2 ].replace( /\/$/, '' );
const [ , , , user, pass, photosDir ] = process.argv;
const shots = process.env.YEV_SHOTS || '';
if ( shots ) {
	fs.mkdirSync( shots, { recursive: true } );
}

let failures = 0;
const ok = ( msg ) => console.log( `  ✔ ${ msg }` );
const bad = ( msg ) => {
	failures++;
	console.log( `  ✘ ${ msg }` );
};
const expect = ( cond, msg ) => ( cond ? ok( msg ) : bad( msg ) );

const browser = await chromium.launch();
const context = await browser.newContext( { viewport: { width: 1400, height: 900 }, locale: 'fr-FR' } );
const page = await context.newPage();
page.setDefaultTimeout( 60000 );
const errors = [];
page.on( 'pageerror', ( e ) => errors.push( String( e ) ) );
const external = new Set();
page.on( 'request', ( r ) => {
	const u = new URL( r.url() );
	if ( ! [ 'localhost', '127.0.0.1' ].includes( u.hostname ) && ! u.protocol.startsWith( 'data' ) && ! u.protocol.startsWith( 'blob' ) && ! u.protocol.startsWith( 'about' ) ) {
		external.add( r.url() );
	}
} );

const shot = async ( name ) => shots && page.screenshot( { path: path.join( shots, `${ name }.png` ), fullPage: false } );
const publicHtml = async ( p ) => ( await context.request.get( base + p ) ).text();

/** Opens a block-editor screen and waits until it is ready, welcome guide off. */
async function openEditor( url ) {
	await page.goto( base + url );
	await page.waitForFunction( () => window.wp?.data?.select( 'core/editor' )?.getCurrentPostId?.() !== undefined && window.wp.data.select( 'core/block-editor' ).getBlocks, null, { timeout: 90000 } );
	await page.evaluate( () => {
		const { dispatch } = window.wp.data;
		// Le guide de bienvenue est désactivé par le mu-plugin ; on ne ferme ici que le choix de composition.
		dispatch( 'core/preferences' ).set( 'core', 'enableChoosePatternModal', false );
	} );
	await page.waitForTimeout( 800 );
}

/** Saves through the editor, as the "Enregistrer / Mettre à jour / Publier" button does. */
async function save( status ) {
	await page.evaluate( async ( st ) => {
		const ed = window.wp.data.dispatch( 'core/editor' );
		if ( st ) {
			await ed.editPost( { status: st } );
		}
		await ed.savePost();
	}, status );
	await page.waitForFunction( () => ! window.wp.data.select( 'core/editor' ).isSavingPost() && window.wp.data.select( 'core/editor' ).didPostSaveRequestSucceed() , null, { timeout: 60000 } );
}

// ---------------------------------------------------------------------------
console.log( '-- Connexion --' );
await page.goto( base + '/wp-login.php' );
await page.fill( '#user_login', user );
await page.fill( '#user_pass', pass );
await Promise.all( [ page.waitForNavigation(), page.click( '#wp-submit' ) ] );
expect( page.url().includes( '/wp-admin' ), 'connexion à /wp-admin avec le compte de démonstration' );
expect( ( await page.getAttribute( 'html', 'lang' ) ) === 'fr-FR', 'administration en français (<html lang="fr-FR">)' );
const menu = await page.locator( '#adminmenu' ).innerText();
for ( const label of [ 'Articles', 'Médias', 'Pages', 'Apparence', 'Extensions', 'Utilisateurs', 'Outils', 'Réglages', 'Cours & planning' ] ) {
	expect( menu.includes( label ), `menu d'administration : « ${ label } »` );
}
const dash = await page.locator( '#wpbody' ).innerText();
expect( dash.includes( 'Démonstration — raccourcis' ), 'tableau de bord : raccourcis de démonstration' );
expect( ! /WordPress Events and News|Événements et nouveautés WordPress/.test( dash ), 'tableau de bord : pas de flux WordPress distant' );
await shot( '01-tableau-de-bord' );

// ---------------------------------------------------------------------------
console.log( '-- Scénario : envoyer des photos --' );
await page.goto( base + '/wp-admin/media-new.php' );
await page.waitForSelector( 'input[type=file]', { state: 'attached' } );
const photos = fs.readdirSync( photosDir ).filter( ( f ) => f.endsWith( '.jpg' ) ).sort();
expect( photos.length >= 3, `${ photos.length } photos d'exemple disponibles` );
await page.setInputFiles( 'input[type=file]', photos.map( ( f ) => path.join( photosDir, f ) ) );
await page.waitForFunction( ( n ) => document.querySelectorAll( '.media-item .filename.new, .media-item .edit-attachment, .media-item.child-of-0' ).length >= n || document.querySelectorAll( '.media-item' ).length >= n, photos.length, { timeout: 90000 } );
await page.waitForTimeout( 3000 );
await page.goto( base + '/wp-admin/upload.php?mode=list' );
const library = await page.locator( '#the-list' ).innerText();
expect( library.includes( 'photo-demo-1-sentier-du-matin' ), 'photo envoyée visible dans la médiathèque' );
await shot( '02-mediatheque' );
const mediaJson = await ( await context.request.get( base + '/wp-json/wp/v2/media?search=photo-demo-1&per_page=1' ) ).json().catch( () => [] );
const attachmentUrl = mediaJson[ 0 ]?.source_url || '';
expect( attachmentUrl.includes( 'photo-demo-1' ), 'adresse de la photo envoyée récupérée' );

// ---------------------------------------------------------------------------
console.log( '-- Scénario : modifier le texte de l’accueil et remplacer une image --' );
const homeId = await page.evaluate( async () => {
	const r = await fetch( '/wp-json/wp/v2/pages?slug=accueil&_fields=id&context=edit', { credentials: 'same-origin', headers: { 'X-WP-Nonce': window.wpApiSettings?.nonce || '' } } );
	return ( await r.json() )[ 0 ]?.id;
} ).catch( () => null );
let pageId = homeId;
if ( ! pageId ) {
	await page.goto( base + '/wp-admin/edit.php?post_type=page' );
	pageId = await page.locator( 'a.row-title:has-text("Accueil")' ).first().evaluate( ( a ) => new URL( a.href ).searchParams.get( 'post' ) );
}
await openEditor( `/wp-admin/post.php?post=${ pageId }&action=edit` );
const newTitle = 'Bienvenue chez Yoga et Vie (texte modifié en démo)';
const edit = await page.evaluate( ( { newTitle, attachmentUrl } ) => {
	const { select, dispatch } = window.wp.data;
	const walk = ( blocks ) => blocks.flatMap( ( b ) => [ b, ...walk( b.innerBlocks ) ] );
	const all = walk( select( 'core/block-editor' ).getBlocks() );
	const heading = all.find( ( b ) => b.name === 'core/heading' && b.attributes.level === 1 ) || all.find( ( b ) => b.name === 'core/heading' );
	const image = all.find( ( b ) => b.name === 'core/image' );
	if ( heading ) {
		dispatch( 'core/block-editor' ).updateBlockAttributes( heading.clientId, { content: newTitle } );
	}
	if ( image && attachmentUrl ) {
		dispatch( 'core/block-editor' ).updateBlockAttributes( image.clientId, { url: attachmentUrl, id: undefined } );
	}
	return { heading: !! heading, image: !! image };
}, { newTitle, attachmentUrl } );
expect( edit.heading, 'titre principal de l’accueil trouvé dans l’éditeur' );
expect( edit.image, 'image de l’accueil trouvée dans l’éditeur' );
await shot( '03-editeur-accueil' );
await save();
let homeHtml = await publicHtml( '/' );
expect( homeHtml.includes( newTitle ), 'accueil public : texte modifié visible' );
expect( homeHtml.includes( 'photo-demo-1-sentier-du-matin' ), 'accueil public : nouvelle image visible' );

// ---------------------------------------------------------------------------
console.log( '-- Scénario : ajouter un cours, modifier un cours, planning automatique --' );
await openEditor( '/wp-admin/post-new.php?post_type=yev_cours' );
await page.evaluate( () => window.wp.data.dispatch( 'core/editor' ).editPost( { title: 'Yoga du samedi matin (démo)' } ) );
await page.selectOption( '#yev-field-yev_day', 'samedi' );
await page.fill( '#yev-field-yev_start', '10:00' );
await page.fill( '#yev-field-yev_end', '11:15' );
await page.fill( '#yev-field-yev_level', 'Tous niveaux' );
await shot( '04-nouveau-cours' );
// The meta box is saved by the classic form post that follows the editor save.
await page.evaluate( async () => {
	const ed = window.wp.data.dispatch( 'core/editor' );
	await ed.editPost( { status: 'publish' } );
	await ed.savePost();
} );
await page.waitForFunction( () => ! window.wp.data.select( 'core/editor' ).isSavingPost() , null, { timeout: 60000 } );
await page.waitForTimeout( 4000 );
let courses = await publicHtml( '/les-cours/' );
expect( courses.includes( 'Yoga du samedi matin (démo)' ), 'nouveau cours visible dans le planning public' );
expect( /Samedi[\s\S]{0,400}10h/.test( courses ) || courses.includes( '10h – 11h15' ) || courses.includes( '10h' ), 'jour et horaire du nouveau cours affichés' );

await page.goto( base + '/wp-admin/edit.php?post_type=yev_cours' );
const listText = await page.locator( '#the-list' ).innerText();
expect( listText.includes( 'Lundi' ) && listText.includes( '18h30' ), 'liste des cours : colonne « Jour & horaire »' );
const mondayEdit = await page.locator( '#the-list tr:has-text("Yoga pour tous") a.row-title' ).first().getAttribute( 'href' );
await openEditor( mondayEdit.replace( base, '' ) );
await page.selectOption( '#yev-field-yev_day', 'jeudi' );
await page.fill( '#yev-field-yev_start', '20:00' );
await page.fill( '#yev-field-yev_end', '21:15' );
await page.evaluate( async () => {
	const ed = window.wp.data.dispatch( 'core/editor' );
	await ed.editPost( { excerpt: ' Séance du soir. ' } ); // makes the post "dirty" so the box is saved too
	await ed.savePost();
} );
await page.waitForFunction( () => ! window.wp.data.select( 'core/editor' ).isSavingPost() , null, { timeout: 60000 } );
await page.waitForTimeout( 4000 );
courses = await publicHtml( '/les-cours/' );
expect( courses.includes( '20h' ), 'planning : nouvel horaire (20h) du cours modifié visible' );
homeHtml = await publicHtml( '/' );
expect( homeHtml.includes( 'Yoga du samedi matin (démo)' ) || homeHtml.includes( '20h' ), 'planning de l’accueil mis à jour aussi' );
await page.goto( base + '/les-cours/' );
await shot( '05-planning-public' );

// ---------------------------------------------------------------------------
console.log( '-- Scénario : créer un événement --' );
await openEditor( '/wp-admin/post-new.php' );
await page.evaluate( () => window.wp.data.dispatch( 'core/editor' ).editPost( { title: 'Atelier yoga en plein air (démo)' } ) );
await page.fill( '#yev-field-yev_event_date', '2027-01-16' );
await page.fill( '#yev-field-yev_event_time', '10h – 12h' );
await page.fill( '#yev-field-yev_event_place', 'Parc municipal (démo)' );
const evCat = await page.evaluate( async () => {
	const cats = await window.wp.apiFetch( { path: '/wp/v2/categories?slug=evenements' } );
	if ( cats[ 0 ] ) {
		await window.wp.data.dispatch( 'core/editor' ).editPost( { categories: [ cats[ 0 ].id ] } );
	}
	return !! cats[ 0 ];
} );
expect( evCat, 'catégorie « Événements » disponible' );
await shot( '06-nouvel-evenement' );
await page.evaluate( async () => {
	const ed = window.wp.data.dispatch( 'core/editor' );
	await ed.editPost( { status: 'publish' } );
	await ed.savePost();
} );
await page.waitForFunction( () => ! window.wp.data.select( 'core/editor' ).isSavingPost() , null, { timeout: 60000 } );
await page.waitForTimeout( 4000 );
let events = await publicHtml( '/evenements/' );
expect( events.includes( 'Atelier yoga en plein air (démo)' ), 'événement visible sur la page Événements' );
homeHtml = await publicHtml( '/' );
expect( homeHtml.includes( 'Atelier yoga en plein air' ), 'événement visible sur l’accueil' );
const evSlug = await page.evaluate( async () => ( await window.wp.apiFetch( { path: '/wp/v2/posts?search=plein+air&_fields=link' } ) )[ 0 ]?.link );
const evPage = evSlug ? await ( await context.request.get( evSlug ) ).text() : '';
expect( /samedi 16 janvier 2027/i.test( evPage ), 'date de l’événement en français (samedi 16 janvier 2027)' );

// ---------------------------------------------------------------------------
console.log( '-- Scénario : publier une page --' );
await openEditor( '/wp-admin/post-new.php?post_type=page' );
await page.evaluate( () => {
	const { dispatch } = window.wp.data;
	dispatch( 'core/editor' ).editPost( { title: 'Page ajoutée en démo' } );
	const block = window.wp.blocks.createBlock( 'core/paragraph', { content: 'Cette page a été créée pendant la démonstration.' } );
	dispatch( 'core/block-editor' ).insertBlocks( [ block ] );
} );
await save( 'publish' );
const newPageHtml = await publicHtml( '/page-ajoutee-en-demo/' );
expect( newPageHtml.includes( 'créée pendant la démonstration' ), 'page publiée visible à /page-ajoutee-en-demo/' );

// ---------------------------------------------------------------------------
console.log( '-- Scénario : changer les coordonnées (page Contact) --' );
const contactId = await page.evaluate( async () => ( await window.wp.apiFetch( { path: '/wp/v2/pages?slug=contact&context=edit&_fields=id' } ) )[ 0 ]?.id );
await openEditor( `/wp-admin/post.php?post=${ contactId }&action=edit` );
const changed = await page.evaluate( () => {
	const { select, dispatch } = window.wp.data;
	const walk = ( blocks ) => blocks.flatMap( ( b ) => [ b, ...walk( b.innerBlocks ) ] );
	const target = walk( select( 'core/block-editor' ).getBlocks() ).find( ( b ) => b.name === 'core/paragraph' && /à confirmer/i.test( b.attributes.content?.toString?.() || b.attributes.content || '' ) );
	if ( ! target ) {
		return false;
	}
	dispatch( 'core/block-editor' ).updateBlockAttributes( target.clientId, { content: 'Contact de démonstration : 04 79 00 00 00 — contact@exemple.test' } );
	return true;
} );
expect( changed, 'paragraphe « à confirmer » trouvé sur la page Contact' );
await save();
const contactHtml = await publicHtml( '/contact/' );
expect( contactHtml.includes( '04 79 00 00 00' ), 'coordonnées modifiées visibles sur /contact/' );
const form = contactHtml.includes( 'yev_contact' ) && /mode démonstration/i.test( contactHtml );
expect( form, 'formulaire de contact toujours en mode démonstration' );

// ---------------------------------------------------------------------------
console.log( '-- Éditeur de site (pied de page, menu) --' );
await page.goto( base + '/wp-admin/site-editor.php?postType=wp_template_part&postId=yoga-et-vie%2F%2Ffooter&canvas=edit' );
await page.waitForFunction( () => window.wp?.data?.select( 'core/edit-site' ), null, { timeout: 90000 } );
await page.waitForTimeout( 3000 );
await shot( '06b-editeur-de-site' );
expect( ! ( await page.locator( 'body' ).innerText() ).includes( 'Page introuvable' ), 'éditeur de site (pied de page) ouvert' );

// ---------------------------------------------------------------------------
console.log( '-- Scénario : réinitialiser la démonstration (bouton) --' );
await page.goto( base + '/wp-admin/tools.php?page=yev-demo-reset' );
expect( ( await page.locator( 'h1' ).innerText() ).includes( 'Démo : réinitialiser' ), 'page « Outils › Démo : réinitialiser » disponible' );
await shot( '07-reinitialiser' );
await page.check( 'input[name=yev_confirm]' );
await Promise.all( [ page.waitForURL( /yev_reset_done=1/, { timeout: 300000 } ), page.click( '#submit' ) ] );
expect( ( await page.content() ).includes( 'a été restauré' ), 'message « contenu d’origine restauré »' );
homeHtml = await publicHtml( '/' );
expect( ! homeHtml.includes( newTitle ), 'accueil : texte modifié effacé par la réinitialisation' );
courses = await publicHtml( '/les-cours/' );
expect( ! courses.includes( 'Yoga du samedi matin' ) && courses.includes( '18h30' ), 'planning d’origine restauré' );
events = await publicHtml( '/evenements/' );
expect( ! events.includes( 'plein air' ), 'événement ajouté supprimé' );
expect( ( await context.request.get( base + '/page-ajoutee-en-demo/' ) ).status() === 404, 'page ajoutée supprimée (404)' );
expect( ! ( await publicHtml( '/contact/' ) ).includes( '04 79 00 00 00' ), 'coordonnées d’origine restaurées' );
const media = await page.evaluate( async () => ( await window.wp.apiFetch( { path: '/wp/v2/media?per_page=50&_fields=slug' } ).catch( () => [] ) ).length );
await page.goto( base + '/wp-admin/upload.php?mode=list' );
expect( ! ( await page.locator( '#the-list' ).innerText() ).includes( 'photo-demo-1' ), 'photos de démo envoyées supprimées' );
const after = await context.request.get( base + '/' );
expect( after.status() === 200, 'site public toujours en ligne après réinitialisation' );

// ---------------------------------------------------------------------------
console.log( '-- Réseau et erreurs --' );
expect( external.size === 0, `aucune requête réseau externe pendant toute la session${ external.size ? ' : ' + [ ...external ].join( ', ' ) : '' }` );
const blocking = errors.filter( ( e ) => ! /ResizeObserver|Non-Error promise/.test( e ) );
expect( blocking.length === 0, `aucune erreur JavaScript de page${ blocking.length ? ' : ' + blocking.slice( 0, 3 ).join( ' | ' ) : '' }` );

await browser.close();
console.log( failures ? `\n${ failures } échec(s)` : '\nTous les scénarios réussissent.' );
process.exit( failures ? 1 : 0 );
