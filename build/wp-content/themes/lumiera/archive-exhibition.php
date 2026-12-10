<?php
/**
 * Cultural diary archive.
 *
 * The internal post type remains `exhibition` for backwards compatibility.
 *
 * @package Lumiera
 */

get_header();
?>
<main id="main" class="site-main archive-exhibitions archive-news">
	<header class="page-hero">
		<div class="container">
			<div class="reveal">
				<p class="eyebrow">Lumiera · культура</p>
				<h1>Культурный дневник</h1>
				<p class="lead">Выставки, музеи и события культурной жизни города, а также новости художницы и проекта Lumiera.</p>
			</div>
		</div>
	</header>

	<section class="section section--tight">
		<div class="container">
			<?php if ( have_posts() ) : ?>
				<div class="news-list reveal">
					<?php
					while ( have_posts() ) :
						the_post();
						$lumiera_venue     = get_post_meta( get_the_ID(), '_lumiera_venue', true );
						$lumiera_city      = get_post_meta( get_the_ID(), '_lumiera_city', true );
						$lumiera_type      = get_post_meta( get_the_ID(), '_lumiera_type', true );
						$lumiera_dates     = lumiera_exhibition_dates( get_the_ID() );
						$lumiera_place     = implode( ', ', array_filter( array( $lumiera_venue, $lumiera_city ) ) );
						$lumiera_has_image = has_post_thumbnail();
						?>
						<article <?php post_class( 'news-card' . ( $lumiera_has_image ? '' : ' news-card--no-image' ) ); ?>>
							<?php if ( $lumiera_has_image ) : ?>
								<a class="news-card__media" href="<?php the_permalink(); ?>" aria-label="<?php echo esc_attr( 'Читать: ' . get_the_title() ); ?>">
									<?php the_post_thumbnail( 'lumiera-card', array( 'loading' => 'lazy' ) ); ?>
								</a>
							<?php endif; ?>

							<div class="news-card__content">
								<div class="news-card__meta">
									<span><?php echo esc_html( $lumiera_type ? $lumiera_type : 'Новость' ); ?></span>
									<time datetime="<?php echo esc_attr( get_the_date( 'c' ) ); ?>"><?php echo esc_html( get_the_date( 'j F Y' ) ); ?></time>
								</div>
								<h2 class="news-card__title"><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h2>
								<?php if ( $lumiera_place || $lumiera_dates ) : ?>
									<p class="news-card__details"><?php echo esc_html( implode( ' · ', array_filter( array( $lumiera_dates, $lumiera_place ) ) ) ); ?></p>
								<?php endif; ?>
								<div class="news-card__excerpt entry-content"><?php the_excerpt(); ?></div>
								<a class="link-arrow" href="<?php the_permalink(); ?>">Читать новость <span class="arr">→</span></a>
							</div>
						</article>
					<?php endwhile; ?>
				</div>

				<?php lumiera_pagination(); ?>
			<?php else : ?>
				<div class="empty-state">
					<p class="empty-state__title">В дневнике пока нет записей</p>
					<p>Скоро здесь появятся новости о выставках, музеях, событиях города и Lumiera.</p>
				</div>
			<?php endif; ?>
		</div>
	</section>
</main>
<?php
get_footer();
