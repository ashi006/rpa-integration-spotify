"""
Shared RPA utilities: waiting, retries, hotkeys, screenshots, logging setup.
"""

import logging
import platform
import time
from typing import Callable

import pyautogui

log = logging.getLogger(__name__)

# ── PyAutoGUI Safety Settings ─────────────────────────────────────────────────
pyautogui.FAILSAFE = True        # Move mouse to corner to abort
pyautogui.PAUSE = 0.3            # Small pause between pyautogui calls


# ── Logging ───────────────────────────────────────────────────────────────────

def configure_logging() -> None:
    """Set up console-only logging."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s",
        datefmt="%H:%M:%S",
    )


# ── Hotkey Helpers ────────────────────────────────────────────────────────────

def modifier_key() -> str:
    """Return the OS-appropriate modifier key ('ctrl' or 'command')."""
    return "command" if platform.system() == "Darwin" else "ctrl"


def safe_hotkey(*keys: str) -> None:
    """
    Send a keyboard shortcut, pausing briefly before and after
    for the target app to register it.
    """
    time.sleep(0.2)
    pyautogui.hotkey(*keys)
    time.sleep(0.3)
    log.debug("Sent hotkey: %s", "+".join(keys))


def safe_type(text: str, interval: float = 0.04) -> None:
    """
    Type text character-by-character.

    Uses pyperclip + paste for non-ASCII characters (e.g. ö, ä)
    because pyautogui.write() only supports ASCII on some OSes.
    """
    try:
        import pyperclip
        pyperclip.copy(text)
        paste_key = "command" if platform.system() == "Darwin" else "ctrl"
        pyautogui.hotkey(paste_key, "v")
        log.debug("Typed via clipboard paste: %s", text)
    except ImportError:
        # Fallback: try pyautogui.write (may fail on non-ASCII)
        # For non-ASCII, we use the keyboard module's type approach
        _type_via_hotkey(text, interval)


def _type_via_hotkey(text: str, interval: float) -> None:
    """
    Fallback typing via pyautogui. Works for ASCII only on some platforms.
    For non-ASCII chars, attempts per-character input.
    """
    for char in text:
        if ord(char) < 128:
            pyautogui.press(char) if len(char) == 1 and char.isalnum() else pyautogui.write(char, interval=interval)
        else:
            # Try hotkey approach for special characters
            try:
                import pyperclip
                pyperclip.copy(char)
                paste_key = "command" if platform.system() == "Darwin" else "ctrl"
                pyautogui.hotkey(paste_key, "v")
            except ImportError:
                log.warning("Cannot type non-ASCII character '%s' without pyperclip.", char)
        time.sleep(interval)


# ── Wait / Retry ──────────────────────────────────────────────────────────────

def wait_with_backoff(
    check_fn: Callable[[], bool],
    description: str = "condition",
    max_attempts: int = 4,
    base_delay: float = 1.0,
) -> bool:
    """
    Poll *check_fn* with exponential backoff.
    Returns True if the check succeeded, False if all attempts exhausted.
    """
    for attempt in range(1, max_attempts + 1):
        if check_fn():
            log.info("✓ %s satisfied (attempt %d/%d).", description, attempt, max_attempts)
            return True
        delay = base_delay * (2 ** (attempt - 1))
        log.info(
            "⏳ %s not yet met – retrying in %.1fs (attempt %d/%d) …",
            description, delay, attempt, max_attempts,
        )
        time.sleep(delay)

    log.warning("✗ %s was NOT met after %d attempts.", description, max_attempts)
    return False


# ── Screenshot ────────────────────────────────────────────────────────────────

def take_debug_screenshot(label: str = "debug") -> str | None:
    """Save a timestamped screenshot and return the file path."""
    try:
        ts = time.strftime("%Y%m%d_%H%M%S")
        path = f"screenshot_{label}_{ts}.png"
        pyautogui.screenshot(path)
        log.info("Screenshot saved: %s", path)
        return path
    except Exception as exc:
        log.warning("Could not take screenshot: %s", exc)
        return None
