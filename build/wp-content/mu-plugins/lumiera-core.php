<?php
/**
 * Plugin Name: Lumiera Core
 * Description: Работы, культурный дневник, серии, техника и паспорта работ для сайта Lumiera.
 * Version: 1.0.0
 * Author: Lumiera
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'init', 'lumiera_core_register_types', 5 );

/**
 * Register post types and taxonomies.
 */
function lumiera_core_register_types() {
	register_post_type( 'artwork', array(
		'labels'       => array(
			'name'               => 'Работы',
			'singular_name'      => 'Работа',
			'menu_name'          => 'Работы',
			'add_new'            => 'Добавить работу',
			'add_new_item'       => 'Новая работа',
			'edit_item'          => 'Редактировать работу',
			'new_item'           => 'Новая работа',
			'view_item'          => 'Смотреть работу',
			'search_items'       => 'Искать работы',
			'not_found'          => 'Работы не найдены',
			'not_found_in_trash' => 'В корзине нет работ',
			'all_items'          => 'Все работы',
			'archives'           => 'Архив работ',
		),
		'public'       => true,
		'has_archive'  => 'raboty',
		'rewrite'      => array( 'slug' => 'raboty', 'with_front' => false ),
		'menu_icon'    => 'dashicons-art',
		'menu_position' => 5,
		'supports'     => array( 'title', 'editor', 'thumbnail', 'excerpt', 'custom-fields' ),
		'show_in_rest' => true,
		'rest_base'    => 'artworks',
	) );

	// The internal key and REST base are kept for backwards compatibility.
	// On the site and in the admin this post type is the cultural news diary.
	register_post_type( 'exhibition', array(
		'labels'       => array(
			'name'               => 'Культурный дневник',
			'singular_name'      => 'Новость',
			'menu_name'          => 'Культурный дневник',
			'add_new'            => 'Добавить новость',
			'add_new_item'       => 'Новая новость',
			'edit_item'          => 'Редактировать новость',
			'new_item'           => 'Новая новость',
			'view_item'          => 'Смотреть новость',
			'search_items'       => 'Искать новости',
			'not_found'          => 'Новости не найдены',
			'not_found_in_trash' => 'В корзине нет новостей',
			'all_items'          => 'Все новости',
			'archives'           => 'Культурный дневник',
		),
		'public'       => true,
		'has_archive'  => 'kulturnyj-dnevnik',
		'rewrite'      => array( 'slug' => 'kulturnyj-dnevnik', 'with_front' => false ),
		'menu_icon'    => 'dashicons-edit-page',
		'menu_position' => 6,
		'supports'     => array( 'title', 'editor', 'thumbnail', 'excerpt', 'custom-fields', 'revisions' ),
		'show_in_rest' => true,
		'rest_base'    => 'exhibitions',
	) );

	register_taxonomy( 'series', array( 'artwork' ), array(
		'labels'            => array(
			'name'          => 'Серии',
			'singular_name' => 'Серия',
			'search_items'  => 'Искать серии',
			'all_items'     => 'Все серии',
			'edit_item'     => 'Редактировать серию',
			'update_item'   => 'Обновить серию',
			'add_new_item'  => 'Новая серия',
			'new_item_name' => 'Название серии',
			'menu_name'     => 'Серии',
		),
		'public'            => true,
		'hierarchical'      => false,
		'show_admin_column' => true,
		'show_in_rest'      => true,
		'rest_base'         => 'series',
		'rewrite'           => array( 'slug' => 'serii', 'with_front' => false ),
	) );

	register_taxonomy( 'technique', array( 'artwork' ), array(
		'labels'            => array(
			'name'          => 'Техники',
			'singular_name' => 'Техника',
			'search_items'  => 'Искать техники',
			'all_items'     => 'Все техники',
			'edit_item'     => 'Редактировать технику',
			'update_item'   => 'Обновить технику',
			'add_new_item'  => 'Новая техника',
			'new_item_name' => 'Название техники',
			'menu_name'     => 'Техники',
		),
		'public'            => true,
		'hierarchical'      => false,
		'show_admin_column' => true,
		'show_in_rest'      => true,
		'rest_base'         => 'techniques',
		'rewrite'           => array( 'slug' => 'tehnika', 'with_front' => false ),
	) );
}

