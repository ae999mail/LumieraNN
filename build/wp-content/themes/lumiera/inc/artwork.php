<?php
/**
 * Artwork helpers.
 *
 * @package Lumiera
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Read artwork meta as a typed array.
 *
 * @param int $post_id Artwork ID.
 * @return array
 */
function lumiera_artwork_data( $post_id = 0 ) {
	$post_id = $post_id ? (int) $post_id : (int) get_the_ID();

	return array(
		'year'             => (int) get_post_meta( $post_id, '_lumiera_year', true ),
		'width'            => (int) get_post_meta( $post_id, '_lumiera_width_cm', true ),
		'height'           => (int) get_post_meta( $post_id, '_lumiera_height_cm', true ),
		'depth'            => (int) get_post_meta( $post_id, '_lumiera_depth_cm', true ),
		'size_note'        => (string) get_post_meta( $post_id, '_lumiera_size_note', true ),
		'price'            => (int) get_post_meta( $post_id, '_lumiera_price_rub', true ),
		'price_on_request' => (bool) get_post_meta( $post_id, '_lumiera_price_on_request', true ),
		'status'           => (string) get_post_meta( $post_id, '_lumiera_status', true ),
		'inventory_no'     => (string) get_post_meta( $post_id, '_lumiera_inventory_no', true ),
		'framing'          => (string) get_post_meta( $post_id, '_lumiera_framing', true ),
		'caption_override' => (string) get_post_meta( $post_id, '_lumiera_caption_override', true ),
		'featured'         => (bool) get_post_meta( $post_id, '_lumiera_featured', true ),
		'demo'             => (bool) get_post_meta( $post_id, '_lumiera_demo', true ),
	);
}

/**
 * Return technique names for an artwork.
 *
 * @param int $post_id Artwork ID.
 * @return string
 */
function lumiera_artwork_technique( $post_id = 0 ) {
	$post_id = $post_id ? (int) $post_id : (int) get_the_ID();
	$terms   = get_the_terms( $post_id, 'technique' );

	if ( ! $terms || is_wp_error( $terms ) ) {
		return '';
	}

	return implode( ', ', wp_list_pluck( $terms, 'name' ) );
}

/**
 * Return a human-readable size string.
 *
 * @param int $post_id Artwork ID.
 * @return string
 */
function lumiera_artwork_size( $post_id = 0 ) {
	$data = lumiera_artwork_data( $post_id );

	if ( $data['width'] && $data['height'] ) {
		$size = $data['width'] . ' × ' . $data['height'];
		if ( $data['depth'] ) {
			$size .= ' × ' . $data['depth'];
		}
		return $size . ' см';
	}

	return $data['size_note'];
}

/**
 * Count published artworks per term, ignoring the stored term counts.
 *
 * Stored counts can lag behind edits made outside the admin UI, so the
 * catalogue recomputes them from the actual artwork/term relationships.
 * The optional tax query limits the set to works that also match the other
 * active filter, which gives facet-style numbers on the filter pills.
 *
 * @param string $taxonomy  Taxonomy to count.
 * @param array  $terms     Term objects to count.
 * @param array  $tax_query Extra tax query applied to the artwork set.
 * @return array<int,int> Counts keyed by term ID.
 */
function lumiera_gallery_term_counts( $taxonomy, $terms, $tax_query = array() ) {
	static $cache = array();

	$terms = array_filter( (array) $terms );
	if ( ! $terms ) {
		return array();
	}

	$key = $taxonomy . '|' . wp_json_encode( $tax_query ) . '|' . implode( ',', wp_list_pluck( $terms, 'term_id' ) );
	if ( isset( $cache[ $key ] ) ) {
		return $cache[ $key ];
	}

	$ids = get_posts( array(
		'post_type'           => 'artwork',
		'post_status'         => 'publish',
		'posts_per_page'      => -1,
		'fields'              => 'ids',
		'no_found_rows'       => true,
		'ignore_sticky_posts' => true,
		'tax_query'           => $tax_query, // phpcs:ignore WordPress.DB.SlowDBQuery.slow_db_query_tax_query
	) );

	$counts = array();
	foreach ( $terms as $term ) {
		$counts[ (int) $term->term_id ] = 0;
	}

	if ( $ids ) {
		$relations = wp_get_object_terms( $ids, $taxonomy, array( 'fields' => 'all_with_object_id' ) );
		if ( ! is_wp_error( $relations ) ) {
			foreach ( $relations as $relation ) {
				$term_id = (int) $relation->term_id;
				if ( isset( $counts[ $term_id ] ) ) {
					$counts[ $term_id ]++;
				}
			}
		}
	}

	$cache[ $key ] = $counts;
	return $counts;
}

