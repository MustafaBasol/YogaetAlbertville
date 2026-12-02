<?php
// phpcs:ignoreFile -- Deliberate stand-in for the WP_CLI class (loaded only when the real WP-CLI is absent).
/**
 * Minimal WP-CLI stand-in, so that tools/seed-demo-content.php (written for
 * WP-CLI and kept unchanged) can also run from the admin "reset" button.
 *
 * @package YogaEtVieDemo
 */

defined( 'ABSPATH' ) || exit;

class WP_CLI {
	/** @var array<int, string> */
	public static array $messages = array();

	public static function log( $message ) {
		self::$messages[] = (string) $message;
	}

	public static function warning( $message ) {
		self::$messages[] = 'AVERTISSEMENT : ' . $message;
	}

	public static function success( $message ) {
		self::$messages[] = (string) $message;
	}

	public static function error( $message ) {
		throw new RuntimeException( (string) $message );
	}
}
