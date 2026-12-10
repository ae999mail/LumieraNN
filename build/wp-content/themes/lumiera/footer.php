<?php
/**
 * Footer.
 *
 * @package Lumiera
 */

$lumiera_home_url = home_url( '/' );
?>
<footer class="site-footer">
	<div class="container">
		<div class="footer-top">
			<div class="footer-brand">
				<a class="n" href="<?php echo esc_url( $lumiera_home_url ); ?>">Lumiera</a>
				<span class="s">Марина Еремина · живопись</span>
				<p>Пейзажи, море, цветы и символические композиции. Авторские работы, написанные вручную.</p>
			</div>

			<div class="footer-col">
				<h4>Разделы</h4>
				<?php
				wp_nav_menu( array(
					'theme_location' => 'footer',
					'container'      => false,
					'menu_class'     => 'footer-nav',
					'fallback_cb'    => 'lumiera_nav_fallback',
					'depth'          => 1,
				) );
				?>
			</div>

			<div class="footer-col">
				<h4>Связаться</h4>
				<?php lumiera_contact_list( 'contact-list--footer' ); ?>
			</div>
		</div>

		<div class="footer-bottom">
			<span>© <?php echo esc_html( date_i18n( 'Y' ) ); ?> Lumiera · Марина Еремина. Все права защищены.</span>
			<span>Все работы — оригиналы. <a href="<?php echo esc_url( home_url( '/politika-konfidencialnosti/' ) ); ?>">Политика конфиденциальности</a></span>
		</div>
	</div>
</footer>

<div class="lightbox" id="lightbox" aria-hidden="true" role="dialog" aria-modal="true" aria-label="Просмотр картины">
	<div class="lb-stage">
		<button class="lb-btn lb-close" id="lb-close" aria-label="Закрыть">
			<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>
		</button>
		<button class="lb-btn lb-prev" id="lb-prev" aria-label="Предыдущая работа">
			<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>
		</button>
		<img class="lb-img" id="lb-img" alt="">
		<button class="lb-btn lb-next" id="lb-next" aria-label="Следующая работа">
			<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>
		</button>
		<div class="lb-cap">
			<span class="c" id="lb-cat"></span>
			<span class="t" id="lb-title"></span>
			<a id="lb-link" href="#">Подробнее о работе</a>
		</div>
	</div>
</div>

<?php wp_footer(); ?>
</body>
</html>
