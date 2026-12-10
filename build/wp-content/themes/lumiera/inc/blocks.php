<?php
/**
 * Block patterns.
 *
 * @package Lumiera
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'init', 'lumiera_register_patterns' );

/**
 * Register the theme pattern category and a CTA pattern.
 */
function lumiera_register_patterns() {
	if ( ! function_exists( 'register_block_pattern' ) ) {
		return;
	}

	register_block_pattern_category( 'lumiera', array(
		'label' => 'Lumiera',
	) );

	register_block_pattern( 'lumiera/cta', array(
		'title'      => 'Блок «Заказать работу»',
		'categories' => array( 'lumiera' ),
		'content'    => '<!-- wp:group {"className":"pattern-cta","layout":{"type":"constrained"}} -->'
			. '<div class="wp-block-group pattern-cta">'
			. '<!-- wp:paragraph {"className":"eyebrow"} --><p class="eyebrow">На заказ</p><!-- /wp:paragraph -->'
			. '<!-- wp:heading --><h2 class="wp-block-heading">Картина, которой ещё нет</h2><!-- /wp:heading -->'
			. '<!-- wp:paragraph --><p>Портрет по фотографии, пейзаж по вашему сюжету, работа в подарок или в интерьер.</p><!-- /wp:paragraph -->'
			. '<!-- wp:buttons --><div class="wp-block-buttons"><!-- wp:button {"className":"is-classic"} -->'
			. '<div class="wp-block-button is-classic"><a class="wp-block-button__link wp-element-button" href="/zakaz-portreta/">Обсудить заказ</a></div>'
			. '<!-- /wp:button --></div><!-- /wp:buttons -->'
			. '</div><!-- /wp:group -->',
	) );
}
