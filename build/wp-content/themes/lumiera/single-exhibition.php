<?php
/**
 * Single cultural diary entry.
 *
 * The internal post type remains `exhibition` for backwards compatibility.
 *
 * @package Lumiera
 */

get_header();

while ( have_posts() ) :
	the_post();

	$lumiera_venue   = get_post_meta( get_the_ID(), '_lumiera_venue', true );
	$lumiera_city    = get_post_meta( get_the_ID(), '_lumiera_city', true );
	$lumiera_type    = get_post_meta( get_the_ID(), '_lumiera_type', true );
	$lumiera_dates   = lumiera_exhibition_dates( get_the_ID() );
	$lumiera_link    = get_post_meta( get_the_ID(), '_lumiera_link', true );
	$lumiera_archive = get_post_type_archive_link( 'exhibition' );
	?>
	<main id="main" class="site-main">
		<article <?php post_class( 'page-article news-article' ); ?>>
			<header class="page-hero">
				<div class="container">
					<p class="eyebrow"><?php echo esc_html( $lumiera_type ? $lumiera_type : 'Культурный дневник' ); ?></p>
					<h1><?php the_title(); ?></h1>
					<p class="exhibition-meta">Опубликовано <time datetime="<?php echo esc_attr( get_the_date( 'c' ) ); ?>"><?php echo esc_html( get_the_date( 'j F Y' ) ); ?></time></p>
				</div>
			</header>

			<section class="section section--tight">
				<div class="container">
					<?php if ( has_post_thumbnail() ) : ?>
						<figure class="news-article__image reveal">
							<?php the_post_thumbnail( 'lumiera-large', array( 'loading' => 'eager' ) ); ?>
							<?php $lumiera_caption = get_the_post_thumbnail_caption(); ?>
							<?php if ( $lumiera_caption ) : ?>
								<figcaption><?php echo esc_html( $lumiera_caption ); ?></figcaption>
							<?php endif; ?>
						</figure>
					<?php endif; ?>

					<div class="content-wrap entry-content reveal">
						<?php if ( $lumiera_venue || $lumiera_city || $lumiera_dates ) : ?>
							<p class="exhibition-meta"><?php echo esc_html( implode( ' · ', array_filter( array( $lumiera_dates, implode( ', ', array_filter( array( $lumiera_venue, $lumiera_city ) ) ) ) ) ) ); ?></p>
						<?php endif; ?>

						<?php the_content(); ?>

						<?php if ( $lumiera_link ) : ?>
							<p><a class="link-arrow" href="<?php echo esc_url( $lumiera_link ); ?>" rel="noopener" target="_blank">Источник и подробности <span class="arr">→</span></a></p>
						<?php endif; ?>

						<?php if ( $lumiera_archive ) : ?>
							<p><a class="link-arrow" href="<?php echo esc_url( $lumiera_archive ); ?>">Все записи дневника <span class="arr">→</span></a></p>
						<?php endif; ?>
					</div>
				</div>
			</section>
		</article>
	</main>
	<?php
endwhile;

get_footer();
