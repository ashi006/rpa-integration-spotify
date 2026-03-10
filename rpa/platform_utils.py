"""
OS-specific utilities: launching Spotify, finding/focusing its window,
and reading the window title.
"""

import logging
import os
import platform
import shutil
import subprocess
import time

import glob
import psutil

from config import SPOTIFY_PATHS, LAUNCH_TIMEOUT_SEC

log = logging.getLogger(__name__)


# ── OS Detection ──────────────────────────────────────────────────────────────

def detect_os() -> str:
    """Return 'windows', 'macos', or 'linux'."""
    s = platform.system()
    return {"Windows": "windows", "Darwin": "macos", "Linux": "linux"}.get(s, s.lower())


# ── Process Helpers ───────────────────────────────────────────────────────────

def find_spotify_pids() -> list[int]:
    """Return ALL PIDs whose process name contains 'spotify'."""
    pids = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            if proc.info["name"] and "spotify" in proc.info["name"].lower():
                pids.append(proc.info["pid"])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return pids


def find_spotify_pid() -> int | None:
    """Return a single Spotify PID (the first found), or None."""
    pids = find_spotify_pids()
    return pids[0] if pids else None


def is_spotify_running() -> bool:
    return find_spotify_pid() is not None


# ── Launch ────────────────────────────────────────────────────────────────────

def launch_spotify() -> None:
    """Start Spotify if it is not already running."""
    if is_spotify_running():
        return

    current_os = detect_os()
    log.info("Launching Spotify on %s …", current_os)

    if current_os == "windows":
        _launch_windows()
    elif current_os == "macos":
        _launch_macos()
    elif current_os == "linux":
        _launch_linux()
    else:
        raise RuntimeError(f"Unsupported OS: {current_os}")

    # Wait for the process to appear
    deadline = time.time() + LAUNCH_TIMEOUT_SEC
    while time.time() < deadline:
        if is_spotify_running():
            log.info("✓ Spotify is running")
            return
        time.sleep(0.5)

    raise TimeoutError(
        f"Spotify did not start within {LAUNCH_TIMEOUT_SEC}s. "
        "Is it installed?"
    )


def _launch_windows() -> None:
    """Try the Microsoft Store URI first, then known executable paths."""
    # Attempt MS Store protocol (works for Store installs)
    try:
        os.startfile("spotify:")
        return
    except OSError:
        pass

    # Fall back to known paths
    for path in SPOTIFY_PATHS:
        if os.path.isfile(path):
            subprocess.Popen([path], shell=False)
            return

    raise FileNotFoundError(
        "Spotify executable not found. Checked:\n"
        + "\n".join(f"  • {p}" for p in SPOTIFY_PATHS)
    )


def _launch_macos() -> None:
    subprocess.Popen(["open", "-a", "Spotify"])


def _launch_linux() -> None:
    # Try known paths, then fall back to whatever is on PATH
    for path in SPOTIFY_PATHS:
        if os.path.isfile(path):
            subprocess.Popen([path])
            return

    if shutil.which("spotify"):
        subprocess.Popen(["spotify"])
        return

    raise FileNotFoundError(
        "Spotify executable not found. Checked:\n"
        + "\n".join(f"  • {p}" for p in SPOTIFY_PATHS)
        + "\n  • PATH lookup"
    )


# ── Window Focus ──────────────────────────────────────────────────────────────

def focus_spotify_window() -> None:
    """Bring the Spotify window to the foreground."""
    current_os = detect_os()

    if current_os == "windows":
        _focus_windows()
    elif current_os == "macos":
        _focus_macos()
    elif current_os == "linux":
        _focus_linux()
    else:
        log.warning("Cannot focus window on OS: %s", current_os)


def _focus_windows() -> None:
    win = _get_spotify_window_win()
    if win is not None:
        try:
            win.set_focus()
            return
        except Exception as exc:
            log.warning("set_focus failed: %s", exc)
    log.warning("Could not find/focus Spotify window.")


def _get_spotify_window_win():
    """
    Find the Spotify main window on Windows by PID, NOT by class name.
    This avoids false-matching other Electron apps (VS Code, etc.).
    Returns a pywinauto WindowSpecification or None.
    """
    try:
        from pywinauto import Desktop
        desktop = Desktop(backend="uia")
        spotify_pids = set(find_spotify_pids())
        if not spotify_pids:
            return None
        for win in desktop.windows():
            try:
                if win.process_id() in spotify_pids:
                    title = win.window_text() or ""
                    # Skip tiny helper/tray windows — the main window
                    # always has a title ("Spotify" or a song name)
                    if title.strip():
                        return win
            except Exception:
                continue
    except ImportError:
        log.warning("pywinauto not installed.")
    return None


def _focus_macos() -> None:
    subprocess.run(
        ["osascript", "-e", 'tell application "Spotify" to activate'],
        check=False,
    )


def _focus_linux() -> None:
    # Try wmctrl first, then xdotool
    if shutil.which("wmctrl"):
        subprocess.run(["wmctrl", "-a", "Spotify"], check=False)
    elif shutil.which("xdotool"):
        subprocess.run(
            ["xdotool", "search", "--name", "Spotify", "windowactivate"],
            check=False,
        )
    else:
        log.warning(
            "Neither wmctrl nor xdotool found. "
            "Install one to enable window focusing on Linux."
        )


# ── Window Title (for playback verification) ─────────────────────────────────

