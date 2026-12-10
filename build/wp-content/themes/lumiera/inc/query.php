<?php
/**
 * Front-end query adjustments.
 *
 * @package Lumiera
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'pre_get_posts', 'lumiera_pre_get_posts' );

/**
 * Tune archives and apply catalogue filters.
 *
 * @param WP_Query $query Query object.
 */
function lumiera_pre_get_posts( $query ) {
	if ( is_admin() || ! $query->is_main_query() ) {
		return;
	}

	if ( $query->is_post_type_archive( 'artwork' ) || $query->is_tax( array( 'series', 'technique' ) ) ) {
		// One-page masonry catalogue: all published works loaded at once
		// (39 на 2026-12); pagination still works if the gallery grows.
		$query->set( 'posts_per_page', 60 );

		$sort = isset( $_GET['sort'] ) ? sanitize_key( wp_unslash( $_GET['sort'] ) ) : 'title';

		switch ( $sort ) {
			case 'year_asc':
				$query->set( 'meta_key', '_lumiera_year' );
				$query->set( 'orderby', array( 'meta_value_num' => 'ASC', 'date' => 'DESC' ) );
				break;
			case 'price_asc':
				$query->set( 'meta_key', '_lumiera_price_rub' );
				$query->set( 'orderby', array( 'meta_value_num' => 'ASC', 'date' => 'DESC' ) );
				break;
			case 'price_desc':
				$query->set( 'meta_key', '_lumiera_price_rub' );
				$query->set( 'orderby', array( 'meta_value_num' => 'DESC', 'date' => 'DESC' ) );
				break;
			case 'year_desc':
				$query->set( 'meta_key', '_lumiera_year' );
				$query->set( 'orderby', array( 'meta_value_num' => 'DESC', 'date' => 'DESC' ) );
				break;
			case 'title':
			default:
				$query->set( 'orderby', 'title' );
				$query->set( 'order', 'ASC' );
				break;
		}

		$tax_query = (array) $query->get( 'tax_query' );
		foreach ( array( 'series', 'technique' ) as $taxonomy ) {
			if ( empty( $_GET[ $taxonomy ] ) ) {
				continue;
			}
			$term = sanitize_title( wp_unslash( $_GET[ $taxonomy ] ) );
			if ( $term ) {
				$tax_query[] = array(
					'taxonomy' => $taxonomy,
					'field'    => 'slug',
					'terms'    => $term,
				);
			}
		}
		if ( $tax_query ) {
			$query->set( 'tax_query', $tax_query );
		}

		$status = isset( $_GET['status'] ) ? sanitize_key( wp_unslash( $_GET['status'] ) ) : '';
		if ( in_array( $status, array( 'available', 'sold', 'reserved', 'commission' ), true ) ) {
			$meta_query   = (array) $query->get( 'meta_query' );
			$meta_query[] = array(
				'key'   => '_lumiera_status',
				'value' => $status,
			);
			$query->set( 'meta_query', $meta_query );
		}
	}

	if ( $query->is_post_type_archive( 'exhibition' ) ) {
		// The cultural diary is chronological; records without event meta must appear too.
		$query->set( 'posts_per_page', 20 );
		$query->set( 'orderby', 'date' );
		$query->set( 'order', 'DESC' );
	}
}

add_action( 'send_headers', 'lumiera_gallery_no_cache' );

/**
 * Gallery numbers must follow content edits immediately, so the catalogue
 * and its taxonomy archives are never served from a browser or proxy cache.
 */
function lumiera_gallery_no_cache() {
	if ( is_post_type_archive( 'artwork' ) || is_tax( array( 'series', 'technique' ) ) ) {
		nocache_headers();
	}
}
