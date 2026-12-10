<?php
/**
 * Template Name: Заказ портрета
 *
 * @package Lumiera
 */

get_header();

while ( have_posts() ) :
	the_post();

	$lumiera_requested = lumiera_requested_artwork();
	?>
	<main id="main" class="site-main">
		<header class="page-hero">
			<div class="container">
				<p class="eyebrow">Заказ</p>
				<h1><?php the_title(); ?></h1>
			</div>
		</header>

		<section class="section section--tight">
			<div class="container two-col">
				<div class="entry-content prose reveal" style="max-width:none">
					<?php the_content(); ?>
				</div>

				<div class="reveal" id="form">
					<div class="form-wrap">
						<?php if ( lumiera_forms_paused() ) : ?>
							<?php echo lumiera_forms_paused_note(); // phpcs:ignore WordPress.Security.EscapeOutput ?>
						<?php else : ?>
							<h3>Оставить заявку</h3>
							<p class="form-intro">Напишите, что вас интересует: покупка работы, портрет или картина на заказ.</p>

							<?php if ( $lumiera_requested instanceof WP_Post ) : ?>
								<p class="work-chip">Работа: <b>«<?php echo esc_html( get_the_title( $lumiera_requested ) ); ?>»</b></p>
							<?php endif; ?>

							<?php echo lumiera_form_shortcode( 'commission' ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
						<?php endif; ?>
					</div>
				</div>
			</div>
		</section>
	</main>
	<?php
endwhile;

get_footer();
