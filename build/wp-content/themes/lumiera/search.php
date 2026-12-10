<?php
/**
 * Search results.
 *
 * @package Lumiera
 */

get_header();
?>
<main id="main" class="site-main">
	<header class="page-hero">
		<div class="container">
			<p class="eyebrow">Поиск</p>
			<h1>Результаты: «<?php echo esc_html( get_search_query() ); ?>»</h1>
		</div>
	</header>

	<section class="section section--tight">
		<div class="container">
			<div class="content-wrap reveal">
				<?php if ( have_posts() ) : ?>
					<div class="post-list">
						<?php while ( have_posts() ) : the_post(); ?>
							<article <?php post_class( 'post-list__item' ); ?>>
								<h2 class="post-list__title"><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h2>
								<div class="entry-content"><?php the_excerpt(); ?></div>
							</article>
						<?php endwhile; ?>
					</div>
					<?php lumiera_pagination(); ?>
				<?php else : ?>
					<p class="lead">По этому запросу ничего не нашлось. Попробуйте другой запрос.</p>
					<?php get_search_form(); ?>
				<?php endif; ?>
			</div>
		</div>
	</section>
</main>
<?php
get_footer();
