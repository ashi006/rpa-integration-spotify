"""
Spotify RPA — Main Orchestrator
================================
Launches Spotify, navigates to a playlist, and plays the first song.

Usage:
    python main.py
"""

import sys
import logging

from config import PLAYLIST_NAME
from rpa.ui_helpers import configure_logging, take_debug_screenshot
from rpa.launcher import launch_or_connect
from rpa.navigator import navigate_to_playlist
from rpa.player import play_first_song

log = logging.getLogger(__name__)


def main() -> int:
    configure_logging()
    log.info("═" * 60)
    log.info("  Spotify RPA — Starting automation")
    log.info("  Playlist: '%s'", PLAYLIST_NAME)
    log.info("═" * 60)

    try:
        # Step 1: Launch or connect to Spotify
        log.info("── Step 1/3: Launching Spotify ──")
        launch_or_connect()

        # Step 2: Navigate to the playlist
        log.info("── Step 2/3: Navigating to playlist ──")
        navigate_to_playlist(PLAYLIST_NAME)

        # Step 3: Play the first song
        log.info("── Step 3/3: Playing first song ──")
        play_first_song()

        log.info("═" * 60)
        log.info("  Automation completed successfully!")
        log.info("═" * 60)
        return 0

    except FileNotFoundError as exc:
        log.error("Spotify not found: %s", exc)
        return 1

    except TimeoutError as exc:
        log.error("Timeout: %s", exc)
        take_debug_screenshot("timeout")
        return 1

    except RuntimeError as exc:
        log.error("Automation failed: %s", exc)
        take_debug_screenshot("error")
        return 1

    except KeyboardInterrupt:
        log.info("Aborted by user.")
        return 130

    except Exception as exc:
        log.exception("Unexpected error: %s", exc)
        take_debug_screenshot("crash")
        return 1


if __name__ == "__main__":
    sys.exit(main())
