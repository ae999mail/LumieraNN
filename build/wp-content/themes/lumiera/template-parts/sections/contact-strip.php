<?php
/**
 * Contact strip (home).
 *
 * @package Lumiera
 */

$lumiera_contact_page = lumiera_page_by_slug( 'kontakty' );
$lumiera_contact_url  = $lumiera_contact_page ? get_permalink( $lumiera_contact_page ) : home_url( '/kontakty/' );

$lumiera_items = lumiera_contact_items();

$lumiera_tg    = lumiera_option( 'telegram', '' );
$lumiera_email = lumiera_option( 'email', '' );
$lumiera_phone = lumiera_option( 'phone', '' );

$lumiera_big_label = '';
$lumiera_big_url   = '';
if ( $lumiera_tg ) {
	$lumiera_big_label = 'Telegram';
	$lumiera_big_url   = $lumiera_tg;
} elseif ( $lumiera_email ) {
	$lumiera_big_label = $lumiera_email;
	$lumiera_big_url   = 'mailto:' . $lumiera_email;
}
?>
<section class="section section--tight">
	<div class="container contact-strip">
		<div class="reveal">
			<p class="eyebrow">Контакты</p>
			<h2>Есть вопрос<br>или идея?</h2>
			<p class="lead">Напишите, если хотите приобрести работу, заказать картину или просто спросить о живописи.</p>
			<a class="btn btn-ghost" href="<?php echo esc_url( $lumiera_contact_url ); ?>">Написать <span class="arr">→</span></a>
		</div>

		<div class="contact-tile reveal">
			<?php if ( $lumiera_big_url ) : ?>
				<span class="label">Связаться</span>
				<a class="big" href="<?php echo esc_url( $lumiera_big_url ); ?>"<?php echo 0 === strpos( $lumiera_big_url, 'http' ) ? ' target="_blank" rel="noopener"' : ''; ?>><?php echo esc_html( $lumiera_big_label ); ?></a>
			<?php endif; ?>

			<?php if ( $lumiera_phone || $lumiera_email ) : ?>
				<p class="contact-note">
					<?php if ( $lumiera_phone ) : ?>
						<a href="tel:<?php echo esc_attr( $lumiera_phone ); ?>"><?php echo esc_html( $lumiera_phone ); ?></a><br>
					<?php endif; ?>
					<?php if ( $lumiera_email ) : ?>
						<a href="mailto:<?php echo esc_attr( $lumiera_email ); ?>"><?php echo esc_html( $lumiera_email ); ?></a><br>
					<?php endif; ?>
					Новые работы и детали — в Telegram.
				</p>
			<?php elseif ( $lumiera_items ) : ?>
				<p class="contact-note"><?php esc_html_e( 'Отвечу в удобном для вас мессенджере.', 'lumiera' ); ?></p>
			<?php endif; ?>
		</div>
	</div>
</section>
