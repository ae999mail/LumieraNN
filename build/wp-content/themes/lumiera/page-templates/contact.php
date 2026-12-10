<?php
/**
 * Template Name: Контакты
 *
 * @package Lumiera
 */

get_header();

while ( have_posts() ) :
	the_post();

	$lumiera_tg    = lumiera_option( 'telegram', '' );
	$lumiera_email = lumiera_option( 'email', '' );
	$lumiera_phone = lumiera_option( 'phone', '' );
	?>
	<main id="main" class="site-main">
		<header class="page-hero">
			<div class="container">
				<p class="eyebrow">Контакты</p>
				<h1><?php the_title(); ?></h1>
				<p class="lead">Напишите, если хотите приобрести работу, заказать картину или просто спросить о живописи.</p>
			</div>
		</header>

		<section class="section section--tight">
			<div class="container contact-strip">
				<div class="reveal">
					<div class="contact-tile">
						<?php if ( $lumiera_email ) : ?>
							<span class="label">E-mail</span>
							<a class="big" href="mailto:<?php echo esc_attr( $lumiera_email ); ?>"><?php echo esc_html( $lumiera_email ); ?></a>
						<?php endif; ?>

						<?php if ( $lumiera_phone ) : ?>
							<span class="label">Телефон</span>
							<a class="big" href="tel:<?php echo esc_attr( preg_replace( '/[^0-9+]/', '', $lumiera_phone ) ); ?>"><?php echo esc_html( $lumiera_phone ); ?></a>
						<?php endif; ?>

						<?php if ( $lumiera_tg ) : ?>
							<a class="tg" href="<?php echo esc_url( $lumiera_tg ); ?>" target="_blank" rel="noopener">telegram</a>
						<?php endif; ?>

						<p class="contact-note">Заявку можно оставить и в форме рядом.</p>
					</div>

					<div class="entry-content" style="margin-top:24px">
						<?php the_content(); ?>
					</div>
				</div>

				<div class="reveal" id="form">
					<div class="form-wrap">
						<?php if ( lumiera_forms_paused() ) : ?>
							<?php echo lumiera_forms_paused_note(); // phpcs:ignore WordPress.Security.EscapeOutput ?>
						<?php else : ?>
							<h3>Оставить заявку</h3>
							<p class="form-intro">Напишите, что вас интересует: покупка работы, портрет или картина на заказ.</p>
							<?php echo lumiera_form_shortcode( 'contact' ); // phpcs:ignore WordPress.Security.EscapeOutput ?>
						<?php endif; ?>
					</div>
				</div>
			</div>
		</section>
	</main>
	<?php
endwhile;

get_footer();
