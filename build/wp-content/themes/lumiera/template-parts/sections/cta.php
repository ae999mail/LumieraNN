<?php
/**
 * Commission call to action.
 *
 * @package Lumiera
 */

$lumiera_commission = get_page_by_path( 'zakaz-portreta' );
$lumiera_url        = $lumiera_commission ? get_permalink( $lumiera_commission ) : home_url( '/zakaz-portreta/' );
?>
<section class="section cta">
	<div class="container cta__inner">
		<?php lumiera_section_label( '04', 'Заказ' ); ?>
		<h2 class="cta__title">Портрет по вашему замыслу</h2>
		<p class="cta__text">Расскажите об идее — обсудим формат, сроки и стоимость. Работа создаётся вручную, с вниманием к деталям и вашему пространству.</p>
		<a class="btn btn--solid" href="<?php echo esc_url( $lumiera_url ); ?>">Обсудить заказ <span aria-hidden="true">→</span></a>
	</div>
</section>
