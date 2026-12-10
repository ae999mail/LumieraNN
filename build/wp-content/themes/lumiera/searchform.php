<?php
/**
 * Search form.
 *
 * @package Lumiera
 */
?>
<form role="search" method="get" class="search-form" action="<?php echo esc_url( home_url( '/' ) ); ?>">
	<label class="search-form__label">
		<span class="screen-reader-text">Поиск по сайту</span>
		<input type="search" class="search-form__input" placeholder="Поиск" value="<?php echo esc_attr( get_search_query() ); ?>" name="s">
	</label>
	<button type="submit" class="search-form__submit">Найти</button>
</form>