add_action( 'init', 'lumiera_core_register_meta', 6 );

/**
 * Register post meta for REST and sanitisers.
 */
function lumiera_core_register_meta() {
	$artwork_meta = array(
		'_lumiera_year'             => 'integer',
		'_lumiera_width_cm'         => 'integer',
		'_lumiera_height_cm'        => 'integer',
		'_lumiera_depth_cm'         => 'integer',
		'_lumiera_size_note'        => 'string',
		'_lumiera_price_rub'        => 'integer',
		'_lumiera_price_on_request' => 'boolean',
		'_lumiera_status'           => 'string',
		'_lumiera_inventory_no'     => 'string',
		'_lumiera_framing'          => 'string',
		'_lumiera_caption_override' => 'string',
		'_lumiera_featured'         => 'boolean',
		'_lumiera_demo'             => 'boolean',
	);

	foreach ( $artwork_meta as $key => $type ) {
		register_post_meta( 'artwork', $key, array(
			'type'              => $type,
			'single'            => true,
			'show_in_rest'      => true,
			'sanitize_callback' => 'boolean' === $type ? 'rest_sanitize_boolean' : ( 'integer' === $type ? 'absint' : 'sanitize_text_field' ),
			'auth_callback'     => static function () {
				return current_user_can( 'edit_posts' );
			},
		) );
	}

	$exhibition_meta = array(
		'_lumiera_year'       => 'integer',
		'_lumiera_venue'      => 'string',
		'_lumiera_city'       => 'string',
		'_lumiera_type'       => 'string',
		'_lumiera_date_start' => 'string',
		'_lumiera_date_end'   => 'string',
		'_lumiera_link'       => 'string',
		'_lumiera_demo'       => 'boolean',
	);

	foreach ( $exhibition_meta as $key => $type ) {
		register_post_meta( 'exhibition', $key, array(
			'type'              => $type,
			'single'            => true,
			'show_in_rest'      => true,
			'sanitize_callback' => 'boolean' === $type ? 'rest_sanitize_boolean' : ( 'integer' === $type ? 'absint' : 'sanitize_text_field' ),
			'auth_callback'     => static function () {
				return current_user_can( 'edit_posts' );
			},
		) );
	}
}

add_action( 'add_meta_boxes', 'lumiera_core_metaboxes' );

/**
 * Register meta boxes.
 */
function lumiera_core_metaboxes() {
	add_meta_box( 'lumiera-artwork-details', 'Паспорт работы', 'lumiera_core_artwork_box', 'artwork', 'normal', 'high' );
	add_meta_box( 'lumiera-exhibition-details', 'Детали новости', 'lumiera_core_exhibition_box', 'exhibition', 'normal', 'high' );
}

/**
 * Artwork metabox.
 *
 * @param WP_Post $post Post object.
 */
