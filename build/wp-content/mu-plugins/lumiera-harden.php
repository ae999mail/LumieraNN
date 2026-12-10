<?php
/**
 * Plugin Name: Lumiera Hardening
 * Description: Базовая защита сайта: XML-RPC, лимит входа, заголовки, перечисление авторов.
 * Version: 1.0.0
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_filter( 'xmlrpc_enabled', '__return_false' );

add_action( 'init', 'lumiera_harden_force_https', 1 );

/**
 * Redirect front-end HTTP requests to HTTPS.
 */
function lumiera_harden_force_https() {
	if ( is_ssl() || is_admin() || wp_doing_ajax() || ( defined( 'WP_CLI' ) && WP_CLI ) ) {
		return;
	}

	if ( empty( $_SERVER['HTTP_HOST'] ) || empty( $_SERVER['REQUEST_URI'] ) ) {
		return;
	}

	$host = sanitize_text_field( wp_unslash( $_SERVER['HTTP_HOST'] ) );
	$uri  = sanitize_text_field( wp_unslash( $_SERVER['REQUEST_URI'] ) );

	// Local Docker sites use plain HTTP; public domains still require HTTPS.
	$hostname = strtolower( (string) wp_parse_url( 'http://' . $host, PHP_URL_HOST ) );
	if ( in_array( $hostname, array( 'localhost', '127.0.0.1', '::1' ), true ) ) {
		return;
	}

	wp_safe_redirect( 'https://' . $host . $uri, 301 );
	exit;
}

add_action( 'init', 'lumiera_harden_block_xmlrpc', 1 );

/**
 * Block XML-RPC requests entirely.
 */
function lumiera_harden_block_xmlrpc() {
	if ( defined( 'XMLRPC_REQUEST' ) && XMLRPC_REQUEST ) {
		status_header( 403 );
		header( 'Content-Type: text/plain; charset=utf-8' );
		exit( 'XML-RPC is disabled.' );
	}
}

add_filter( 'rest_endpoints', 'lumiera_harden_rest_users' );

/**
 * Hide the users endpoints from guests.
 *
 * @param array $endpoints REST endpoints.
 * @return array
 */
function lumiera_harden_rest_users( $endpoints ) {
	if ( is_user_logged_in() ) {
		return $endpoints;
	}

	unset( $endpoints['/wp/v2/users'], $endpoints['/wp/v2/users/(?P<id>[\d]+)'] );
	return $endpoints;
}

add_filter( 'wp_is_application_passwords_available', '__return_false' );

add_filter( 'xmlrpc_methods', 'lumiera_harden_xmlrpc_methods' );

/**
 * Remove pingback methods.
 *
 * @param array $methods Methods.
 * @return array
 */
function lumiera_harden_xmlrpc_methods( $methods ) {
	unset( $methods['pingback.ping'], $methods['pingback.extensions.getPingbacks'] );
	return $methods;
}

add_filter( 'wp_headers', 'lumiera_harden_headers' );

/**
 * Security headers and remove the pingback header.
 *
 * @param array $headers Headers.
 * @return array
 */
function lumiera_harden_headers( $headers ) {
	unset( $headers['X-Pingback'] );

	$headers['X-Content-Type-Options'] = 'nosniff';
	$headers['Referrer-Policy']        = 'strict-origin-when-cross-origin';
	$headers['X-Frame-Options']        = 'SAMEORIGIN';
	$headers['Permissions-Policy']     = 'geolocation=(), microphone=(), camera=()';

	if ( is_ssl() ) {
		$headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains';
	}

	return $headers;
}

add_filter( 'wp_generator', '__return_empty_string' );
remove_action( 'wp_head', 'rsd_link' );
remove_action( 'wp_head', 'wlwmanifest_link' );

add_action( 'template_redirect', 'lumiera_harden_author_enumeration' );

/**
 * Block ?author= enumeration for guests.
 */
function lumiera_harden_author_enumeration() {
	if ( is_admin() || current_user_can( 'list_users' ) ) {
		return;
	}

	if ( isset( $_GET['author'] ) ) {
		wp_safe_redirect( home_url( '/' ), 301 );
		exit;
	}
}

/**
 * Current visitor IP.
 *
 * @return string
 */
function lumiera_harden_ip() {
	$ip = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : '';
	return $ip ? $ip : 'unknown';
}

add_filter( 'authenticate', 'lumiera_harden_login_lockout', 30, 3 );

/**
 * Block authentication while the IP is locked.
 *
 * @param null|WP_User|WP_Error $user     User or error.
 * @param string                $username Username.
 * @param string                $password Password.
 * @return null|WP_User|WP_Error
 */
function lumiera_harden_login_lockout( $user, $username, $password ) {
	unset( $username, $password );

	$data = get_transient( 'lumiera_login_' . md5( lumiera_harden_ip() ) );

	if ( is_array( $data ) && ! empty( $data['until'] ) && time() < (int) $data['until'] ) {
		return new WP_Error( 'lumiera_login_locked', 'Слишком много попыток входа. Попробуйте через 15 минут.' );
	}

	return $user;
}

add_action( 'wp_login_failed', 'lumiera_harden_login_failed' );

/**
 * Count failed logins per IP.
 */
function lumiera_harden_login_failed() {
	$key  = 'lumiera_login_' . md5( lumiera_harden_ip() );
	$data = get_transient( $key );

	if ( ! is_array( $data ) ) {
		$data = array( 'count' => 0, 'until' => 0 );
	}

	$data['count'] = (int) $data['count'] + 1;

	if ( $data['count'] >= 5 ) {
		$data['until'] = time() + 15 * MINUTE_IN_SECONDS;
	}

	set_transient( $key, $data, 15 * MINUTE_IN_SECONDS );
}

add_action( 'wp_login', 'lumiera_harden_login_reset', 10, 2 );

/**
 * Reset the failure counter on a successful login.
 *
 * @param string  $user_login Login.
 * @param WP_User $user       User.
 */
function lumiera_harden_login_reset( $user_login, $user ) {
	unset( $user_login, $user );
	delete_transient( 'lumiera_login_' . md5( lumiera_harden_ip() ) );
}
