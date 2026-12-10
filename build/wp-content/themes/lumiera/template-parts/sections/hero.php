<?php
/**
 * Home hero.
 *
 * @package Lumiera
 */

$lumiera_hero     = lumiera_get_hero_artwork();
$lumiera_hero_id  = $lumiera_hero ? (int) $lumiera_hero->ID : 0;
$lumiera_archive  = get_post_type_archive_link( 'artwork' );
$lumiera_about    = lumiera_page_by_slug( 'o-hudozhnike' );
$lumiera_about_url = $lumiera_about ? get_permalink( $lumiera_about ) : home_url( '/o-hudozhnike/' );
$lumiera_lead     = lumiera_option( 'hero_note', 'Картины о свете, цвете и тишине: море и горы, цветы и плоды, животные и символические образы — написаны вручную.' );
$lumiera_total    = lumiera_artwork_total();
?>
<section class="hero">
	<div class="container hero-grid">
		<div class="hero-copy reveal">
			<p class="eyebrow">Художник · Живопись</p>
			<h1>Марина<br><em>Еремина</em></h1>
			<p class="lead"><?php echo esc_html( $lumiera_lead ); ?></p>
			<div class="hero-actions">
				<?php if ( $lumiera_archive ) : ?>
					<a class="btn" href="<?php echo esc_url( $lumiera_archive ); ?>">Смотреть галерею <span class="arr">→</span></a>
				<?php endif; ?>
				<a class="btn btn-ghost" href="<?php echo esc_url( $lumiera_about_url ); ?>">О художнике</a>
			</div>
			<div class="hero-meta">
				<?php if ( $lumiera_total ) : ?>
					<span><strong><?php echo esc_html( number_format_i18n( $lumiera_total ) ); ?></strong>работ в галерее</span>
				<?php endif; ?>
				<span><strong>100%</strong>авторская живопись</span>
			</div>
		</div>

		<div class="hero-art reveal">
			<?php if ( $lumiera_hero_id ) : ?>
				<a class="hero-frame" href="<?php echo esc_url( get_permalink( $lumiera_hero_id ) ); ?>">
					<?php echo lumiera_artwork_image( $lumiera_hero_id, 'lumiera-large', 'hero-image', true ); ?>
				</a>
				<p class="hero-caption">
					<span><?php echo esc_html( lumiera_artwork_caption_parts( $lumiera_hero_id )['title'] ); ?></span>
					<a href="<?php echo esc_url( get_permalink( $lumiera_hero_id ) ); ?>">Смотреть работу</a>
				</p>
			<?php else : ?>
				<span class="hero-frame">
					<img class="hero-image is-placeholder" src="<?php echo esc_url( LUMIERA_URI . '/assets/img/placeholder-4x5.svg' ); ?>" alt="" width="1200" height="1500" loading="eager" decoding="async">
				</span>
			<?php endif; ?>
		</div>
	</div>
</section>