function lumiera_core_artwork_box( $post ) {
	wp_nonce_field( 'lumiera_artwork', 'lumiera_artwork_nonce' );

	$year        = get_post_meta( $post->ID, '_lumiera_year', true );
	$width       = get_post_meta( $post->ID, '_lumiera_width_cm', true );
	$height      = get_post_meta( $post->ID, '_lumiera_height_cm', true );
	$depth       = get_post_meta( $post->ID, '_lumiera_depth_cm', true );
	$size_note   = get_post_meta( $post->ID, '_lumiera_size_note', true );
	$price       = get_post_meta( $post->ID, '_lumiera_price_rub', true );
	$on_request  = get_post_meta( $post->ID, '_lumiera_price_on_request', true );
	$status      = get_post_meta( $post->ID, '_lumiera_status', true );
	$inventory   = get_post_meta( $post->ID, '_lumiera_inventory_no', true );
	$framing     = get_post_meta( $post->ID, '_lumiera_framing', true );
	$override    = get_post_meta( $post->ID, '_lumiera_caption_override', true );
	$featured    = get_post_meta( $post->ID, '_lumiera_featured', true );

	$statuses = array(
		''           => '— не указан —',
		'available'  => 'В наличии',
		'sold'       => 'Продано',
		'reserved'   => 'Зарезервировано',
		'commission' => 'Под заказ',
	);
	?>
	<table class="form-table" role="presentation">
		<tr>
			<th scope="row"><label for="lumiera-year">Год</label></th>
			<td><input type="number" id="lumiera-year" name="lumiera[year]" value="<?php echo esc_attr( $year ); ?>" min="1900" max="2100" class="small-text"> <span class="description">Обязателен для сортировки каталога.</span></td>
		</tr>
		<tr>
			<th scope="row">Размер, см</th>
			<td>
				<input type="number" name="lumiera[width_cm]" value="<?php echo esc_attr( $width ); ?>" min="0" class="small-text" placeholder="Ш"> ×
				<input type="number" name="lumiera[height_cm]" value="<?php echo esc_attr( $height ); ?>" min="0" class="small-text" placeholder="В"> ×
				<input type="number" name="lumiera[depth_cm]" value="<?php echo esc_attr( $depth ); ?>" min="0" class="small-text" placeholder="Г">
			</td>
		</tr>
		<tr>
			<th scope="row"><label for="lumiera-size-note">Размер текстом</label></th>
			<td><input type="text" id="lumiera-size-note" name="lumiera[size_note]" value="<?php echo esc_attr( $size_note ); ?>" class="regular-text" placeholder="Если размер указан не в сантиметрах"></td>
		</tr>
		<tr>
			<th scope="row"><label for="lumiera-price">Цена, ₽</label></th>
			<td><input type="number" id="lumiera-price" name="lumiera[price_rub]" value="<?php echo esc_attr( $price ); ?>" min="0" class="regular-text"> <label><input type="checkbox" name="lumiera[price_on_request]" value="1" <?php checked( $on_request ); ?>> Цена по запросу</label></td>
		</tr>
		<tr>
			<th scope="row"><label for="lumiera-status">Статус</label></th>
			<td>
				<select id="lumiera-status" name="lumiera[status]">
					<?php foreach ( $statuses as $value => $label ) : ?>
						<option value="<?php echo esc_attr( $value ); ?>" <?php selected( $status, $value ); ?>><?php echo esc_html( $label ); ?></option>
					<?php endforeach; ?>
				</select>
			</td>
		</tr>
		<tr>
			<th scope="row"><label for="lumiera-inventory">Инв. номер</label></th>
			<td><input type="text" id="lumiera-inventory" name="lumiera[inventory_no]" value="<?php echo esc_attr( $inventory ); ?>" class="regular-text"></td>
		</tr>
		<tr>
			<th scope="row"><label for="lumiera-framing">Оформление</label></th>
			<td><input type="text" id="lumiera-framing" name="lumiera[framing]" value="<?php echo esc_attr( $framing ); ?>" class="regular-text" placeholder="В раме / без рамы / подрамник"></td>
		</tr>
		<tr>
			<th scope="row"><label for="lumiera-caption">Подпись вручную</label></th>
			<td><input type="text" id="lumiera-caption" name="lumiera[caption_override]" value="<?php echo esc_attr( $override ); ?>" class="large-text" placeholder="Переопределить автоматическую подпись под работой"></td>
		</tr>
		<tr>
			<th scope="row">Избранное</th>
			<td><label><input type="checkbox" name="lumiera[featured]" value="1" <?php checked( $featured ); ?>> Показывать на главной в избранном</label></td>
		</tr>
	</table>
	<?php
}

/**
 * Exhibition metabox.
 *
 * @param WP_Post $post Post object.
 */
