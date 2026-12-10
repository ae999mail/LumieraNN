<?php
/**
 * Commission band.
 *
 * @package Lumiera
 */

$lumiera_commission = get_page_by_path( 'zakaz-portreta' );
$lumiera_url        = $lumiera_commission ? get_permalink( $lumiera_commission ) : home_url( '/zakaz-portreta/' );
$lumiera_archive    = get_post_type_archive_link( 'artwork' );
?>
<section class="section band">
	<div class="container">
		<div class="reveal">
			<p class="eyebrow">На заказ</p>
			<h2>Картина, которой ещё нет</h2>
			<p class="lead band-lead">Портрет по фотографии, пейзаж по вашему сюжету, работа в подарок или в интерьер. Обсудим идею, размер и сроки — от первого эскиза до готовой картины.</p>
		</div>

		<div class="steps reveal">
			<div class="step">
				<span class="num">01</span>
				<h3>Разговор</h3>
				<p>Обсуждаем идею, настроение, размер и место, где будет висеть картина.</p>
			</div>
			<div class="step">
				<span class="num">02</span>
				<h3>Эскиз</h3>
				<p>Согласовываем композицию и цветовую гамму до начала работы.</p>
			</div>
			<div class="step">
				<span class="num">03</span>
				<h3>Картина</h3>
				<p>Пишу работу вручную и передаю вам готовое полотно.</p>
			</div>
		</div>

		<div class="band-actions reveal">
			<a class="btn btn-light" href="<?php echo esc_url( $lumiera_url ); ?>">Обсудить заказ <span class="arr">→</span></a>
			<?php if ( $lumiera_archive ) : ?>
				<a class="btn btn-outline-light" href="<?php echo esc_url( $lumiera_archive ); ?>">Посмотреть работы</a>
			<?php endif; ?>
		</div>
	</div>
</section>
