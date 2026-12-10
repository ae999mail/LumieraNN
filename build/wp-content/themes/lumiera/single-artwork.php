<?php
/**
 * Single artwork.
 *
 * @package Lumiera
 */

get_header();

while ( have_posts() ) :
	the_post();

	$lumiera_id      = (int) get_the_ID();
	$lumiera_data    = lumiera_artwork_data( $lumiera_id );
	$lumiera_archive = get_post_type_archive_link( 'artwork' );
	$lumiera_size    = lumiera_artwork_size( $lumiera_id );
	$lumiera_techn   = lumiera_artwork_technique( $lumiera_id );
	$lumiera_cat     = lumiera_artwork_category( $lumiera_id );
	$lumiera_title   = get_the_title( $lumiera_id );
	$lumiera_full    = lumiera_artwork_full_image( $lumiera_id );
	$lumiera_status  = lumiera_artwork_status( $lumiera_id );
	$lumiera_content = trim( (string) get_post_field( 'post_content', $lumiera_id ) );

	$lumiera_desc = (string) get_post_field( 'post_excerpt', $lumiera_id );
	if ( ! $lumiera_desc && $lumiera_content ) {
		$lumiera_desc = wp_trim_words( wp_strip_all_tags( strip_shortcodes( $lumiera_content ) ), 24 );
	}

	$lumiera_commission_page = get_page_by_path( 'zakaz-portreta' );
	$lumiera_request_url     = $lumiera_commission_page
		? add_query_arg( 'work', get_post_field( 'post_name', $lumiera_id ), get_permalink( $lumiera_commission_page ) ) . '#form'
		: home_url( '/zakaz-portreta/' );

	$lumiera_tg    = lumiera_option( 'telegram', '' );
	$lumiera_email = lumiera_option( 'email', '' );
	$lumiera_phone = lumiera_option( 'phone', '' );

	$lumiera_contact_url = $lumiera_tg ? $lumiera_tg : ( $lumiera_email ? 'mailto:' . $lumiera_email : $lumiera_request_url );
	?>
	<main id="main" class="site-main">
		<article class="work-single">
			<div class="container">
				<a class="back-link" href="<?php echo esc_url( $lumiera_archive ? $lumiera_archive : home_url( '/' ) ); ?>"><span aria-hidden="true">←</span> Все работы</a>

				<div class="single-grid">
					<div class="single-media reveal" data-title="<?php echo esc_attr( $lumiera_title ); ?>" data-catname="<?php echo esc_attr( $lumiera_cat ); ?>" data-full="<?php echo esc_url( $lumiera_full ); ?>">
						<?php echo lumiera_artwork_image( $lumiera_id, 'lumiera-large', 'single-image', true ); ?>
						<?php if ( $lumiera_full ) : ?>
							<button class="zoom" type="button" data-zoom aria-label="Увеличить картину">
								<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5M11 8.5v5M8.5 11h5"/></svg>
							</button>
						<?php endif; ?>
					</div>

					<div class="single-info reveal">
						<?php if ( $lumiera_cat || $lumiera_techn ) : ?>
							<span class="cat"><?php echo esc_html( $lumiera_cat ? $lumiera_cat : $lumiera_techn ); ?></span>
						<?php endif; ?>

						<h1><?php echo esc_html( $lumiera_title ); ?></h1>

						<?php if ( $lumiera_desc ) : ?>
							<p class="single-desc"><?php echo esc_html( $lumiera_desc ); ?></p>
						<?php endif; ?>

						<table class="meta-table">
							<?php if ( $lumiera_size ) : ?>
								<tr><th>Размер</th><td><?php echo esc_html( $lumiera_size ); ?></td></tr>
							<?php endif; ?>
							<?php if ( $lumiera_data['year'] ) : ?>
								<tr><th>Год</th><td><?php echo esc_html( (string) $lumiera_data['year'] ); ?></td></tr>
							<?php endif; ?>
							<?php if ( $lumiera_techn ) : ?>
								<tr><th>Техника</th><td><?php echo esc_html( $lumiera_techn ); ?></td></tr>
							<?php endif; ?>
							<?php if ( $lumiera_data['framing'] ) : ?>
								<tr><th>Оформление</th><td><?php echo esc_html( $lumiera_data['framing'] ); ?></td></tr>
							<?php endif; ?>
							<?php if ( $lumiera_status ) : ?>
								<tr><th>Статус</th><td><?php echo esc_html( $lumiera_status ); ?></td></tr>
							<?php endif; ?>
							<tr><th>Автор</th><td>Марина Еремина</td></tr>
							<tr><th>Тип</th><td>Оригинал, единственный экземпляр</td></tr>
						</table>

						<div class="price-box">
							<span class="label">Цена</span>
							<span class="value"><?php echo esc_html( lumiera_artwork_price( $lumiera_id ) ); ?></span>
							<p class="note">Наличие, доставку и оплату обсудим лично.</p>
						</div>

						<div class="single-actions">
							<a class="btn btn-block" href="<?php echo esc_url( $lumiera_request_url ); ?>">Запросить эту работу <span class="arr">→</span></a>
							<a class="btn btn-ghost btn-block" href="<?php echo esc_url( $lumiera_contact_url ); ?>"<?php echo 0 === strpos( (string) $lumiera_contact_url, 'http' ) ? ' target="_blank" rel="noopener"' : ''; ?>><?php echo esc_html( $lumiera_tg ? 'Написать в Telegram' : 'Написать художнице' ); ?></a>
						</div>

						<?php if ( $lumiera_phone || $lumiera_email ) : ?>
							<p class="single-contact">
								<?php if ( $lumiera_phone ) : ?>
									Телефон: <a href="tel:<?php echo esc_attr( $lumiera_phone ); ?>"><?php echo esc_html( $lumiera_phone ); ?></a>
									<?php if ( $lumiera_email ) : ?> · <?php endif; ?>
								<?php endif; ?>
								<?php if ( $lumiera_email ) : ?>
									<a href="mailto:<?php echo esc_attr( $lumiera_email ); ?>"><?php echo esc_html( $lumiera_email ); ?></a>
								<?php endif; ?>
							</p>
						<?php endif; ?>

						<p class="single-note">Все работы — оригиналы, написанные вручную. Цена и условия приобретения обсуждаются индивидуально.</p>

						<div class="share-line">
							<span>Поделиться:</span>
							<button class="copy-btn" type="button" data-copy="<?php echo esc_url( get_permalink( $lumiera_id ) ); ?>">Скопировать ссылку</button>
						</div>

						<?php if ( $lumiera_content ) : ?>
							<div class="entry-content single-desc-content">
								<?php the_content(); ?>
							</div>
						<?php endif; ?>
					</div>
				</div>

				<nav class="pager" aria-label="Другие работы">
					<div>
						<?php
						$lumiera_prev = get_previous_post();
						if ( $lumiera_prev instanceof WP_Post ) {
							printf(
								'<a href="%s"><span class="dir">← Предыдущая</span>%s</a>',
								esc_url( get_permalink( $lumiera_prev ) ),
								esc_html( get_the_title( $lumiera_prev ) )
							);
						} else {
							echo '<span class="pager-empty"></span>';
						}
						?>
					</div>
					<div style="text-align:right">
						<?php
						$lumiera_next = get_next_post();
						if ( $lumiera_next instanceof WP_Post ) {
							printf(
								'<a href="%s"><span class="dir">Следующая →</span>%s</a>',
								esc_url( get_permalink( $lumiera_next ) ),
								esc_html( get_the_title( $lumiera_next ) )
							);
						} else {
							echo '<span class="pager-empty"></span>';
						}
						?>
					</div>
				</nav>

				<?php
				$lumiera_series_terms = get_the_terms( $lumiera_id, 'series' );
				if ( $lumiera_series_terms && ! is_wp_error( $lumiera_series_terms ) ) :
					$lumiera_series_term = $lumiera_series_terms[0];
					$lumiera_related = new WP_Query( array(
						'post_type'           => 'artwork',
						'post_status'         => 'publish',
						'posts_per_page'      => 3,
						'post__not_in'        => array( $lumiera_id ),
						'ignore_sticky_posts' => true,
						'no_found_rows'       => true,
						'tax_query'           => array(
							array(
								'taxonomy' => 'series',
								'field'    => 'term_id',
								'terms'    => $lumiera_series_term->term_id,
							),
						),
					) );

					if ( $lumiera_related->have_posts() ) :
						?>
						<section class="related">
							<div class="section-head">
								<div>
									<h2 style="font-size:clamp(28px,3vw,40px)">Ещё из коллекции «<?php echo esc_html( $lumiera_series_term->name ); ?>»</h2>
								</div>
								<?php if ( $lumiera_archive ) : ?>
									<a class="link-arrow" href="<?php echo esc_url( $lumiera_archive ); ?>">Вся галерея <span class="arr">→</span></a>
								<?php endif; ?>
							</div>
							<div class="related-grid">
								<?php
								while ( $lumiera_related->have_posts() ) :
									$lumiera_related->the_post();
									get_template_part( 'template-parts/artwork/card', null, array( 'variant' => 'related' ) );
								endwhile;
								wp_reset_postdata();
								?>
							</div>
						</section>
						<?php
					endif;
				endif;
				?>
			</div>
		</article>
	</main>
	<?php
endwhile;

get_footer();