function lumiera_core_exhibition_box( $post ) {
	wp_nonce_field( 'lumiera_exhibition', 'lumiera_exhibition_nonce' );

	$year   = get_post_meta( $post->ID, '_lumiera_year', true );
	$venue  = get_post_meta( $post->ID, '_lumiera_venue', true );
	$city   = get_post_meta( $post->ID, '_lumiera_city', true );
	$type   = get_post_meta( $post->ID, '_lumiera_type', true );
	$start  = get_post_meta( $post->ID, '_lumiera_date_start', true );
	$end    = get_post_meta( $post->ID, '_lumiera_date_end', true );
	$link   = get_post_meta( $post->ID, '_lumiera_link', true );

	$types = array(
		''                => '— не указан —',
		'Выставка'        => 'Выставка',
		'Музей'           => 'Музей',
		'Событие'         => 'Событие',
		'Новость Lumiera' => 'Новость Lumiera',
		// Legacy values remain available for previously created records.
		'Персональная'    => 'Персональная (архив)',
		'Групповая'       => 'Групповая (архив)',
		'Участие'         => 'Участие (архив)',
	);
	?>
	<table class="form-table" role="presentation">
		<tr>
			<th scope="row"><label for="lumiera-ex-year">Год</label></th>
			<td><input type="number" id="lumiera-ex-year" name="lumiera_ex[year]" value="<?php echo esc_attr( $year ); ?>" min="1900" max="2100" class="small-text"></td>
		</tr>
		<tr>
			<th scope="row"><label for="lumiera-ex-venue">Площадка</label></th>
			<td><input type="text" id="lumiera-ex-venue" name="lumiera_ex[venue]" value="<?php echo esc_attr( $venue ); ?>" class="regular-text"></td>
		</tr>
		<tr>
			<th scope="row"><label for="lumiera-ex-city">Город</label></th>
			<td><input type="text" id="lumiera-ex-city" name="lumiera_ex[city]" value="<?php echo esc_attr( $city ); ?>" class="regular-text"></td>
		</tr>
		<tr>
			<th scope="row"><label for="lumiera-ex-type">Тип</label></th>
			<td>
				<select id="lumiera-ex-type" name="lumiera_ex[type]">
					<?php foreach ( $types as $value => $label ) : ?>
						<option value="<?php echo esc_attr( $value ); ?>" <?php selected( $type, $value ); ?>><?php echo esc_html( $label ); ?></option>
					<?php endforeach; ?>
				</select>
			</td>
		</tr>
		<tr>
			<th scope="row">Даты</th>
			<td>
				<input type="date" name="lumiera_ex[date_start]" value="<?php echo esc_attr( $start ); ?>"> —
				<input type="date" name="lumiera_ex[date_end]" value="<?php echo esc_attr( $end ); ?>">
			</td>
		</tr>
		<tr>
			<th scope="row"><label for="lumiera-ex-link">Ссылка</label></th>
			<td><input type="url" id="lumiera-ex-link" name="lumiera_ex[link]" value="<?php echo esc_attr( $link ); ?>" class="large-text"></td>
		</tr>
	</table>
	<?php
}

add_action( 'save_post_artwork', 'lumiera_core_save_artwork' );

/**
 * Save artwork meta.
 *
 * @param int $post_id Post ID.
 */
