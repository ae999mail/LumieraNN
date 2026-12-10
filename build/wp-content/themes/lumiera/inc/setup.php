<?php
/**
 * Theme setup.
 *
 * @package Lumiera
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'after_setup_theme', 'lumiera_setup' );

/**
 * Register theme supports, menus and image sizes.
 */
function lumiera_setup() {
	load_theme_textdomain( 'lumiera', LUMIERA_DIR . '/languages' );

	add_theme_support( 'automatic-feed-links' );
	add_theme_support( 'title-tag' );
	add_theme_support( 'post-thumbnails' );
	add_theme_support( 'html5', array( 'search-form', 'comment-form', 'comment-list', 'gallery', 'caption', 'style', 'script', 'navigation-widgets' ) );
	add_theme_support( 'responsive-embeds' );
	add_theme_support( 'align-wide' );
	add_theme_support( 'editor-styles' );
	add_theme_support( 'custom-logo', array(
		'height'      => 120,
		'width'       => 360,
		'flex-height' => true,
		'flex-width'  => true,
	) );

	add_editor_style( 'assets/css/editor.css' );

	register_nav_menus( array(
		'primary' => __( 'Основное меню', 'lumiera' ),
		'footer'  => __( 'Меню в подвале', 'lumiera' ),
	) );

	add_image_size( 'lumiera-card', 900, 0, false );
	add_image_size( 'lumiera-large', 1800, 0, false );
	add_image_size( 'lumiera-admin', 300, 300, true );

	$GLOBALS['content_width'] = 1440;
}

add_filter( 'document_title_parts', 'lumiera_document_title_parts' );

/**
 * Drop the tagline from the front-page document title.
 *
 * @param array $parts Title parts.
 * @return array
 */
function lumiera_document_title_parts( $parts ) {
	if ( is_front_page() ) {
		unset( $parts['tagline'] );
	}
	return $parts;
}

add_filter( 'body_class', 'lumiera_body_classes' );

/**
 * Add theme-specific body classes.
 *
 * @param array $classes Body classes.
 * @return array
 */
function lumiera_body_classes( $classes ) {
	$classes[] = 'lumiera';
	if ( ! is_singular() || is_front_page() ) {
		$classes[] = 'lumiera--wide';
	}
	return $classes;
}

add_filter( 'excerpt_length', 'lumiera_excerpt_length', 999 );

/**
 * Shorten excerpts.
 *
 * @param int $length Words.
 * @return int
 */
function lumiera_excerpt_length( $length ) {
	if ( is_admin() ) {
		return $length;
	}
	return 28;
}

add_filter( 'excerpt_more', 'lumiera_excerpt_more' );

/**
 * Replace the excerpt ellipsis.
 *
 * @param string $more Default more string.
 * @return string
 */
function lumiera_excerpt_more( $more ) {
	return '…';
}

add_action( 'wp_head', 'lumiera_js_class', 0 );

/**
 * Mark the document as JS-enabled before paint.
 */
function lumiera_js_class() {
	echo '<script>document.documentElement.classList.add("js");</script>' . "\n";
}
