<?php
/**
 * Contact Form 7 integration and anti-spam.
 *
 * @package Lumiera
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Resolve a Contact Form 7 form ID by context.
 *
 * @param string $context purchase|commission|contact.
 * @return int
 */
function lumiera_form_id( $context ) {
	$map = array(
		'purchase'   => array( 'setting' => 'purchase_form_id', 'title' => 'Заявка на работу' ),
		'commission' => array( 'setting' => 'commission_form_id', 'title' => 'Заказ портрета' ),
		'contact'    => array( 'setting' => 'contact_form_id', 'title' => 'Контактная форма' ),
	);

	if ( ! isset( $map[ $context ] ) ) {
		return 0;
	}

	$id = absint( get_theme_mod( 'lumiera_' . $map[ $context ]['setting'], 0 ) );
	if ( $id && 'wpcf7_contact_form' === get_post_type( $id ) ) {
		return $id;
	}

	$forms = get_posts( array(
		'post_type'      => 'wpcf7_contact_form',
		'post_status'    => 'publish',
		'posts_per_page' => 1,
		'title'          => $map[ $context ]['title'],
	) );

	return $forms ? (int) $forms[0]->ID : 0;
}

/**
 * Whether order forms are temporarily paused.
 *
 * Toggled in the Customizer: «Формы» → «Временно скрыть формы заявок».
 *
 * @return bool
 */
function lumiera_forms_paused() {
	return (bool) get_theme_mod( 'lumiera_forms_paused', false );
}

/**
 * Notice shown in place of forms while submissions are paused.
 *
 * @return string
 */
function lumiera_forms_paused_note() {
	return '<div class="form-paused"><h3 class="form-paused__title">В стадии разработки</h3></div>';
}

/**
 * Render a Contact Form 7 shortcode for a context.
 *
 * @param string $context purchase|commission|contact.
 * @return string
 */
function lumiera_form_shortcode( $context ) {
	if ( lumiera_forms_paused() ) {
		return lumiera_forms_paused_note();
	}

	$id = lumiera_form_id( $context );
	if ( ! $id ) {
		return '';
	}

	return do_shortcode( '[contact-form-7 id="' . $id . '"]' );
}

add_filter( 'do_shortcode_tag', 'lumiera_pause_cf7_shortcode', 10, 2 );

/**
 * Replace any CF7 shortcode with the pause notice while forms are paused.
 *
 * @param string $output Shortcode output.
 * @param string $tag    Shortcode tag.
 * @return string
 */
function lumiera_pause_cf7_shortcode( $output, $tag ) {
	if ( 'contact-form-7' === $tag && lumiera_forms_paused() ) {
		return lumiera_forms_paused_note();
	}

	return $output;
}

add_action( 'wpcf7_before_send_mail', 'lumiera_cf7_pause_submissions', 10, 3 );

/**
 * Do not send mail while forms are paused (blocks direct POSTs too).
 *
 * @param WPCF7_ContactForm $contact_form Form.
 * @param bool              $abort        Abort flag, passed by reference.
 * @param mixed             $submission   Submission object (unused).
 */
function lumiera_cf7_pause_submissions( $contact_form, &$abort, $submission = null ) {
	unset( $contact_form, $submission );
	if ( lumiera_forms_paused() ) {
		$abort = true;
	}
}

/**
 * Resolve an artwork requested via /zakaz-portreta/?work=slug.
 *
 * @return WP_Post|null
 */
function lumiera_requested_artwork() {
	static $cached = null;
	$slug = isset( $_GET['work'] ) ? sanitize_title( wp_unslash( $_GET['work'] ) ) : ''; // phpcs:ignore WordPress.Security.NonceVerification.Recommended
	if ( ! $slug ) {
		return null;
	}

	if ( null !== $cached ) {
		return $cached instanceof WP_Post ? $cached : null;
	}

	$posts = get_posts( array(
		'post_type'      => 'artwork',
		'post_status'    => array( 'publish', 'private' ),
		'name'           => $slug,
		'posts_per_page' => 1,
	) );

	$cached = $posts ? $posts[0] : false;
	return $cached instanceof WP_Post ? $cached : null;
}

add_filter( 'wpcf7_form_hidden_fields', 'lumiera_cf7_hidden_fields' );

/**
 * Add contextual hidden fields and the anti-spam token.
 *
 * @param array $fields Hidden fields.
 * @return array
 */
function lumiera_cf7_hidden_fields( $fields ) {
	$timestamp = time();

	$fields['lumiera-ts'] = $timestamp . ':' . substr( wp_hash( (string) $timestamp, 'lumiera_form' ), 0, 12 );
	$fields['company']    = '';

	if ( is_singular( 'artwork' ) ) {
		$artwork_id = (int) get_queried_object_id();
		if ( $artwork_id ) {
			$fields['artwork-id']    = $artwork_id;
			$fields['artwork-title'] = lumiera_artwork_caption_plain( $artwork_id );
		}
	} elseif ( is_page_template( 'page-templates/commission.php' ) ) {
		$requested = lumiera_requested_artwork();
		if ( $requested instanceof WP_Post ) {
			$fields['artwork-id']    = (int) $requested->ID;
			$fields['artwork-title'] = lumiera_artwork_caption_plain( $requested->ID );
		}
	}

	return $fields;
}

add_filter( 'wpcf7_spam', 'lumiera_cf7_spam_check', 20, 2 );

/**
 * Reject honeypot, too-fast, stale and rate-limited submissions.
 *
 * @param bool $spam       Current spam status.
 * @param mixed $submission Submission object (unused).
 * @return bool
 */
function lumiera_cf7_spam_check( $spam, $submission = null ) {
	unset( $submission );

	if ( $spam ) {
		return $spam;
	}

	if ( ! empty( $_POST['company'] ) ) {
		return true;
	}

	$token = isset( $_POST['lumiera-ts'] ) ? sanitize_text_field( wp_unslash( $_POST['lumiera-ts'] ) ) : '';
	$parts = explode( ':', $token );
	$stamp = isset( $parts[0] ) ? absint( $parts[0] ) : 0;
	$hash  = isset( $parts[1] ) ? $parts[1] : '';

	if ( ! $stamp || ! hash_equals( substr( wp_hash( (string) $stamp, 'lumiera_form' ), 0, 12 ), $hash ) ) {
		return true;
	}

	$age = time() - $stamp;
	if ( $age < 2 || $age > 2 * HOUR_IN_SECONDS ) {
		return true;
	}

	$ip  = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : 'unknown';
	$key = 'lumiera_rate_' . substr( wp_hash( $ip, 'lumiera_rate' ), 0, 20 );

	$count = (int) get_transient( $key );
	if ( $count >= 5 ) {
		return true;
	}

	set_transient( $key, $count + 1, 15 * MINUTE_IN_SECONDS );

	return false;
}
