<?php
/**
 * Artwork archive content.
 *
 * @package Lumiera
 */

$lumiera_term     = is_tax() ? get_queried_object() : null;
$lumiera_title    = $lumiera_term && isset( $lumiera_term->name ) ? $lumiera_term->name : 'Работы';
$lumiera_desc     = $lumiera_term && ! empty( $lumiera_term->description ) ? $lumiera_term->description : 'Пейзажи, море, цветы и плоды, животные и символические композиции. Каждая работа — оригинал, написанный вручную.';
$lumiera_total    = (int) $GLOBALS['wp_query']->found_posts;
?>
<main id="main" class="site-main archive-works">
	<header class="page-hero">
		<div class="container page-hero--split">
			<div class="reveal">
				<p class="eyebrow">Галерея</p>
				<h1><?php echo esc_html( $lumiera_title ); ?></h1>
				<p class="lead"><?php echo esc_html( $lumiera_desc ); ?></p>
			</div>
			<div class="meta-col reveal">
				<span class="gallery-count"><?php echo esc_html( lumiera_artwork_count_label( $lumiera_total ) ); ?> · авторская живопись</span>
			</div>
		</div>
	</header>

	<section class="section section--tight">
		<div class="container">
			<?php get_template_part( 'template-parts/artwork/filters' ); ?>

			<?php if ( have_posts() ) : ?>
				<div class="work-grid" id="work-grid">
					<?php
					while ( have_posts() ) :
						the_post();
						get_template_part( 'template-parts/artwork/card', null, array( 'variant' => 'grid' ) );
					endwhile;
					?>
				</div>

				<?php lumiera_pagination(); ?>
			<?php else : ?>
				<div class="empty-state">
					<p class="empty-state__title">Пока ничего не найдено</p>
					<p>Попробуйте выбрать другую серию или технику.</p>
					<a class="btn btn-ghost" href="<?php echo esc_url( get_post_type_archive_link( 'artwork' ) ); ?>">Сбросить фильтры</a>
				</div>
			<?php endif; ?>
		</div>
	</section>
</main>
