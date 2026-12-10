<?php
/**
 * Minimal SEO and structured data.
 *
 * @package Lumiera
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'wp_head', 'lumiera_seo_meta', 5 );

/**
 * Output meta description and Open Graph tags.
 */
function lumiera_seo_meta() {
	printf( '<meta name="theme-color" content="#f7f2e9">' . "\n" );

	$title       = wp_get_document_title();
	$description = '';
	$image       = '';

	if ( is_singular() ) {
		$post = get_queried_object();
		if ( $post instanceof WP_Post ) {
			$description = $post->post_excerpt;
			if ( ! $description ) {
				$description = wp_trim_words( wp_strip_all_tags( strip_shortcodes( $post->post_content ) ), 30 );
			}
			if ( has_post_thumbnail( $post ) ) {
				$image = get_the_post_thumbnail_url( $post, 'lumiera-large' );
			}
		}
	}

	if ( ! $description ) {
		$description = get_bloginfo( 'description' );
	}

	if ( ! $description ) {
		return;
	}

	$description = wp_strip_all_tags( $description );

	printf( '<meta name="description" content="%s">' . "\n", esc_attr( $description ) );
	printf( '<meta property="og:site_name" content="%s">' . "\n", esc_attr( get_bloginfo( 'name' ) ) );
	printf( '<meta property="og:locale" content="ru_RU">' . "\n" );
	printf( '<meta property="og:title" content="%s">' . "\n", esc_attr( $title ) );
	printf( '<meta property="og:description" content="%s">' . "\n", esc_attr( $description ) );
	printf( '<meta property="og:type" content="%s">' . "\n", ( is_singular() && ! is_front_page() ) ? 'article' : 'website' );
	$request = isset( $_SERVER['REQUEST_URI'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REQUEST_URI'] ) ) : '/';
	printf( '<meta property="og:url" content="%s">' . "\n", esc_url( home_url( $request ) ) );
	if ( $image ) {
		printf( '<meta property="og:image" content="%s">' . "\n", esc_url( $image ) );
	}
}

add_action( 'wp_footer', 'lumiera_json_ld' );

/**
 * Output schema.org data.
 */
function lumiera_json_ld() {
	$data = null;

	if ( is_singular( 'artwork' ) ) {
		$post  = get_queried_object();
		$attrs = lumiera_artwork_data( $post->ID );

		$data = array(
			'@context'    => 'https://schema.org',
			'@type'       => 'VisualArtwork',
			'name'        => get_the_title( $post ),
			'url'         => get_permalink( $post ),
			'description' => wp_strip_all_tags( $post->post_excerpt ? $post->post_excerpt : wp_trim_words( $post->post_content, 40 ) ),
			'creator'     => array(
				'@type' => 'Person',
				'name'  => 'Марина Еремина',
			),
			'artform'     => lumiera_artwork_technique( $post->ID ),
		);

		if ( $attrs['year'] ) {
			$data['dateCreated'] = (string) $attrs['year'];
		}
		if ( $attrs['width'] ) {
			$data['width'] = array(
				'@type' => 'Distance',
				'value' => (string) $attrs['width'],
				'unitText' => 'cm',
			);
		}
		if ( $attrs['height'] ) {
			$data['height'] = array(
				'@type' => 'Distance',
				'value' => (string) $attrs['height'],
				'unitText' => 'cm',
			);
		}
		if ( has_post_thumbnail( $post ) ) {
			$data['image'] = get_the_post_thumbnail_url( $post, 'lumiera-large' );
		}
	} elseif ( is_front_page() || is_page_template( 'page-templates/about.php' ) ) {
		$data = array(
			'@context'    => 'https://schema.org',
			'@type'       => 'Person',
			'name'        => 'Марина Еремина',
			'alternateName' => 'Lumiera',
			'url'         => home_url( '/' ),
			'jobTitle'    => 'Художник',
			'description' => wp_strip_all_tags( get_bloginfo( 'description' ) ),
		);
	}

	if ( ! $data ) {
		return;
	}

	echo '<script type="application/ld+json">' . wp_json_encode( $data, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES ) . '</script>' . "\n";
}
