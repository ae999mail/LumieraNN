<?php
/**
 * Artwork card.
 *
 * Variants:
 *  - "grid"    — masonry catalogue card with hover caption + lightbox zoom.
 *  - "related" — related-work tile on the single artwork page.
 *
 * @package Lumiera
 */

$lumiera_variant = isset( $args['variant'] ) ? (string) $args['variant'] : 'grid';

$lumiera_id    = (int) get_the_ID();
$lumiera_title = get_the_title( $lumiera_id );
$lumiera_cat   = lumiera_artwork_category( $lumiera_id );
$lumiera_full  = lumiera_artwork_full_image( $lumiera_id );

if ( 'related' === $lumiera_variant ) :
	?>
	<a class="related-card" href="<?php the_permalink( $lumiera_id ); ?>">
		<?php echo lumiera_artwork_image( $lumiera_id, 'lumiera-card', 'related-image' ); ?>
		<span class="t"><?php echo esc_html( $lumiera_title ); ?></span>
	</a>
	<?php
	return;
endif;
?>
<article class="work-card" data-full="<?php echo esc_url( $lumiera_full ); ?>" data-title="<?php echo esc_attr( $lumiera_title ); ?>" data-catname="<?php echo esc_attr( $lumiera_cat ); ?>" data-cat="<?php echo esc_attr( sanitize_title( $lumiera_cat ) ); ?>" data-href="<?php echo esc_url( get_permalink( $lumiera_id ) ); ?>">
	<a class="work-link" href="<?php the_permalink( $lumiera_id ); ?>">
		<?php echo lumiera_artwork_image( $lumiera_id, 'lumiera-card', 'work-image' ); ?>
		<span class="work-cap">
			<?php if ( $lumiera_cat ) : ?>
				<span class="cat"><?php echo esc_html( $lumiera_cat ); ?></span>
			<?php endif; ?>
			<span class="title"><?php echo esc_html( $lumiera_title ); ?></span>
		</span>
	</a>
	<button class="zoom" type="button" data-zoom aria-label="Увеличить: <?php echo esc_attr( $lumiera_title ); ?>">
		<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5M11 8.5v5M8.5 11h5"/></svg>
	</button>
</article>
