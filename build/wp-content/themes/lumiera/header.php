<?php
/**
 * Header.
 *
 * @package Lumiera
 */

$lumiera_commission_page = get_page_by_path( 'zakaz-portreta' );
$lumiera_commission_url  = $lumiera_commission_page ? get_permalink( $lumiera_commission_page ) : home_url( '/zakaz-portreta/' );
?>
<!doctype html>
<html <?php language_attributes(); ?>>
<head>
	<meta charset="<?php bloginfo( 'charset' ); ?>">
	<meta name="viewport" content="width=device-width, initial-scale=1">
	<meta name="theme-color" content="#f7f2e9">
	<?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>
<a class="skip-link" href="#main">Перейти к содержанию</a>

<header class="site-header" id="site-header" data-header>
	<div class="container header-inner">
		<?php lumiera_brand( 'header' ); ?>

		<nav class="nav" id="site-nav" aria-label="Главное меню" data-nav>
			<?php
			wp_nav_menu( array(
				'theme_location' => 'primary',
				'container'      => false,
				'menu_class'     => 'nav-list',
				'fallback_cb'    => 'lumiera_nav_fallback',
				'depth'          => 1,
			) );
			?>
		</nav>

		<a class="btn btn-small header-cta" href="<?php echo esc_url( $lumiera_commission_url ); ?>">Заказать картину</a>
		<button class="burger" type="button" id="burger" aria-label="Открыть меню" aria-controls="site-nav" aria-expanded="false" data-nav-toggle>
			<span></span><span></span>
		</button>
	</div>
</header>
