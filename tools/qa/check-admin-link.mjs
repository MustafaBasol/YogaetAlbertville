/**
 * "Espace administration" footer link: behaviour, accessibility, responsive.
 *
 *   node tools/qa/check-admin-link.mjs [baseUrl] [outDir]
 *
 * Checks, on a running WordPress (anonymous visitor):
 *  - exactly one link, text « Espace administration », href = <site>/wp-admin/
 *    (admin_url()), no target (opens in the same tab), decorative lock icon
 *    hidden from assistive technology;
 *  - sits inside the footer's bottom bar, after the existing © line and legal navigation;
 *  - contrast ≥ 4.5:1, click target ≥ 24 px (WCAG 2.2 AA), visible focus outline;
 *  - no horizontal scrolling at 320 / 375 / 768 / 1440 px; link stays inside the viewport;
 *  - clicking it navigates the SAME tab to the WordPress login (no new tab);
 *  - screenshots of the footer (default, hover, keyboard focus) per width.
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const { chromium } = createRequire( import.meta.url )( process.env.PLAYWRIGHT_MODULE || 'playwright' );
const base = ( process.argv[ 2 ] || 'http://localhost:8888' ).replace( /\/$/, '' );
const out = path.resolve( process.argv[ 3 ] || 'tools/qa/screenshots/admin-link' );
fs.mkdirSync( out, { recursive: true } );

let failures = 0;
const ok = ( msg ) => console.log( `  ✔ ${ msg }` );
const bad = ( msg ) => {
	failures++;
	console.log( `  ✘ ${ msg }` );
};
const expect = ( cond, msg ) => ( cond ? ok( msg ) : bad( msg ) );

/** WCAG relative luminance contrast of two "rgb(r, g, b[, a])" strings, bg composited on solid. */
const contrast = ( fg, bg ) => {
	const rgb = ( s ) => s.match( /[\d.]+/g ).slice( 0, 3 ).map( Number );
	const lum = ( [ r, g, b ] ) => {
		const c = [ r, g, b ].map( ( v ) => {
			v /= 255;
			return v <= 0.03928 ? v / 12.92 : ( ( v + 0.055 ) / 1.055 ) ** 2.4;
		} );
		return 0.2126 * c[ 0 ] + 0.7152 * c[ 1 ] + 0.0722 * c[ 2 ];
	};
	const [ a, b ] = [ lum( rgb( fg ) ), lum( rgb( bg ) ) ];
	return ( Math.max( a, b ) + 0.05 ) / ( Math.min( a, b ) + 0.05 );
};

const browser = await chromium.launch();