function lumiera_core_save_artwork( $post_id ) {
	if ( ! isset( $_POST['lumiera_artwork_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['lumiera_artwork_nonce'] ) ), 'lumiera_artwork' ) ) {
		return;
	}

	if ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) {
		return;
	}

	if ( ! current_user_can( 'edit_post', $post_id ) ) {
		return;
	}

	$data = ( isset( $_POST['lumiera'] ) && is_array( $_POST['lumiera'] ) ) ? wp_unslash( $_POST['lumiera'] ) : array();

	update_post_meta( $post_id, '_lumiera_year', isset( $data['year'] ) ? absint( $data['year'] ) : 0 );
	update_post_meta( $post_id, '_lumiera_width_cm', isset( $data['width_cm'] ) ? absint( $data['width_cm'] ) : 0 );
	update_post_meta( $post_id, '_lumiera_height_cm', isset( $data['height_cm'] ) ? absint( $data['height_cm'] ) : 0 );
	update_post_meta( $post_id, '_lumiera_depth_cm', isset( $data['depth_cm'] ) ? absint( $data['depth_cm'] ) : 0 );
	update_post_meta( $post_id, '_lumiera_size_note', isset( $data['size_note'] ) ? sanitize_text_field( $data['size_note'] ) : '' );
	update_post_meta( $post_id, '_lumiera_price_rub', isset( $data['price_rub'] ) ? absint( $data['price_rub'] ) : 0 );
	update_post_meta( $post_id, '_lumiera_price_on_request', isset( $data['price_on_request'] ) ? 1 : 0 );
	update_post_meta( $post_id, '_lumiera_inventory_no', isset( $data['inventory_no'] ) ? sanitize_text_field( $data['inventory_no'] ) : '' );
	update_post_meta( $post_id, '_lumiera_framing', isset( $data['framing'] ) ? sanitize_text_field( $data['framing'] ) : '' );
	update_post_meta( $post_id, '_lumiera_caption_override', isset( $data['caption_override'] ) ? sanitize_text_field( $data['caption_override'] ) : '' );
	update_post_meta( $post_id, '_lumiera_featured', isset( $data['featured'] ) ? 1 : 0 );

	$status = isset( $data['status'] ) ? sanitize_key( $data['status'] ) : '';
	if ( ! in_array( $status, array( 'available', 'sold', 'reserved', 'commission' ), true ) ) {
		$status = '';
	}
	update_post_meta( $post_id, '_lumiera_status', $status );
}

add_action( 'save_post_exhibition', 'lumiera_core_save_exhibition' );

/**
 * Save exhibition meta.
 *
 * @param int $post_id Post ID.
 */
function lumiera_core_save_exhibition( $post_id ) {
	if ( ! isset( $_POST['lumiera_exhibition_nonce'] ) || ! wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['lumiera_exhibition_nonce'] ) ), 'lumiera_exhibition' ) ) {
		return;
	}

	if ( defined( 'DOING_AUTOSAVE' ) && DOING_AUTOSAVE ) {
		return;
	}

	if ( ! current_user_can( 'edit_post', $post_id ) ) {
		return;
	}

	$data = ( isset( $_POST['lumiera_ex'] ) && is_array( $_POST['lumiera_ex'] ) ) ? wp_unslash( $_POST['lumiera_ex'] ) : array();

	update_post_meta( $post_id, '_lumiera_year', isset( $data['year'] ) ? absint( $data['year'] ) : 0 );
	update_post_meta( $post_id, '_lumiera_venue', isset( $data['venue'] ) ? sanitize_text_field( $data['venue'] ) : '' );
	update_post_meta( $post_id, '_lumiera_city', isset( $data['city'] ) ? sanitize_text_field( $data['city'] ) : '' );

	$type = isset( $data['type'] ) ? sanitize_text_field( $data['type'] ) : '';
	if ( ! in_array( $type, array( 'Выставка', 'Музей', 'Событие', 'Новость Lumiera', 'Персональная', 'Групповая', 'Участие' ), true ) ) {
		$type = '';
	}
	update_post_meta( $post_id, '_lumiera_type', $type );

	$start = isset( $data['date_start'] ) ? sanitize_text_field( $data['date_start'] ) : '';
	$end   = isset( $data['date_end'] ) ? sanitize_text_field( $data['date_end'] ) : '';
	update_post_meta( $post_id, '_lumiera_date_start', preg_match( '/^\d{4}-\d{2}-\d{2}$/', $start ) ? $start : '' );
	update_post_meta( $post_id, '_lumiera_date_end', preg_match( '/^\d{4}-\d{2}-\d{2}$/', $end ) ? $end : '' );
	update_post_meta( $post_id, '_lumiera_link', isset( $data['link'] ) ? esc_url_raw( $data['link'] ) : '' );
}

add_filter( 'manage_artwork_posts_columns', 'lumiera_core_artwork_columns' );

/**
 * Admin list columns.
 *
 * @param array $columns Columns.
 * @return array
 */
