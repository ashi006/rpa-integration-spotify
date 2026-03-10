"""
Play the first song in the currently displayed playlist and verify playback.
"""

import logging
import time

import pyautogui

from config import PLAYBACK_VERIFY_TIMEOUT_SEC
from rpa.platform_utils import get_spotify_window_title, focus_spotify_window
from rpa.ui_helpers import wait_with_backoff

log = logging.getLogger(__name__)


# Titles that indicate Spotify is idle (not playing anything)
_IDLE_TITLES = {"spotify", "spotify free", "spotify premium"}


def play_first_song() -> None:
    """
    Play the first song in the currently-open playlist and verify playback.

    Raises RuntimeError if playback cannot be verified.
    """

    # Record the title before we try to play
    title_before = get_spotify_window_title() or ""

    # Give the playlist view a moment to fully render
    time.sleep(1.0)

    # Re-focus Spotify before sending keystrokes
    focus_spotify_window()
    time.sleep(0.5)

    # Use Tab to navigate to the first song row, then Enter to play.
    for _ in range(2):
        pyautogui.press("tab")
        time.sleep(0.3)
    pyautogui.press("enter")
    time.sleep(1.0)

    log.info("Sent play command. Verifying playback …")

    # ── Verify playback ──────────────────────────────────────────────────
    success = wait_with_backoff(
        check_fn=lambda: _is_playing(title_before),
        description="Playback started",
        max_attempts=5,
        base_delay=1.0,
    )

    if success:
        title = get_spotify_window_title()
        log.info("✓ Now playing: %s", title)
    else:
        title = get_spotify_window_title()
        raise RuntimeError(
            f"Playback verification failed. "
            f"Spotify window title did not change to a 'Song – Artist' format "
            f"within {PLAYBACK_VERIFY_TIMEOUT_SEC}s. "
            f"Current title: {title!r}"
        )


def _is_playing(title_before: str) -> bool:
    """
    Check if Spotify appears to be playing by inspecting the window title.

    - When playing, the title changes from "Spotify" to "Song - Artist".
    - We also verify the title actually CHANGED from before we pressed play.
    """
    title = get_spotify_window_title()
    if title is None:
        log.debug("Could not read Spotify window title.")
        return False

    normalized = title.strip().lower()

    # Still showing an idle title — not playing
    if normalized in _IDLE_TITLES:
        log.debug("Title is still idle: %r", title)
        return False

    # Title hasn't changed since before we pressed play
    if normalized == title_before.strip().lower():
        log.debug("Title has not changed yet: %r", title)
        return False

    # Title changed and has a "Song – Artist" separator — strong signal
    if " - " in title or " \u2013 " in title or " \u2014 " in title:
        log.debug("Title looks like a playing track: %r", title)
        return True

    # Title changed but no separator — weaker signal, still count it
    log.debug("Title changed to: %r (no separator, assuming playback)", title)
    return True