/**
 * Return the price label.
 *
 * @param int $post_id Artwork ID.
 * @return string
 */
function lumiera_artwork_price( $post_id = 0 ) {
	$data = lumiera_artwork_data( $post_id );

	if ( $data['price_on_request'] || $data['price'] <= 0 ) {
		return 'Цена по запросу';
	}

	return number_format_i18n( $data['price'], 0 ) . ' ₽';
}

/**
 * Return the status label.
 *
 * @param int $post_id Artwork ID.
 * @return string
 */
function lumiera_artwork_status( $post_id = 0 ) {
	$data = lumiera_artwork_data( $post_id );

	$labels = array(
		'available'  => 'В наличии',
		'sold'       => 'Продано',
		'reserved'   => 'Зарезервировано',
		'commission' => 'Под заказ',
	);

	return $labels[ $data['status'] ] ?? '';
}

/**
 * Return caption parts: title, date/materials line.
 *
 * @param int $post_id Artwork ID.
 * @return array{title:string,meta:string}
 */
function lumiera_artwork_caption_parts( $post_id = 0 ) {
	$post_id = $post_id ? (int) $post_id : (int) get_the_ID();
	$data    = lumiera_artwork_data( $post_id );

	if ( $data['caption_override'] ) {
		return array(
			'title' => '«' . get_the_title( $post_id ) . '»',
			'meta'  => $data['caption_override'],
		);
	}

	$title = get_the_title( $post_id );
	$title = $title ? '«' . $title . '»' : 'Без названия';

	$meta = array();
	if ( $data['year'] ) {
		$meta[] = (string) $data['year'];
	}
	$technique = lumiera_artwork_technique( $post_id );
	if ( $technique ) {
		$meta[] = $technique;
	}
	$size = lumiera_artwork_size( $post_id );
	if ( $size ) {
		$meta[] = $size;
	}

	return array(
		'title' => $title,
		'meta'  => implode( '. ', $meta ),
	);
}

/**
 * Plain-text caption, used for alt text and forms.
 *
 * @param int $post_id Artwork ID.
 * @return string
 */
function lumiera_artwork_caption_plain( $post_id = 0 ) {
	$parts = lumiera_artwork_caption_parts( $post_id );
	$text  = trim( $parts['title'] . '. ' . $parts['meta'], ". \t\n\r\0\x0B" );
	return $text;
}

/**
 * Render the catalogue caption.
 *
 * @param int $post_id Artwork ID.
 */
function lumiera_artwork_caption( $post_id = 0 ) {
	$parts = lumiera_artwork_caption_parts( $post_id );
	?>
	<figcaption class="work-caption">
		<span class="work-caption__title"><?php echo esc_html( $parts['title'] ); ?></span>
		<?php if ( $parts['meta'] ) : ?>
			<span class="work-caption__meta"><?php echo esc_html( $parts['meta'] ); ?></span>
		<?php endif; ?>
	</figcaption>
	<?php
}

/**
 * Render an artwork image with a graceful placeholder fallback.
 *
 * @param int    $post_id Artwork ID.
 * @param string $size    Image size.
 * @param string $class   Image class.
 * @param bool   $eager   Load eagerly.
 * @return string
 */
function lumiera_artwork_image( $post_id = 0, $size = 'lumiera-card', $class = 'work-image', $eager = false ) {
	$post_id = $post_id ? (int) $post_id : (int) get_the_ID();
	$alt     = lumiera_artwork_caption_plain( $post_id );

	if ( has_post_thumbnail( $post_id ) ) {
		return get_the_post_thumbnail( $post_id, $size, array(
			'class'    => $class,
			'alt'      => $alt,
			'loading'  => $eager ? 'eager' : 'lazy',
			'decoding' => 'async',
		) );
	}

	$data   = lumiera_artwork_data( $post_id );
	$ratio  = ( $data['width'] && $data['height'] && $data['width'] > $data['height'] ) ? '3x2' : '4x5';
	$width  = '3x2' === $ratio ? 1500 : 1200;
	$height = '3x2' === $ratio ? 1000 : 1500;

	return sprintf(
		'<img src="%1$s" class="%2$s is-placeholder" alt="" width="%3$d" height="%4$d" loading="%5$s" decoding="async">',
		esc_url( LUMIERA_URI . '/assets/img/placeholder-' . $ratio . '.svg' ),
		esc_attr( $class ),
		$width,
		$height,
		$eager ? 'eager' : 'lazy'
	);
}

