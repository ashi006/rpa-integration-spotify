"""
Configuration for the Spotify RPA automation.
Adjust these values to match your environment.
"""

import platform

# ── Playlist ──────────────────────────────────────────────────────────────────
PLAYLIST_NAME = "Göstän parhaat"

# ── Timeouts & Retries ────────────────────────────────────────────────────────
LAUNCH_TIMEOUT_SEC = 15          # Max wait for Spotify window after launch
SEARCH_SETTLE_SEC = 2.0          # Pause after typing search query
RETRY_MAX_ATTEMPTS = 4           # Number of retry attempts for slow network
RETRY_BASE_DELAY_SEC = 1.0       # Base delay for exponential backoff (1, 2, 4, 8…)
PLAYBACK_VERIFY_TIMEOUT_SEC = 10 # Max wait for playback verification
TYPING_INTERVAL_SEC = 0.04       # Delay between keystrokes when typing

# ── Spotify Paths (per OS) ────────────────────────────────────────────────────
_os = platform.system()

if _os == "Windows":
    import os
    SPOTIFY_PATHS = [
        # Microsoft Store version
        os.path.join(
            os.environ.get("LOCALAPPDATA", ""),
            "Microsoft", "WindowsApps", "Spotify.exe",
        ),
        # Standalone installer
        os.path.join(
            os.environ.get("APPDATA", ""),
            "Spotify", "Spotify.exe",
        ),
    ]
    SEARCH_HOTKEY = ["ctrl", "l"]
elif _os == "Darwin":
    SPOTIFY_PATHS = ["/Applications/Spotify.app"]
    SEARCH_HOTKEY = ["command", "l"]
elif _os == "Linux":
    SPOTIFY_PATHS = ["/usr/bin/spotify", "/snap/bin/spotify"]
    SEARCH_HOTKEY = ["ctrl", "l"]
else:
    SPOTIFY_PATHS = []
    SEARCH_HOTKEY = ["ctrl", "l"]
