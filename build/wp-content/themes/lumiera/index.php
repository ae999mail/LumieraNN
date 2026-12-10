<?php
/**
 * Fallback template.
 *
 * @package Lumiera
 */

get_header();
?>
<main id="main" class="site-main">
	<section class="page-hero">
		<div class="container">
			<?php if ( is_home() && ! is_front_page() ) : ?>
				<p class="eyebrow">Журнал</p>
				<h1>Записи</h1>
			<?php else : ?>
				<p class="eyebrow">Lumiera</p>
				<h1>Записи</h1>
			<?php endif; ?>
		</div>
	</header>

	<section class="section section--tight">
		<div class="container">
			<div class="content-wrap reveal">
				<?php if ( have_posts() ) : ?>
					<div class="post-list">
						<?php while ( have_posts() ) : the_post(); ?>
							<article id="post-<?php the_ID(); ?>" <?php post_class( 'post-list__item' ); ?>>
								<h2 class="post-list__title"><a href="<?php the_permalink(); ?>"><?php the_title(); ?></a></h2>
								<div class="entry-content"><?php the_excerpt(); ?></div>
							</article>
						<?php endwhile; ?>
					</div>

					<?php lumiera_pagination(); ?>
				<?php else : ?>
					<p class="lead">Здесь пока нет записей.</p>
				<?php endif; ?>
			</div>
		</div>
	</section>
</main>
<?php
get_footer();