function lumiera_core_artwork_columns( $columns ) {
	$new = array();

	foreach ( $columns as $key => $label ) {
		$new[ $key ] = $label;
		if ( 'title' === $key ) {
			$new['lumiera_thumb']     = 'Фото';
			$new['lumiera_year']      = 'Год';
			$new['lumiera_technique'] = 'Техника';
			$new['lumiera_size']      = 'Размер';
			$new['lumiera_price']     = 'Цена';
			$new['lumiera_status']    = 'Статус';
		}
	}

	return $new;
}

add_action( 'manage_artwork_posts_custom_column', 'lumiera_core_artwork_column', 10, 2 );

/**
 * Render admin columns.
 *
 * @param string $column  Column key.
 * @param int    $post_id Post ID.
 */
function lumiera_core_artwork_column( $column, $post_id ) {
	switch ( $column ) {
		case 'lumiera_thumb':
			if ( has_post_thumbnail( $post_id ) ) {
				echo get_the_post_thumbnail( $post_id, 'lumiera-admin', array( 'style' => 'width:54px;height:54px;object-fit:cover;' ) );
			} else {
				echo '—';
			}
			break;
		case 'lumiera_year':
			echo esc_html( (string) get_post_meta( $post_id, '_lumiera_year', true ) );
			break;
		case 'lumiera_technique':
			$terms = get_the_terms( $post_id, 'technique' );
			echo ( $terms && ! is_wp_error( $terms ) ) ? esc_html( implode( ', ', wp_list_pluck( $terms, 'name' ) ) ) : '—';
			break;
		case 'lumiera_size':
			$width  = (int) get_post_meta( $post_id, '_lumiera_width_cm', true );
			$height = (int) get_post_meta( $post_id, '_lumiera_height_cm', true );
			echo ( $width && $height ) ? esc_html( $width . ' × ' . $height . ' см' ) : '—';
			break;
		case 'lumiera_price':
			$price = (int) get_post_meta( $post_id, '_lumiera_price_rub', true );
			$req   = get_post_meta( $post_id, '_lumiera_price_on_request', true );
			echo ( $req || ! $price ) ? 'По запросу' : esc_html( number_format_i18n( $price, 0 ) . ' ₽' );
			break;
		case 'lumiera_status':
			$labels = array(
				'available'  => 'В наличии',
				'sold'       => 'Продано',
				'reserved'   => 'Зарезервировано',
				'commission' => 'Под заказ',
			);
			$status = get_post_meta( $post_id, '_lumiera_status', true );
			echo $status && isset( $labels[ $status ] ) ? esc_html( $labels[ $status ] ) : '—';
			break;
	}
}

add_filter( 'manage_edit-artwork_sortable_columns', 'lumiera_core_sortable_columns' );

/**
 * Sortable admin columns.
 *
 * @param array $columns Columns.
 * @return array
 */
function lumiera_core_sortable_columns( $columns ) {
	$columns['lumiera_year']  = 'lumiera_year';
	$columns['lumiera_price'] = 'lumiera_price';
	return $columns;
}

add_action( 'pre_get_posts', 'lumiera_core_admin_order' );

/**
 * Map admin sorting to meta keys.
 *
 * @param WP_Query $query Query.
 */
function lumiera_core_admin_order( $query ) {
	if ( ! is_admin() || ! $query->is_main_query() || 'artwork' !== $query->get( 'post_type' ) ) {
		return;
	}

	$orderby = $query->get( 'orderby' );

	if ( 'lumiera_year' === $orderby ) {
		$query->set( 'meta_key', '_lumiera_year' );
		$query->set( 'orderby', 'meta_value_num' );
	} elseif ( 'lumiera_price' === $orderby ) {
		$query->set( 'meta_key', '_lumiera_price_rub' );
		$query->set( 'orderby', 'meta_value_num' );
	}
}

add_action( 'restrict_manage_posts', 'lumiera_core_admin_filters' );

/**
 * Status and taxonomy dropdowns above the list table.
 */
