<?php
/**
 * Assets.
 *
 * @package Lumiera
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'wp_enqueue_scripts', 'lumiera_enqueue_assets' );

/**
 * Enqueue front-end styles and scripts.
 */
function lumiera_enqueue_assets() {
	$css_path = LUMIERA_DIR . '/assets/css/main.css';
	$js_path  = LUMIERA_DIR . '/assets/js/site.js';

	wp_enqueue_style(
		'lumiera-main',
		LUMIERA_URI . '/assets/css/main.css',
		array(),
		file_exists( $css_path ) ? (string) filemtime( $css_path ) : LUMIERA_VERSION
	);

	wp_enqueue_script(
		'lumiera-site',
		LUMIERA_URI . '/assets/js/site.js',
		array(),
		file_exists( $js_path ) ? (string) filemtime( $js_path ) : LUMIERA_VERSION,
		array(
			'in_footer' => true,
			'strategy'  => 'defer',
		)
	);
}

add_action( 'wp_head', 'lumiera_preload_fonts', 1 );

/**
 * Preload the two fonts used above the fold.
 */
function lumiera_preload_fonts() {
	$fonts = array(
		'assets/fonts/cormorant-garamond-500-cyrillic.woff2',
		'assets/fonts/manrope-400-cyrillic.woff2',
	);

	foreach ( $fonts as $font ) {
		$path = LUMIERA_DIR . '/' . $font;
		if ( ! file_exists( $path ) ) {
			continue;
		}
		printf(
			'<link rel="preload" href="%s" as="font" type="font/woff2" crossorigin="anonymous">' . "\n",
			esc_url( LUMIERA_URI . '/' . $font )
		);
	}
}

/**
 * Remove the emoji detection script and styles.
 */
function lumiera_disable_emojis() {
	remove_action( 'wp_head', 'print_emoji_detection_script', 7 );
	remove_action( 'admin_print_scripts', 'print_emoji_detection_script' );
	remove_action( 'wp_print_styles', 'print_emoji_styles' );
	remove_action( 'admin_print_styles', 'print_emoji_styles' );
	remove_filter( 'the_content_feed', 'wp_staticize_emoji' );
	remove_filter( 'comment_text_rss', 'wp_staticize_emoji' );
	remove_filter( 'wp_mail', 'wp_staticize_emoji_for_email' );
}
add_action( 'init', 'lumiera_disable_emojis' );
