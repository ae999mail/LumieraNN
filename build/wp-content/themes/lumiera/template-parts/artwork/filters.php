<?php
/**
 * Catalogue filters.
 *
 * @package Lumiera
 */

$lumiera_base = get_post_type_archive_link( 'artwork' );

if ( ! $lumiera_base ) {
	return;
}

// hide_empty is false so newly used techniques appear at once; zero-count
// pills are filtered out below using freshly computed numbers.
$lumiera_series     = get_terms( array( 'taxonomy' => 'series', 'hide_empty' => false ) );
$lumiera_techniques = get_terms( array( 'taxonomy' => 'technique', 'hide_empty' => false ) );
$lumiera_series     = is_wp_error( $lumiera_series ) ? array() : $lumiera_series;
$lumiera_techniques = is_wp_error( $lumiera_techniques ) ? array() : $lumiera_techniques;

$lumiera_current = array(
	'series'    => isset( $_GET['series'] ) ? sanitize_title( wp_unslash( $_GET['series'] ) ) : '',
	'technique' => isset( $_GET['technique'] ) ? sanitize_title( wp_unslash( $_GET['technique'] ) ) : '',
	'status'    => isset( $_GET['status'] ) ? sanitize_key( wp_unslash( $_GET['status'] ) ) : '',
	'sort'      => isset( $_GET['sort'] ) ? sanitize_key( wp_unslash( $_GET['sort'] ) ) : 'title',
);

// On a taxonomy archive (/serii/animals/) the active filter comes from the
// queried term rather than the query string.
$lumiera_queried_term = is_tax() ? get_queried_object() : null;
if ( $lumiera_queried_term instanceof WP_Term ) {
	if ( 'series' === $lumiera_queried_term->taxonomy && '' === $lumiera_current['series'] ) {
		$lumiera_current['series'] = $lumiera_queried_term->slug;
	}
	if ( 'technique' === $lumiera_queried_term->taxonomy && '' === $lumiera_current['technique'] ) {
		$lumiera_current['technique'] = $lumiera_queried_term->slug;
	}
}

// Each pill group ignores its own filter but respects the other one, so the
// number on a pill equals what clicking it shows.
$lumiera_series_query    = array();
$lumiera_technique_query = array();

if ( '' !== $lumiera_current['series'] ) {
	$lumiera_series_query[] = array(
		'taxonomy' => 'series',
		'field'    => 'slug',
		'terms'    => $lumiera_current['series'],
	);
}

if ( '' !== $lumiera_current['technique'] ) {
	$lumiera_technique_query[] = array(
		'taxonomy' => 'technique',
		'field'    => 'slug',
		'terms'    => $lumiera_current['technique'],
	);
}

$lumiera_series_counts    = lumiera_gallery_term_counts( 'series', $lumiera_series, $lumiera_technique_query );
$lumiera_technique_counts = lumiera_gallery_term_counts( 'technique', $lumiera_techniques, $lumiera_series_query );
$lumiera_total            = (int) wp_count_posts( 'artwork' )->publish;

$lumiera_build_url = static function ( $taxonomy, $slug ) use ( $lumiera_base, $lumiera_current ) {
	$args = $lumiera_current;
	$args[ $taxonomy ] = $slug;
	$args = array_filter( $args, static function ( $value ) {
		return '' !== $value;
	} );
	return add_query_arg( $args, $lumiera_base );
};

$lumiera_without = static function ( $key ) use ( $lumiera_current ) {
	$args = $lumiera_current;
	unset( $args[ $key ] );
	return array_filter( $args, static function ( $value ) {
		return '' !== $value;
	} );
};
?>
<div class="gallery-head">
	<div class="filters" role="group" aria-label="Фильтр по сериям и техникам">
		<a class="filter<?php echo '' === $lumiera_current['series'] && '' === $lumiera_current['technique'] ? ' is-active' : ''; ?>" href="<?php echo esc_url( add_query_arg( array(), $lumiera_base ) ); ?>">Все <span class="count"><?php echo esc_html( number_format_i18n( $lumiera_total ) ); ?></span></a>
		<?php
		foreach ( $lumiera_series as $lumiera_term ) :
			$lumiera_count = isset( $lumiera_series_counts[ $lumiera_term->term_id ] ) ? (int) $lumiera_series_counts[ $lumiera_term->term_id ] : 0;
			if ( ! $lumiera_count && $lumiera_current['series'] !== $lumiera_term->slug ) {
				continue;
			}
			?>
			<a class="filter<?php echo $lumiera_current['series'] === $lumiera_term->slug ? ' is-active' : ''; ?>" href="<?php echo esc_url( $lumiera_build_url( 'series', $lumiera_term->slug ) ); ?>"><?php echo esc_html( $lumiera_term->name ); ?> <span class="count"><?php echo esc_html( number_format_i18n( $lumiera_count ) ); ?></span></a>
		<?php endforeach; ?>
		<?php
		foreach ( $lumiera_techniques as $lumiera_term ) :
			$lumiera_count = isset( $lumiera_technique_counts[ $lumiera_term->term_id ] ) ? (int) $lumiera_technique_counts[ $lumiera_term->term_id ] : 0;
			if ( ! $lumiera_count && $lumiera_current['technique'] !== $lumiera_term->slug ) {
				continue;
			}
			?>
			<a class="filter filter--ghost<?php echo $lumiera_current['technique'] === $lumiera_term->slug ? ' is-active' : ''; ?>" href="<?php echo esc_url( $lumiera_build_url( 'technique', $lumiera_term->slug ) ); ?>"><?php echo esc_html( $lumiera_term->name ); ?> <span class="count"><?php echo esc_html( number_format_i18n( $lumiera_count ) ); ?></span></a>
		<?php endforeach; ?>
	</div>

	<div class="gallery-tools">
		<form class="sort-form" method="get" action="<?php echo esc_url( $lumiera_base ); ?>">
			<?php foreach ( array( 'series', 'technique', 'status' ) as $lumiera_key ) : ?>
				<?php if ( $lumiera_current[ $lumiera_key ] ) : ?>
					<input type="hidden" name="<?php echo esc_attr( $lumiera_key ); ?>" value="<?php echo esc_attr( $lumiera_current[ $lumiera_key ] ); ?>">
				<?php endif; ?>
			<?php endforeach; ?>
			<label>
				<span class="screen-reader-text">Сортировка</span>
				<select name="sort" data-sort-select>
					<option value="title"<?php selected( $lumiera_current['sort'], 'title' ); ?>>По названию</option>
					<option value="year_desc"<?php selected( $lumiera_current['sort'], 'year_desc' ); ?>>Сначала новые</option>
					<option value="year_asc"<?php selected( $lumiera_current['sort'], 'year_asc' ); ?>>Сначала ранние</option>
					<option value="price_asc"<?php selected( $lumiera_current['sort'], 'price_asc' ); ?>>Цена: по возрастанию</option>
					<option value="price_desc"<?php selected( $lumiera_current['sort'], 'price_desc' ); ?>>Цена: по убыванию</option>
				</select>
			</label>
			<noscript><button type="submit" class="btn btn-small btn-ghost">Применить</button></noscript>
		</form>
		<span class="gallery-count" id="gallery-visible">Показано: <?php echo esc_html( lumiera_artwork_count_label( (int) $GLOBALS['wp_query']->found_posts ) ); ?></span>
	</div>
</div>