def get_spotify_window_title() -> str | None:
    """
    Return the current Spotify window title.
    When a song is playing, Spotify usually shows "Song - Artist".
    When idle it shows "Spotify" / "Spotify Free" / "Spotify Premium".
    """
    current_os = detect_os()

    if current_os == "windows":
        return _title_windows()
    elif current_os == "macos":
        return _title_macos()
    elif current_os == "linux":
        return _title_linux()
    return None


def _title_windows() -> str | None:
    """Get Spotify window title by PID to avoid matching other Electron apps."""
    win = _get_spotify_window_win()
    if win is not None:
        try:
            return win.window_text()
        except Exception:
            pass
    return None


def _title_macos() -> str | None:
    try:
        result = subprocess.run(
            [
                "osascript", "-e",
                'tell application "System Events" to get name of first window '
                'of (first process whose name is "Spotify")',
            ],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except Exception:
        pass
    return None


def _title_linux() -> str | None:
    if shutil.which("xdotool"):
        try:
            wid = subprocess.run(
                ["xdotool", "search", "--name", "Spotify"],
                capture_output=True, text=True, timeout=5,
            )
            if wid.returncode == 0 and wid.stdout.strip():
                first_id = wid.stdout.strip().splitlines()[0]
                result = subprocess.run(
                    ["xdotool", "getwindowname", first_id],
                    capture_output=True, text=True, timeout=5,
                )
                if result.returncode == 0:
                    return result.stdout.strip()
        except Exception:
            pass
    return None


# ── Search Verification ────────────────────────────────────────────────────────

def verify_search_results(query: str) -> bool:
    """
    Check if the search results contain the "No results found" message.
    Returns True if results are found (or if we can't reliably check),
    Returns False if we definitively see "No results found".
    
    Currently implemented only for Windows using pywinauto UI automation.
    For macOS/Linux, it assumes True (best effort fallback).
    """
    current_os = detect_os()
    
    if current_os != "windows":
        # Fallback: We don't have a reliable cross-platform way to read internal
        # Electron UI trees without heavy dependencies. Assume found and let
        # the playback verification step fail later if it's not.
        log.debug("Cross-platform search verification not supported. Assuming results exist.")
        return True

    try:
        from pywinauto import Desktop
        desktop = Desktop(backend="uia")
        spotify_pids = set(find_spotify_pids())
        if not spotify_pids:
            return True
            
        for win in desktop.windows():
            try:
                if win.process_id() in spotify_pids:
                    # Check if the text "No results found" exists anywhere in the window
                    # This relies on the UIA backend's wrapper method
                    # (Note: finding exact descendants can be slow in Electron, 
                    # so we just scan the top text dump if possible, or do a quick search)
                    texts = win.texts()
                    for text in texts:
                        if text and "no results found" in text.lower():
                            log.warning("Detected 'No results found' in Spotify UI.")
                            return False
                            
                    # Sometimes texts() is empty for Electron roots until you query descendants.
                    # We limit depth to avoid freezing for 10 seconds.
                    try:
                        no_results = win.child_window(title_re=".*[Nn]o results found.*", depth=3)
                        if no_results.exists(timeout=0.5):
                            log.warning("Detected 'No results found' in Spotify UI descendants.")
                            return False
                    except Exception:
                        pass
                        
                    return True # Window found, no error text detected
            except Exception:
                continue
    except ImportError:
        pass
        
    return True


# ── Login State Detection ──────────────────────────────────────────────────────

def check_login_state() -> None:
    """
    Check if the user is logged into Spotify by inspecting the local preferences file.
    When a user logs in, Spotify writes authentication keys (e.g., 'autologin.username',
    'core.clock_skew') into the 'prefs' file. If these are missing or the file doesn't
    exist, the user is likely on the login screen.

    Raises RuntimeError with a clear message if not logged in.
    """
    prefs_paths = _get_prefs_paths()
    if not prefs_paths:
        log.warning("Could not locate Spotify prefs file. Assuming logged in as fallback.")
        return

    # Check all found prefs files (there might be multiple if both Store and Standalone were used)
    is_logged_in = False
    for path in prefs_paths:
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
                # These keys only exist if a user has authenticated
                if "autologin" in content or "core.clock_skew" in content:
                    is_logged_in = True
                    break
        except Exception as exc:
            log.debug("Failed to read prefs file %s: %s", path, exc)

    if not is_logged_in:
        raise RuntimeError(
            "Spotify does not appear to be logged in (authentication keys not found "
            "in local preferences). Please log in to Spotify and re-run the script."
        )


def _get_prefs_paths() -> list[str]:
    """Return a list of possible paths to the Spotify 'prefs' file based on OS."""
    current_os = detect_os()
    paths = []

    if current_os == "windows":
        appdata = os.environ.get("APPDATA", "")
        localappdata = os.environ.get("LOCALAPPDATA", "")
        
        # Standalone installer
        if appdata:
            paths.append(os.path.join(appdata, "Spotify", "prefs"))
        
        # Microsoft Store version
        if localappdata:
            store_pattern = os.path.join(
                localappdata, "Packages", "SpotifyAB.SpotifyMusic*", 
                "LocalState", "Spotify", "prefs"
            )
            paths.extend(glob.glob(store_pattern))
            
    elif current_os == "macos":
        home = os.path.expanduser("~")
        paths.append(os.path.join(home, "Library", "Application Support", "Spotify", "prefs"))
        
    elif current_os == "linux":
        home = os.path.expanduser("~")
        paths.append(os.path.join(home, ".config", "spotify", "prefs"))
        # Flatpak / Snap might use different paths, add snap as standard fallback
        paths.append(os.path.join(home, "snap", "spotify", "current", ".config", "spotify", "prefs"))

    return [p for p in paths if os.path.isfile(p)]
