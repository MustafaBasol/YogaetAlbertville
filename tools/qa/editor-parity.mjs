/**
 * Visual parity: block editor (Gutenberg canvas) vs public site.
 *
 * For each page and each editor window width, the page is opened in the real
 * editor and on the public site rendered at the SAME width as the editor canvas
 * (an anonymous browser, so no admin bar). Every top-level section is
 * screenshotted on both sides and measured: height, cards per row, image sizes.
 * Also reports any block the editor silently "updated" (markup that does not
 * match the block's save(): the editor would rewrite — and can break — it).
 *
 *   node tools/qa/editor-parity.mjs <baseUrl> <login> <password> <outDir>
 *   PARITY_PAGES=accueil,les-cours PARITY_WIDTHS=1440,1920 node tools/qa/editor-parity.mjs …
 *
 * PARITY_DEVICE=Tablet|Mobile switches the editor's own device preview (narrow canvas).
 *
 * Pages: « slug » (page) ou « type:slug » avec type = pages | posts | yev_cours
 * (ex. PARITY_PAGES=accueil,posts:stage-respirer-sancrer,yev_cours:yoga-doux).
 *
 * Output: <outDir>/<page>-<width>/NN-<section>-{front,editor,side-by-side}.png and
 * <outDir>/report.json. Exit code 1 when a section is flagged.
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const { chromium } = createRequire( import.meta.url )( process.env.PLAYWRIGHT_MODULE || 'playwright' );

const base = ( process.argv[ 2 ] || 'http://localhost:8888' ).replace( /\/$/, '' );
const user = process.argv[ 3 ] || 'admin';
const pass = process.argv[ 4 ] || 'admin';
const out = path.resolve( process.argv[ 5 ] || 'tools/qa/screenshots/parity' );
const pages = ( process.env.PARITY_PAGES || 'accueil,le-yoga,les-cours,association,infos-pratiques,contact' ).split( ',' );
const widths = ( process.env.PARITY_WIDTHS || '1440' ).split( ',' ).map( Number );
const HEIGHT_TOLERANCE = Number( process.env.PARITY_HEIGHT_TOLERANCE || 0.08 ); // ±8 % per section
fs.mkdirSync( out, { recursive: true } );

const browser = await chromium.launch();
const admin = await browser.newContext( { viewport: { width: 1440, height: 900 }, locale: 'fr-FR' } );
const page = await admin.newPage();
page.setDefaultTimeout( 90000 );

const autoUpdated = new Set();
page.on( 'console', ( msg ) => {
	const text = msg.text();
	if ( text.startsWith( 'Updated Block' ) || text.includes( 'Block successfully updated' ) ) {
		const m = text.match( /core\/[a-z-]+|[a-z-]+\/[a-z-]+/ );
		autoUpdated.add( m ? m[ 0 ] : text.slice( 0, 60 ) );
	}
} );

await page.goto( `${ base }/wp-login.php` );
await page.fill( '#user_login', user );
await page.fill( '#user_pass', pass );
await Promise.all( [ page.waitForNavigation(), page.click( '#wp-submit' ) ] );
await page.goto( `${ base }/wp-admin/post-new.php?post_type=page` );
await page.waitForFunction( () => window.wp?.apiFetch );

const slugify = ( s ) => s.toLowerCase().replace( /[^a-z0-9]+/g, '-' ).replace( /^-|-$/g, '' ).slice( 0, 28 );

/** Collects metrics for the element at index i, in whichever document it lives. */
function metricsFn( el ) {
	const r = el.getBoundingClientRect();
	const rows = ( els ) => new Set( els.map( ( e ) => Math.round( e.getBoundingClientRect().top / 4 ) ) ).size;
	const cards = [ ...el.querySelectorAll( '.is-style-card, .wp-block-post-template > li' ) ].filter( ( e ) => e.offsetWidth > 0 );
	const columns = [ ...el.querySelectorAll( '.wp-block-columns' ) ].map( ( c ) => c.children.length );
	const imgs = [ ...el.querySelectorAll( 'img' ) ].filter( ( i ) => i.offsetWidth > 0 );
	return {
		w: Math.round( r.width ),
		h: Math.round( r.height ),
		cards: cards.length,
		cardRows: cards.length ? rows( cards ) : 0,
		cardWidth: cards.length ? Math.round( cards[ 0 ].getBoundingClientRect().width ) : 0,
		columnsBlocks: columns.length,
		images: imgs.map( ( i ) => [ Math.round( i.getBoundingClientRect().width ), Math.round( i.getBoundingClientRect().height ) ] ),
		// Dynamic fields (day/time, event date, level, place): text must match, not only the box size.
		dynamic: [ ...el.querySelectorAll( '.yev-badge, .yev-schedule-row__when, .yev-schedule-row__meta' ) ].filter( ( e ) => e.offsetWidth > 0 ).map( ( e ) => e.innerText.trim() ).filter( Boolean ), // visible only: the editor keeps a hidden copy of the active post
		h1: el.querySelector( 'h1, h2' )?.getBoundingClientRect().height ? Math.round( parseFloat( getComputedStyle( el.querySelector( 'h1, h2' ) ).fontSize ) ) : 0,
	};
}

