<?php
/**
 * Template Name: О художнике
 *
 * @package Lumiera
 */

get_header();

while ( have_posts() ) :
	the_post();

	$lumiera_image = has_post_thumbnail()
		? get_the_post_thumbnail( null, 'lumiera-large', array( 'class' => 'about-page__image', 'loading' => 'lazy', 'decoding' => 'async' ) )
		: '';
	?>
	<main id="main" class="site-main">
		<header class="page-hero">
			<div class="container">
				<p class="eyebrow">О художнике</p>
				<h1><?php the_title(); ?></h1>
			</div>
		</header>

		<section class="section section--tight">
			<div class="container <?php echo $lumiera_image ? 'about-layout' : 'content-wrap'; ?>">
				<div class="entry-content prose reveal">
					<?php the_content(); ?>

					<?php if ( $lumiera_image ) : ?>
						<p class="prose-caption">Живопись Марины Ереминой · Lumiera</p>
					<?php endif; ?>
				</div>

				<?php if ( $lumiera_image ) : ?>
					<aside class="about-side reveal">
						<figure class="img-frame">
							<?php echo wp_kses_post( $lumiera_image ); ?>
						</figure>
						<p class="cap">Фактура живописи · Марина Еремина</p>
					</aside>
				<?php endif; ?>
			</div>
		</section>
	</main>
	<?php
endwhile;

get_footer();
