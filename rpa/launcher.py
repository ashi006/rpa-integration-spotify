"""
Launch or connect to the Spotify desktop application.
"""

import logging
import time

from rpa.platform_utils import (
    is_spotify_running,
    launch_spotify,
    focus_spotify_window,
    check_login_state,
)

log = logging.getLogger(__name__)


def launch_or_connect() -> None:
    """
    Ensure Spotify is running, its window is in the foreground,
    and the user is logged in.
    Raises RuntimeError if Spotify cannot be started, focused, or is not logged in.
    """
    if not is_spotify_running():
        log.info("Spotify is not running – launching …")
        launch_spotify()
    else:
        log.info("Spotify is already running.")

    time.sleep(4)

    focus_spotify_window()
    time.sleep(1)

    check_login_state()