function lumiera_core_admin_filters() {
	global $typenow;

	if ( 'artwork' !== $typenow ) {
		return;
	}

	$status  = isset( $_GET['lumiera_status'] ) ? sanitize_key( wp_unslash( $_GET['lumiera_status'] ) ) : '';
	$statuses = array(
		''           => 'Все статусы',
		'available'  => 'В наличии',
		'sold'       => 'Продано',
		'reserved'   => 'Зарезервировано',
		'commission' => 'Под заказ',
	);

	echo '<select name="lumiera_status">';
	foreach ( $statuses as $value => $label ) {
		printf( '<option value="%s" %s>%s</option>', esc_attr( $value ), selected( $status, $value, false ), esc_html( $label ) );
	}
	echo '</select>';

	foreach ( array( 'series' => 'Все серии', 'technique' => 'Все техники' ) as $taxonomy => $all_label ) {
		$current = isset( $_GET[ 'lumiera_' . $taxonomy ] ) ? sanitize_title( wp_unslash( $_GET[ 'lumiera_' . $taxonomy ] ) ) : '';
		$terms   = get_terms( array( 'taxonomy' => $taxonomy, 'hide_empty' => false ) );

		if ( is_wp_error( $terms ) ) {
			continue;
		}

		printf( '<select name="lumiera_%1$s"><option value="">%2$s</option>', esc_attr( $taxonomy ), esc_html( $all_label ) );
		foreach ( $terms as $term ) {
			printf( '<option value="%s" %s>%s</option>', esc_attr( $term->slug ), selected( $current, $term->slug, false ), esc_html( $term->name ) );
		}
		echo '</select>';
	}
}

add_action( 'parse_query', 'lumiera_core_admin_filter_query' );

/**
 * Apply admin filters.
 *
 * @param WP_Query $query Query.
 */
function lumiera_core_admin_filter_query( $query ) {
	if ( ! is_admin() || ! $query->is_main_query() || 'artwork' !== $query->get( 'post_type' ) ) {
		return;
	}

	$tax_query = array();

	foreach ( array( 'series', 'technique' ) as $taxonomy ) {
		if ( ! empty( $_GET[ 'lumiera_' . $taxonomy ] ) ) {
			$tax_query[] = array(
				'taxonomy' => $taxonomy,
				'field'    => 'slug',
				'terms'    => sanitize_title( wp_unslash( $_GET[ 'lumiera_' . $taxonomy ] ) ),
			);
		}
	}

	if ( $tax_query ) {
		$query->set( 'tax_query', $tax_query );
	}

	$status = isset( $_GET['lumiera_status'] ) ? sanitize_key( wp_unslash( $_GET['lumiera_status'] ) ) : '';
	if ( in_array( $status, array( 'available', 'sold', 'reserved', 'commission' ), true ) ) {
		$meta_query   = (array) $query->get( 'meta_query' );
		$meta_query[] = array(
			'key'   => '_lumiera_status',
			'value' => $status,
		);
		$query->set( 'meta_query', $meta_query );
	}
}

add_action( 'init', 'lumiera_core_maybe_flush', 20 );

/**
 * Flush rewrite rules once after deployment.
 */
function lumiera_core_maybe_flush() {
	if ( '1.1.0' !== get_option( 'lumiera_core_rewrite' ) ) {
		flush_rewrite_rules( false );
		update_option( 'lumiera_core_rewrite', '1.1.0' );
	}
}

add_action( 'template_redirect', 'lumiera_core_redirect_legacy_exhibition' );

/**
 * Keep old exhibition archive and entry links working after the rename.
 */
function lumiera_core_redirect_legacy_exhibition() {
	$request = isset( $_SERVER['REQUEST_URI'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REQUEST_URI'] ) ) : '';
	$path    = $request ? wp_parse_url( $request, PHP_URL_PATH ) : '';
	$path    = is_string( $path ) ? trim( $path, '/' ) : '';

	if ( 'vystavki' !== $path && 0 !== strpos( $path, 'vystavki/' ) ) {
		return;
	}

	$suffix = 'vystavki' === $path ? '' : substr( $path, strlen( 'vystavki' ) );
	$target = home_url( '/kulturnyj-dnevnik' . $suffix . '/' );
	wp_safe_redirect( $target, 301 );
	exit;
}
