<?php
/**
 * Featured works.
 *
 * @package Lumiera
 */

$lumiera_query   = lumiera_get_featured_artworks( 5 );
$lumiera_archive = get_post_type_archive_link( 'artwork' );

if ( ! $lumiera_query->have_posts() ) {
	return;
}
?>
<section class="section">
	<div class="container">
		<div class="section-head reveal">
			<div>
				<p class="eyebrow">Избранное</p>
				<h2>Работы, с которых хочется начать</h2>
			</div>
			<?php if ( $lumiera_archive ) : ?>
				<a class="link-arrow" href="<?php echo esc_url( $lumiera_archive ); ?>">Вся галерея <span class="arr">→</span></a>
			<?php endif; ?>
		</div>

		<div class="feat-grid<?php echo 5 === (int) $lumiera_query->post_count ? ' feat-grid--5' : ''; ?>">
			<?php
			$lumiera_i = 0;
			while ( $lumiera_query->have_posts() ) :
				$lumiera_query->the_post();
				$lumiera_i++;

				$lumiera_id      = (int) get_the_ID();
				$lumiera_title   = get_the_title( $lumiera_id );
				$lumiera_cat     = lumiera_artwork_category( $lumiera_id );
				$lumiera_full    = lumiera_artwork_full_image( $lumiera_id );
				?>
				<a class="feat reveal<?php echo 1 === $lumiera_i ? ' is-eager' : ''; ?>" href="<?php the_permalink( $lumiera_id ); ?>" data-full="<?php echo esc_url( $lumiera_full ); ?>" data-title="<?php echo esc_attr( $lumiera_title ); ?>" data-catname="<?php echo esc_attr( $lumiera_cat ); ?>" data-href="<?php echo esc_url( get_permalink( $lumiera_id ) ); ?>">
					<?php echo lumiera_artwork_image( $lumiera_id, 'lumiera-card', 'feat-image', 1 === $lumiera_i ); ?>
					<span class="feat-cap">
						<?php if ( $lumiera_cat ) : ?>
							<span class="cat"><?php echo esc_html( $lumiera_cat ); ?></span>
						<?php endif; ?>
						<span class="title"><?php echo esc_html( $lumiera_title ); ?></span>
					</span>
				</a>
			<?php
			endwhile;
			wp_reset_postdata();
			?>
		</div>
	</div>
</section>
