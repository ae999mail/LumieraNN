<?php
/**
 * Artwork caption.
 *
 * @package Lumiera
 */

$lumiera_caption_id = isset( $args['post_id'] ) ? (int) $args['post_id'] : (int) get_the_ID();
lumiera_artwork_caption( $lumiera_caption_id );