for ( const width of [ 320, 375, 768, 1440 ] ) {
	console.log( `\n## ${ width }px` );
	const ctx = await browser.newContext( { viewport: { width, height: 900 }, deviceScaleFactor: 2, locale: 'fr-FR' } );
	const page = await ctx.newPage();
	let popup = false;
	ctx.on( 'page', () => {
		popup = true;
	} );
	await page.goto( `${ base }/`, { waitUntil: 'networkidle' } );

	const links = page.locator( 'footer a.yev-admin-link__a, footer .yev-admin-link a' );
	expect( ( await links.count() ) === 1, 'un seul lien « Espace administration » dans le pied de page' );
	const link = links.first();
	const info = await link.evaluate( ( a ) => {
		const cs = getComputedStyle( a );
		const r = a.getBoundingClientRect();
		const bar = a.closest( '.yev-footer-bottom' );
		const kids = bar ? [ ...bar.children ].map( ( c ) => c.tagName + '.' + ( c.className || '' ).split( ' ' )[ 0 ] ) : [];
		// First non-transparent background up the tree.
		let el = a;
		let bg = 'rgba(0, 0, 0, 0)';
		while ( el && /rgba\(0, 0, 0, 0\)|transparent/.test( bg ) ) {
			bg = getComputedStyle( el ).backgroundColor;
			el = el.parentElement;
		}
		return {
			text: a.textContent.trim(),
			href: a.href,
			target: a.getAttribute( 'target' ),
			color: cs.color,
			opacity: parseFloat( cs.opacity ),
			bg,
			w: Math.round( r.width ),
			h: Math.round( r.height ),
			left: Math.round( r.left ),
			right: Math.round( r.right ),
			fontSize: cs.fontSize,
			iconHidden: a.querySelector( 'svg' )?.getAttribute( 'aria-hidden' ) === 'true',
			iconFocusable: a.querySelector( 'svg' )?.getAttribute( 'focusable' ),
			inBar: !! bar,
			barChildren: kids,
			scrollW: document.documentElement.scrollWidth,
			clientW: document.documentElement.clientWidth,
		};
	} );
	expect( info.text === 'Espace administration', `texte visible : « ${ info.text } »` );
	expect( info.href === `${ base }/wp-admin/`, `href = admin_url() : ${ info.href }` );
	expect( info.target === null, 'pas de target : s’ouvre dans le même onglet' );
	expect( info.iconHidden && info.iconFocusable === 'false', 'cadenas décoratif (aria-hidden, non focalisable)' );
	expect( info.inBar && info.barChildren.at( -1 ).startsWith( 'P.yev-admin-link' ), `placé à la fin de la barre du bas (${ info.barChildren.join( ' › ' ) })` );
	// Effective colour = text colour blended with the footer background at the link's opacity.
	const mix = ( fg, bg, o ) => {
		const f = fg.match( /[\d.]+/g ).map( Number );
		const b = bg.match( /[\d.]+/g ).map( Number );
		return `rgb(${ [ 0, 1, 2 ].map( ( i ) => Math.round( f[ i ] * o + b[ i ] * ( 1 - o ) ) ).join( ', ' ) })`;
	};
	const ratio = contrast( mix( info.color, info.bg, info.opacity ), info.bg );
	expect( ratio >= 4.5, `contraste ${ ratio.toFixed( 2 ) }:1 (≥ 4,5:1), police ${ info.fontSize }, opacité ${ info.opacity }` );
	expect( info.h >= 24, `cible de clic ${ info.w }×${ info.h }px (≥ 24 px, WCAG 2.2 AA 2.5.8)` );
	expect( info.left >= 0 && info.right <= info.clientW, `reste dans l’écran (${ info.left }–${ info.right } sur ${ info.clientW }px)` );
	expect( info.scrollW <= info.clientW, `aucun défilement horizontal (${ info.scrollW }/${ info.clientW })` );

	const footer = page.locator( 'footer.wp-block-template-part' ).last();
	await footer.scrollIntoViewIfNeeded();
	await footer.screenshot( { path: path.join( out, `footer-${ width }.png` ) } );
	await link.hover();
	await footer.screenshot( { path: path.join( out, `footer-${ width }-hover.png` ) } );
	await page.mouse.move( 0, 0 );

	// Keyboard: Tab until the link has focus, then check a visible outline.
	await page.evaluate( () => document.activeElement?.blur() );
	let focused = false;
	for ( let i = 0; i < 60 && ! focused; i++ ) {
		await page.keyboard.press( 'Tab' );
		focused = await page.evaluate( () => document.activeElement?.closest( '.yev-admin-link' ) !== null && document.activeElement?.closest( '.yev-admin-link' ) !== undefined );
	}
	expect( focused, 'atteignable au clavier (Tab)' );
	if ( focused ) {
		const outline = await page.evaluate( () => {
			const cs = getComputedStyle( document.activeElement );
			return { w: parseFloat( cs.outlineWidth ), style: cs.outlineStyle };
		} );
		expect( outline.style !== 'none' && outline.w >= 2, `focus visible (contour ${ outline.w }px ${ outline.style })` );
		await footer.screenshot( { path: path.join( out, `footer-${ width }-focus.png` ) } );
	}

	if ( width === 1440 ) {
		const [ nav ] = await Promise.all( [ page.waitForNavigation(), link.click() ] );
		expect( !! nav && /wp-login\.php/.test( page.url() ), `le clic ouvre l’administration dans le même onglet (${ new URL( page.url() ).pathname })` );
		expect( ! popup && ctx.pages().length === 1, 'aucun nouvel onglet' );
	}
	await ctx.close();
}

await browser.close();
console.log( failures ? `\n${ failures } échec(s).` : '\nLien « Espace administration » : OK.' );
process.exit( failures ? 1 : 0 );
