<?php
/**
 * Lumiera theme bootstrap.
 *
 * @package Lumiera
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

if ( ! defined( 'LUMIERA_VERSION' ) ) {
	define( 'LUMIERA_VERSION', '1.0.0' );
}

if ( ! defined( 'LUMIERA_DIR' ) ) {
	define( 'LUMIERA_DIR', get_template_directory() );
}

if ( ! defined( 'LUMIERA_URI' ) ) {
	define( 'LUMIERA_URI', get_template_directory_uri() );
}

$lumiera_includes = array(
	'setup',
	'assets',
	'template-tags',
	'artwork',
	'query',
	'customizer',
	'forms',
	'seo',
	'blocks',
);

foreach ( $lumiera_includes as $lumiera_file ) {
	$lumiera_path = LUMIERA_DIR . '/inc/' . $lumiera_file . '.php';
	if ( file_exists( $lumiera_path ) ) {
		require_once $lumiera_path;
	}
}

unset( $lumiera_includes, $lumiera_file, $lumiera_path );