const report = [];
let flagged = 0;

for ( const spec of pages ) {
	const [ restBase, slug ] = spec.includes( ':' ) ? spec.split( ':' ) : [ 'pages', spec ];
	const info = await page.evaluate( async ( [ b, s ] ) => {
		const r = await window.wp.apiFetch( { path: `/wp/v2/${ b }?slug=${ s }&context=edit&_fields=id,link,title` } );
		return r[ 0 ];
	}, [ restBase, slug ] );
	if ( ! info ) {
		console.log( `⚠ page « ${ slug } » introuvable` );
		continue;
	}

	for ( const width of widths ) {
		const dir = path.join( out, `${ spec.replace( ':', '_' ) }-${ width }${ process.env.PARITY_DEVICE ? '-' + process.env.PARITY_DEVICE : '' }` );
		fs.mkdirSync( dir, { recursive: true } );

		// ---- Editor ----
		await page.setViewportSize( { width, height: Number( process.env.PARITY_HEIGHT || 3200 ) } );
		await page.goto( `${ base }/wp-admin/post.php?post=${ info.id }&action=edit` );
		await page.waitForSelector( 'iframe[name="editor-canvas"]' );
		const frame = page.frames().find( ( f ) => f.name() === 'editor-canvas' );
		await frame.waitForSelector( '.is-root-container > .wp-block' );
		await page.waitForTimeout( 3500 );
		await frame.evaluate( async () => {
			await Promise.all( [ ...document.images ].map( ( i ) => ( i.complete ? 1 : new Promise( ( r ) => { i.onload = i.onerror = r; } ) ) ) );
		} );
		if ( process.env.PARITY_DEVICE ) {
			await page.evaluate( ( d ) => window.wp.data.dispatch( 'core/editor' ).setDeviceType( d ), process.env.PARITY_DEVICE );
			await page.waitForTimeout( 2500 );
		}
		// Editor chrome (admin bar, header, status bar) would overlap the first/last sections in screenshots.
		await page.addStyleTag( { content: '#wpadminbar,.editor-header,.edit-post-header,.interface-interface-skeleton__footer,.editor-visual-editor__post-title-wrapper{display:none!important}html.wp-toolbar{padding-top:0!important}' } );
		const canvasWidth = await page.locator( 'iframe[name="editor-canvas"]' ).evaluate( ( e ) => Math.round( e.getBoundingClientRect().width ) );
		const edLocators = frame.locator( '.is-root-container > .wp-block:not(.wp-block-post-content):not([data-empty="true"])' );
		const edCount = await edLocators.count();

		// ---- Front, at the same width as the editor canvas ----
		const anon = await browser.newContext( { viewport: { width: canvasWidth, height: 900 }, locale: 'fr-FR' } );
		const fp = await anon.newPage();
		fp.setDefaultTimeout( 90000 );
		await fp.goto( info.link, { waitUntil: 'networkidle' } );
		const frontLocators = fp.locator( '.wp-block-post-content > *' );
		const frontCount = await frontLocators.count();

		const n = Math.min( edCount, frontCount );
		const sections = [];
		for ( let i = 0; i < n; i++ ) {
			const ed = edLocators.nth( i );
			const fr = frontLocators.nth( i );
			await fr.scrollIntoViewIfNeeded();
			await fp.waitForTimeout( 250 );
			const name = String( i + 1 ).padStart( 2, '0' ) + '-' + slugify( ( await fr.evaluate( ( e ) => ( e.querySelector( 'h1,h2,h3' )?.textContent || e.className ) ) ) || 'section' );
			await fr.screenshot( { path: path.join( dir, `${ name }-front.png` ) } );
			await ed.scrollIntoViewIfNeeded();
			await ed.screenshot( { path: path.join( dir, `${ name }-editor.png` ) } );
			const mf = await fr.evaluate( metricsFn );
			const me = await ed.evaluate( metricsFn );
			const issues = [];
			if ( mf.h > 0 && Math.abs( me.h - mf.h ) / mf.h > HEIGHT_TOLERANCE ) {
				issues.push( `hauteur éditeur ${ me.h }px ≠ site ${ mf.h }px` );
			}
			if ( mf.cardRows !== me.cardRows || mf.cards !== me.cards ) {
				issues.push( `cartes : site ${ mf.cards } en ${ mf.cardRows } rangée(s), éditeur ${ me.cards } en ${ me.cardRows } rangée(s)` );
			}
			if ( mf.cardWidth && Math.abs( mf.cardWidth - me.cardWidth ) / mf.cardWidth > 0.12 ) {
				issues.push( `largeur de carte ${ me.cardWidth }px ≠ ${ mf.cardWidth }px` );
			}
			if ( mf.images.length === me.images.length ) {
				mf.images.forEach( ( [ w, h ], k ) => {
					const [ ew, eh ] = me.images[ k ];
					if ( w && Math.abs( ew - w ) / w > 0.12 || h && Math.abs( eh - h ) / h > 0.15 ) {
						issues.push( `image ${ k + 1 } : éditeur ${ ew }×${ eh } ≠ site ${ w }×${ h }` );
					}
				} );
			} else {
				issues.push( `images visibles : site ${ mf.images.length }, éditeur ${ me.images.length }` );
			}
			if ( JSON.stringify( mf.dynamic ) !== JSON.stringify( me.dynamic ) ) {
				const diff = mf.dynamic.find( ( t, k ) => t !== me.dynamic[ k ] ) ?? '';
				issues.push( `champs dynamiques différents (ex. site « ${ diff } » / éditeur « ${ me.dynamic[ mf.dynamic.indexOf( diff ) ] ?? '∅' } »)` );
			}
			if ( issues.length ) {
				flagged++;
			}
			sections.push( { name, front: mf, editor: me, issues } );

			// Side-by-side picture (rendered by the browser itself, no extra dependency).
			const cmp = await anon.newPage();
			await cmp.setViewportSize( { width: canvasWidth * 2 + 40, height: 400 } );
			await cmp.setContent( `<body style="margin:0;background:#888;display:flex;gap:40px;align-items:flex-start"><div><div style="font:700 14px sans-serif;color:#fff;padding:4px">SITE PUBLIC</div><img src="data:image/png;base64,${ fs.readFileSync( path.join( dir, `${ name }-front.png` ) ).toString( 'base64' ) }" style="width:${ canvasWidth }px"></div><div><div style="font:700 14px sans-serif;color:#fff;padding:4px">ÉDITEUR</div><img src="data:image/png;base64,${ fs.readFileSync( path.join( dir, `${ name }-editor.png` ) ).toString( 'base64' ) }" style="width:${ canvasWidth }px"></div></body>` );
			await cmp.screenshot( { path: path.join( dir, `${ name }-side-by-side.png` ), fullPage: true } );
			await cmp.close();
		}
		if ( edCount !== frontCount ) {
			flagged++;
			sections.push( { name: 'structure', issues: [ `sections : site ${ frontCount }, éditeur ${ edCount }` ] } );
		}
		await anon.close();
		report.push( { page: spec, editorWindow: width, canvasWidth, sections } );

		console.log( `\n## ${ spec } — fenêtre ${ width }px (canevas ${ canvasWidth }px)` );
		for ( const s of sections ) {
			console.log( `${ s.issues.length ? '✘' : '✔' } ${ s.name }${ s.front ? `  h ${ s.editor.h }/${ s.front.h }` : '' }${ s.front?.cards ? `  cartes ${ s.editor.cards }×${ s.editor.cardRows }r / ${ s.front.cards }×${ s.front.cardRows }r` : '' }` );
			s.issues.forEach( ( i ) => console.log( `     · ${ i }` ) );
		}
	}
}

const updated = [ ...autoUpdated ];
console.log( `\nBlocs « mis à jour » silencieusement par l'éditeur : ${ updated.length ? updated.join( ', ' ) : 'aucun' }` );
fs.writeFileSync( path.join( out, 'report.json' ), JSON.stringify( { report, autoUpdated: updated }, null, 2 ) );
await browser.close();

if ( flagged || updated.length ) {
	console.log( `\n${ flagged } section(s) à corriger${ updated.length ? ', blocs migrés par l’éditeur' : '' }.` );
	process.exit( 1 );
}
console.log( '\nParité éditeur / site : OK.' );
