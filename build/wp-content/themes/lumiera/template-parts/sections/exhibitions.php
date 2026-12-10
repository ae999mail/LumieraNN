<?php
/**
 * Latest cultural diary entries for the front page.
 *
 * @package Lumiera
 */

$lumiera_news = new WP_Query( array(
	'post_type'           => 'exhibition',
	'post_status'         => 'publish',
	'posts_per_page'      => 3,
	'orderby'             => 'date',
	'order'               => 'DESC',
	'ignore_sticky_posts' => true,
	'no_found_rows'       => true,
) );

if ( ! $lumiera_news->have_posts() ) {
	return;
}

$lumiera_archive = get_post_type_archive_link( 'exhibition' );
?>
<section class="exhibition-strip news-strip">
	<div class="container">
		<div class="section-head reveal">
			<div>
				<p class="eyebrow">Культурный дневник</p>
				<h2>Город, искусство, Lumiera</h2>
			</div>
			<?php if ( $lumiera_archive ) : ?>
				<a class="link-arrow" href="<?php echo esc_url( $lumiera_archive ); ?>">Все новости <span class="arr">→</span></a>
			<?php endif; ?>
		</div>

		<div class="news-grid">
			<?php
			while ( $lumiera_news->have_posts() ) :
				$lumiera_news->the_post();
				$lumiera_type = get_post_meta( get_the_ID(), '_lumiera_type', true );
				?>
				<article <?php post_class( 'news-teaser reveal' ); ?>>
					<?php if ( has_post_thumbnail() ) : ?>
						<a class="news-teaser__media" href="<?php the_permalink(); ?>" aria-label="<?php echo esc_attr( 'Читать: ' . get_the_title() ); ?>">
							<?php the_post_thumbnail( 'lumiera-card', array( 'loading' => 'lazy' ) ); ?>
						</a>
					<?php endif; ?>
					<div class="news-teaser__body">
						<p class="news-card__meta"><?php echo esc_html( $lumiera_type ? $lumiera_type : 'Новость' ); ?> · <?php echo esc_html( get_the_date( 'j F Y' ) ); ?></p>
						<h3 class="news-teaser__title"><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h3>
						<div class="news-teaser__excerpt entry-content"><?php the_excerpt(); ?></div>
						<a class="link-arrow" href="<?php the_permalink(); ?>">Читать <span class="arr">→</span></a>
					</div>
				</article>
			<?php endwhile; ?>
		</div>
	</div>
</section>
<?php
wp_reset_postdata();
