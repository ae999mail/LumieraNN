<?php
/**
 * Template helpers.
 *
 * @package Lumiera
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Get a theme mod with a default.
 *
 * @param string $key     Setting key.
 * @param mixed  $default Default value.
 * @return mixed
 */
function lumiera_option( $key, $default = '' ) {
	$value = get_theme_mod( 'lumiera_' . $key, $default );
	return ( '' === $value || null === $value ) ? $default : $value;
}

/**
 * Print the branded signature block (header or footer variant).
 *
 * @param string $size Either "header" or "footer".
 */
function lumiera_brand( $size = 'header' ) {
	if ( 'footer' === $size ) {
		?>
		<a class="brand brand--footer" href="<?php echo esc_url( home_url( '/' ) ); ?>" rel="home">
			<span class="brand-name">Lumiera</span>
			<span class="brand-sub">Марина Еремина · живопись</span>
		</a>
		<?php
		return;
	}
	?>
	<a class="brand brand--<?php echo esc_attr( $size ); ?>" href="<?php echo esc_url( home_url( '/' ) ); ?>" rel="home">
		<span class="brand-name">Lumiera</span>
		<span class="brand-sub">живопись</span>
	</a>
	<?php
}

/**
 * Human label for a number of artworks, with correct Russian plural forms.
 *
 * @param int $count Number of works.
 * @return string
 */
function lumiera_artwork_count_label( $count ) {
	$count  = (int) $count;
	$mod10  = $count % 10;
	$mod100 = $count % 100;

	if ( 1 === $mod10 && 11 !== $mod100 ) {
		$word = 'работа';
	} elseif ( in_array( $mod10, array( 2, 3, 4 ), true ) && ! in_array( $mod100, array( 12, 13, 14 ), true ) ) {
		$word = 'работы';
	} else {
		$word = 'работ';
	}

	return number_format_i18n( $count ) . ' ' . $word;
}

/**
 * Print a numbered section label.
 *
 * @param string $number Section number, e.g. "01".
 * @param string $title  Section title.
 */
function lumiera_section_label( $number, $title ) {
	printf(
		'<p class="section-label"><span class="section-label__number">%1$s</span><span class="section-label__dash" aria-hidden="true">—</span><span class="section-label__title">%2$s</span></p>',
		esc_html( $number ),
		esc_html( $title )
	);
}

/**
 * Build contact items from the Customizer.
 *
 * @return array
 */
function lumiera_contact_items() {
	$items = array();

	$email = lumiera_option( 'email', '' );
	if ( $email ) {
		$items['email'] = array(
			'label'  => $email,
			'url'    => 'mailto:' . $email,
			'prefix' => 'E-mail',
		);
	}

	$phone = lumiera_option( 'phone', '' );
	if ( $phone ) {
		$items['phone'] = array(
			'label'  => $phone,
			'url'    => 'tel:' . preg_replace( '/[^0-9+]/', '', $phone ),
			'prefix' => 'Телефон',
		);
	}

	$links = array(
		'vk'        => 'ВКонтакте',
		'telegram'  => 'Telegram',
		'whatsapp'  => 'WhatsApp',
		'behance'   => 'Behance',
		'instagram' => 'Instagram',
	);

	foreach ( $links as $key => $label ) {
		$url = lumiera_option( $key, '' );
		if ( $url ) {
			$items[ $key ] = array(
				'label'  => $label,
				'url'    => $url,
				'prefix' => 'Связаться',
			);
		}
	}

	return apply_filters( 'lumiera_contact_items', $items );
}

/**
 * Print contact links.
 *
 * @param string $class Extra class for the list.
 */
function lumiera_contact_list( $class = '' ) {
	$items = lumiera_contact_items();
	if ( ! $items ) {
		return;
	}
	echo '<ul class="contact-list ' . esc_attr( $class ) . '">';
	foreach ( $items as $item ) {
		printf(
			'<li class="contact-list__item"><span class="contact-list__prefix">%1$s</span><a class="contact-list__link" href="%2$s">%3$s</a></li>',
			esc_html( $item['prefix'] ),
			esc_url( $item['url'] ),
			esc_html( $item['label'] )
		);
	}
	echo '</ul>';
}

/**
 * Fallback menu when no menu is assigned.
 */
function lumiera_nav_fallback() {
	$links = array(
		get_post_type_archive_link( 'artwork' )     => 'Галерея',
		home_url( '/o-hudozhnike/' )                => 'О художнике',
		get_post_type_archive_link( 'exhibition' )  => 'Культурный дневник',
		home_url( '/zakaz-portreta/' )              => 'Заказать',
		home_url( '/kontakty/' )                    => 'Контакты',
	);

	echo '<ul class="nav-list">';
	foreach ( $links as $url => $label ) {
		if ( ! $url ) {
			continue;
		}
		printf( '<li class="menu-item"><a href="%s">%s</a></li>', esc_url( $url ), esc_html( $label ) );
	}
	echo '</ul>';
}

/**
 * Numeric pagination.
 */
function lumiera_pagination() {
	$links = paginate_links( array(
		'type'      => 'array',
		'prev_text' => '←',
		'next_text' => '→',
	) );

	if ( ! $links ) {
		return;
	}

	echo '<nav class="pagination" aria-label="Навигация по страницам">';
	echo '<ul class="pagination__list">';
	foreach ( $links as $link ) {
		echo '<li class="pagination__item">' . wp_kses_post( $link ) . '</li>';
	}
	echo '</ul>';
	echo '</nav>';
}

/**
 * Find a page by slug.
 *
 * @param string $slug Page slug.
 * @return WP_Post|null
 */
function lumiera_page_by_slug( $slug ) {
	$page = get_page_by_path( $slug );
	return $page instanceof WP_Post ? $page : null;
}

/**
 * Return a human date range for an exhibition.
 *
 * @param int $post_id Exhibition ID.
 * @return string
 */
function lumiera_exhibition_dates( $post_id = 0 ) {
	$post_id = $post_id ? $post_id : get_the_ID();
	$start   = get_post_meta( $post_id, '_lumiera_date_start', true );
	$end     = get_post_meta( $post_id, '_lumiera_date_end', true );

	$format = function ( $date ) {
		$time = strtotime( $date );
		return $time ? date_i18n( 'j F Y', $time ) : '';
	};

	$start_text = $start ? $format( $start ) : '';
	$end_text   = $end ? $format( $end ) : '';

	if ( $start_text && $end_text && $start_text !== $end_text ) {
		return $start_text . ' — ' . $end_text;
	}

	if ( $start_text ) {
		return $start_text;
	}

	if ( $end_text ) {
		return 'до ' . $end_text;
	}

	$year = (int) get_post_meta( $post_id, '_lumiera_year', true );
	return $year ? (string) $year : '';
}
