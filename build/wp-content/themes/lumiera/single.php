<?php
/**
 * Single post.
 *
 * @package Lumiera
 */

get_header();
?>
<main id="main" class="site-main">
	<?php while ( have_posts() ) : the_post(); ?>
		<article <?php post_class( 'page-article' ); ?>>
			<header class="page-hero">
				<div class="container">
					<p class="eyebrow"><?php echo esc_html( get_the_date( 'j F Y' ) ); ?></p>
					<h1><?php the_title(); ?></h1>
				</div>
			</header>

			<section class="section section--tight">
				<div class="container">
					<div class="content-wrap entry-content reveal">
						<?php the_content(); ?>
					</div>
				</div>
			</section>
		</article>
	<?php endwhile; ?>
</main>
<?php
get_footer();
