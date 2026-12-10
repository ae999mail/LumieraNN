<?php
/**
 * About teaser.
 *
 * @package Lumiera
 */

$lumiera_page = lumiera_page_by_slug( 'o-hudozhnike' );
if ( ! $lumiera_page ) {
	return;
}

$lumiera_text = $lumiera_page->post_excerpt;
if ( ! $lumiera_text ) {
	$lumiera_text = wp_trim_words( wp_strip_all_tags( strip_shortcodes( $lumiera_page->post_content ) ), 42 );
}

$lumiera_image = has_post_thumbnail( $lumiera_page )
	? get_the_post_thumbnail( $lumiera_page, 'lumiera-large', array( 'class' => 'about-image', 'loading' => 'lazy', 'decoding' => 'async' ) )
	: '';
?>
<section class="section about-teaser">
	<div class="container about-grid">
		<div class="about-media reveal">
			<?php if ( $lumiera_image ) : ?>
				<?php echo wp_kses_post( $lumiera_image ); ?>
			<?php else : ?>
				<img class="about-image is-placeholder" src="<?php echo esc_url( LUMIERA_URI . '/assets/img/placeholder-4x5.svg' ); ?>" alt="" width="1200" height="1500" loading="lazy" decoding="async">
			<?php endif; ?>
		</div>

		<div class="about-copy reveal">
			<p class="eyebrow">О художнике</p>
			<h2>Живопись как способ смотреть на мир</h2>
			<p class="lead"><?php echo esc_html( $lumiera_text ); ?></p>
			<ul class="about-list">
				<?php foreach ( lumiera_about_themes( 4 ) as $lumiera_theme ) : ?>
					<li><?php echo esc_html( $lumiera_theme ); ?></li>
				<?php endforeach; ?>
			</ul>
			<a class="link-arrow" href="<?php echo esc_url( get_permalink( $lumiera_page ) ); ?>">Читать о художнике <span class="arr">→</span></a>
		</div>
	</div>
</section>
