<?php
/**
 * 404.
 *
 * @package Lumiera
 */

get_header();
?>
<main id="main" class="site-main">
	<section class="page-hero">
		<div class="container">
			<p class="eyebrow">404</p>
			<h1>Кажется, этой работы здесь нет</h1>
			<p class="lead">Возможно, ссылка устарела. Вернитесь к каталогу работ или на главную.</p>
			<p><a class="btn" href="<?php echo esc_url( get_post_type_archive_link( 'artwork' ) ?: home_url( '/' ) ); ?>">Смотреть работы <span class="arr">→</span></a></p>
		</div>
	</section>
</main>
<?php
get_footer();
