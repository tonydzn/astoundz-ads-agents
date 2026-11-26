<?php
/**
 * Plugin Name: Astoundz A19 Bridge
 * Description: Exposes the post meta the A19 landing page builder needs (Divi builder flags, Rank Math robots, A19 marker) to the REST API, and adds a WP Rocket purge endpoint limited to A19 pages.
 * Version:     1.0.0
 * Author:      Astoundz
 *
 * Install: copy this file to wp-content/mu-plugins/ (create the folder if needed). Must-use plugins load automatically.
 * Remove:  delete the file. Nothing is stored by the plugin itself.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

add_action(
	'init',
	function () {
		$can_edit = function ( $allowed, $meta_key, $object_id ) {
			return current_user_can( 'edit_post', $object_id );
		};

		// Divi page builder flags (copied from the master template so the page renders as a Divi page).
		foreach ( array( '_et_pb_use_builder', '_et_pb_page_layout', '_et_pb_side_nav', '_et_pb_post_hide_nav' ) as $key ) {
			register_post_meta(
				'page',
				$key,
				array(
					'type'          => 'string',
					'single'        => true,
					'show_in_rest'  => true,
					'auth_callback' => $can_edit,
				)
			);
		}

		// Marker for pages created by A19. The tool refuses to publish anything without it.
		register_post_meta(
			'page',
			'_astoundz_a19',
			array(
				'type'          => 'boolean',
				'single'        => true,
				'default'       => false,
				'show_in_rest'  => true,
				'auth_callback' => $can_edit,
			)
		);

		// Rank Math robots directives (e.g. ["noindex","nofollow"] for paid-only landing pages).
		register_post_meta(
			'page',
			'rank_math_robots',
			array(
				'type'          => 'array',
				'single'        => true,
				'show_in_rest'  => array(
					'schema' => array(
						'type'  => 'array',
						'items' => array( 'type' => 'string' ),
					),
				),
				'auth_callback' => $can_edit,
			)
		);
	}
);

add_action(
	'rest_api_init',
	function () {
		register_rest_route(
			'astoundz-a19/v1',
			'/purge/(?P<id>\d+)',
			array(
				'methods'             => 'POST',
				'permission_callback' => function ( $request ) {
					return current_user_can( 'edit_post', (int) $request['id'] );
				},
				'callback'            => function ( $request ) {
					$id = (int) $request['id'];
					if ( ! get_post_meta( $id, '_astoundz_a19', true ) ) {
						return new WP_Error( 'not_a19_page', 'Only pages created by A19 can be purged through this endpoint.', array( 'status' => 403 ) );
					}
					if ( function_exists( 'rocket_clean_post' ) ) {
						rocket_clean_post( $id );
						return array( 'purged' => true );
					}
					return array(
						'purged' => false,
						'reason' => 'WP Rocket is not active',
					);
				},
			)
		);
	}
);