/**
 * Number of published artworks.
 *
 * @return int
 */
function lumiera_artwork_total() {
	$counts = wp_count_posts( 'artwork' );
	return isset( $counts->publish ) ? (int) $counts->publish : 0;
}

/**
 * First full-size artwork image URL.
 *
 * @param int $post_id Artwork ID.
 * @return string
 */
function lumiera_artwork_full_image( $post_id = 0 ) {
	$post_id = $post_id ? (int) $post_id : (int) get_the_ID();

	if ( ! has_post_thumbnail( $post_id ) ) {
		return '';
	}

	$src = wp_get_attachment_image_src( (int) get_post_thumbnail_id( $post_id ), 'lumiera-large' );
	return $src ? (string) $src[0] : '';
}

/**
 * First series name for an artwork, else the technique label.
 *
 * @param int $post_id Artwork ID.
 * @return string
 */
function lumiera_artwork_category( $post_id = 0 ) {
	$post_id = $post_id ? (int) $post_id : (int) get_the_ID();

	$terms = get_the_terms( $post_id, 'series' );
	if ( $terms && ! is_wp_error( $terms ) ) {
		return (string) $terms[0]->name;
	}

	return '';
}

/**
 * Collection theme names: series terms, with a fixed fallback set.
 *
 * @param int $limit Maximum names.
 * @return array
 */
function lumiera_about_themes( $limit = 4 ) {
	$themes = array();

	$terms = get_terms( array(
		'taxonomy'   => 'series',
		'hide_empty' => true,
		'number'     => (int) $limit,
	) );

	if ( ! is_wp_error( $terms ) ) {
		foreach ( $terms as $term ) {
			$themes[] = $term->name;
		}
	}

	if ( ! $themes ) {
		$themes = array( 'Пейзажи и море', 'Цветы и плоды', 'Животные', 'Символические образы' );
	}

	return $themes;
}

/**
 * Query featured works with a latest-works fallback.
 *
 * @param int $limit Number of works.
 * @return WP_Query
 */
function lumiera_get_featured_artworks( $limit = 4 ) {
	$args = array(
		'post_type'           => 'artwork',
		'post_status'         => 'publish',
		'posts_per_page'      => (int) $limit,
		'no_found_rows'       => true,
		'ignore_sticky_posts' => true,
		'meta_key'            => '_lumiera_featured',
		'meta_value'          => '1',
	);

	$query = new WP_Query( $args );

	if ( ! $query->have_posts() ) {
		$query = new WP_Query( array(
			'post_type'           => 'artwork',
			'post_status'         => 'publish',
			'posts_per_page'      => (int) $limit,
			'no_found_rows'       => true,
			'ignore_sticky_posts' => true,
		) );
	}

	return $query;
}

/**
 * Get the artwork for the hero section.
 *
 * @return WP_Post|null
 */
function lumiera_get_hero_artwork() {
	$query = lumiera_get_featured_artworks( 1 );
	return $query->have_posts() ? $query->posts[0] : null;
}

/**
 * Get the next exhibition (or the latest one).
 *
 * @return WP_Post|null
 */
function lumiera_get_upcoming_exhibition() {
	$today = current_time( 'Y-m-d' );

	$query = new WP_Query( array(
		'post_type'      => 'exhibition',
		'post_status'    => 'publish',
		'posts_per_page' => 1,
		'meta_key'       => '_lumiera_date_end',
		'orderby'        => 'meta_value',
		'order'          => 'ASC',
		'meta_query'     => array(
			array(
				'key'     => '_lumiera_date_end',
				'value'   => $today,
				'compare' => '>=',
				'type'    => 'DATE',
			),
		),
	) );

	if ( ! $query->have_posts() ) {
		$query = new WP_Query( array(
			'post_type'      => 'exhibition',
			'post_status'    => 'publish',
			'posts_per_page' => 1,
			'orderby'        => 'date',
			'order'          => 'DESC',
		) );
	}

	return $query->have_posts() ? $query->posts[0] : null;
}
