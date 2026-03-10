"""
Navigate to a playlist by searching in Spotify.
"""

import logging
import time

import pyautogui

from config import (
    SEARCH_HOTKEY,
    SEARCH_SETTLE_SEC,
    RETRY_MAX_ATTEMPTS,
    RETRY_BASE_DELAY_SEC,
)
from rpa.platform_utils import (
    get_spotify_window_title,
    focus_spotify_window,
    verify_search_results,
)
from rpa.ui_helpers import safe_hotkey, safe_type, wait_with_backoff, modifier_key

log = logging.getLogger(__name__)


def navigate_to_playlist(playlist_name: str) -> None:
    """
    Open the Spotify search bar, type the playlist name,
    and select the matching playlist from results.

    Raises RuntimeError if the playlist cannot be found.
    """
    log.info("Searching for playlist: '%s' …", playlist_name)

    # ── Step 1: Ensure Spotify is in the foreground ───────────────────────
    _refocus()

    # ── Step 2: Open the search bar ──────────────────────────────────────
    _activate_search()

    # ── Step 3: Clear any existing text and type the playlist name ────────
    _type_search_query(playlist_name)

    # ── Step 4: Wait for results to load (with retries for slow network) ─
    log.info("Waiting for search results to load …")
    time.sleep(SEARCH_SETTLE_SEC)

    # ── Step 5: Navigate to and select the playlist ──────────────────────
    _select_playlist_result(playlist_name)


def _refocus() -> None:
    """Re-focus the Spotify window before sending keystrokes."""
    focus_spotify_window()
    time.sleep(0.5)


def _activate_search() -> None:
    """Focus the Spotify search bar via keyboard shortcut."""
    safe_hotkey(*SEARCH_HOTKEY)
    time.sleep(0.6)


def _type_search_query(query: str) -> None:
    """Clear the search field and type the query."""
    # Select all existing text and replace it
    safe_hotkey(modifier_key(), "a")
    time.sleep(0.2)
    safe_type(query)
    time.sleep(0.3)


def _select_playlist_result(playlist_name: str) -> None:
    """
    After typing the search query, navigate to the results and
    attempt to click the matching playlist.

    Strategy:
    1. Wait for results to appear (with exponential backoff for slow network).
    2. Press Tab several times to move focus from the search bar into results.
    3. Press Enter to open the top playlist result.
    """
    found = wait_with_backoff(
        check_fn=lambda: _results_appear_loaded(playlist_name),
        description="Search results loaded",
        max_attempts=RETRY_MAX_ATTEMPTS,
        base_delay=RETRY_BASE_DELAY_SEC,
    )

    if not found:
        raise RuntimeError(
            f"Playlist '{playlist_name}' not found. "
            "Search results did not load or Spotify reported 'No results found'. "
            "Please verify the playlist exists in your Spotify account."
        )

    # Re-focus before Tab navigation
    _refocus()

    # Navigate into search results using Tab then Enter
    time.sleep(0.5)
    for _ in range(3):
        pyautogui.press("down")
        time.sleep(0.3)
    pyautogui.press("enter")
    time.sleep(1.5)


def _results_appear_loaded(query: str) -> bool:
    """
    Wait for the app to be responsive (title is readable),
    then verify that the "No results found" screen isn't showing.
    """
    title = get_spotify_window_title()
    if title is None:
        log.debug("Current Spotify window title is unreadable.")
        return False
        
    return verify_search_results(query)
