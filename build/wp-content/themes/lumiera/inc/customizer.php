<?php
/**
 * Customizer settings.
 *
 * @package Lumiera
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action( 'customize_register', 'lumiera_customize_register' );

/**
 * Register theme settings.
 *
 * @param WP_Customize_Manager $wp_customize Customizer object.
 */
function lumiera_customize_register( $wp_customize ) {
	$wp_customize->add_section( 'lumiera_contacts', array(
		'title'       => 'Контакты и соцсети',
		'description' => 'Данные выводятся в подвале, на странице контактов и в формах.',
		'priority'    => 30,
	) );

	$fields = array(
		'email'     => array( 'label' => 'E-mail', 'sanitize' => 'sanitize_email' ),
		'phone'     => array( 'label' => 'Телефон', 'sanitize' => 'sanitize_text_field' ),
		'telegram'  => array( 'label' => 'Ссылка Telegram', 'sanitize' => 'esc_url_raw' ),
		'whatsapp'  => array( 'label' => 'Ссылка WhatsApp', 'sanitize' => 'esc_url_raw' ),
		'vk'        => array( 'label' => 'Ссылка ВКонтакте', 'sanitize' => 'esc_url_raw' ),
		'behance'   => array( 'label' => 'Ссылка Behance', 'sanitize' => 'esc_url_raw' ),
		'instagram' => array( 'label' => 'Ссылка Instagram', 'sanitize' => 'esc_url_raw' ),
	);

	foreach ( $fields as $key => $field ) {
		$wp_customize->add_setting( 'lumiera_' . $key, array(
			'default'           => '',
			'sanitize_callback' => $field['sanitize'],
			'transport'         => 'refresh',
		) );
		$wp_customize->add_control( 'lumiera_' . $key, array(
			'label'   => $field['label'],
			'section' => 'lumiera_contacts',
			'type'    => 'text',
		) );
	}

	$wp_customize->add_section( 'lumiera_hero', array(
		'title'    => 'Тексты главной',
		'priority' => 31,
	) );

	$wp_customize->add_setting( 'lumiera_hero_title', array(
		'default'           => 'Живопись, которая дышит тишиной',
		'sanitize_callback' => 'sanitize_text_field',
	) );
	$wp_customize->add_control( 'lumiera_hero_title', array(
		'label'   => 'Заголовок первого экрана',
		'section' => 'lumiera_hero',
		'type'    => 'text',
	) );

	$wp_customize->add_setting( 'lumiera_hero_lead', array(
		'default'           => 'Живопись. Работы из мастерской.',
		'sanitize_callback' => 'sanitize_text_field',
	) );
	$wp_customize->add_control( 'lumiera_hero_lead', array(
		'label'   => 'Подзаголовок первого экрана',
		'section' => 'lumiera_hero',
		'type'    => 'text',
	) );

	$wp_customize->add_setting( 'lumiera_hero_note', array(
		'default'           => 'Цветы, море, лошади и тихие состояния — камерные работы для дома и собраний.',
		'sanitize_callback' => 'sanitize_textarea_field',
	) );
	$wp_customize->add_control( 'lumiera_hero_note', array(
		'label'   => 'Абзац под заголовком',
		'section' => 'lumiera_hero',
		'type'    => 'textarea',
	) );

	$wp_customize->add_section( 'lumiera_forms', array(
		'title'       => 'Формы',
		'description' => 'ID форм Contact Form 7. Если поля пустые, формы ищутся по названию.',
		'priority'    => 32,
	) );

	foreach ( array(
		'purchase_form_id'   => 'Заявка на работу',
		'commission_form_id' => 'Заказ портрета',
		'contact_form_id'    => 'Контактная форма',
	) as $key => $label ) {
		$wp_customize->add_setting( 'lumiera_' . $key, array(
			'default'           => 0,
			'sanitize_callback' => 'absint',
		) );
		$wp_customize->add_control( 'lumiera_' . $key, array(
			'label'   => $label,
			'section' => 'lumiera_forms',
			'type'    => 'number',
		) );
	}

	$wp_customize->add_setting( 'lumiera_forms_paused', array(
		'default'           => false,
		'sanitize_callback' => 'wp_validate_boolean',
	) );
	$wp_customize->add_control( 'lumiera_forms_paused', array(
		'label'       => 'Временно скрыть формы заявок',
		'description' => 'Формы заменяются сообщением с контактами, отправка заявок блокируется. Снимите галочку, чтобы вернуть формы.',
		'section'     => 'lumiera_forms',
		'type'        => 'checkbox',
	) );
}
