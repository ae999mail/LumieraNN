<?php
/**
 * Front page.
 *
 * @package Lumiera
 */

get_header();
?>
<main id="main" class="site-main">
	<?php
	get_template_part( 'template-parts/sections/hero' );
	get_template_part( 'template-parts/sections/featured-works' );
	get_template_part( 'template-parts/sections/about-teaser' );
	get_template_part( 'template-parts/sections/exhibitions' );
	get_template_part( 'template-parts/sections/band' );
	get_template_part( 'template-parts/sections/contact-strip' );
	?>
</main>
<?php
get_footer();
