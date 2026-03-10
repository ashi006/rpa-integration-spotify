"""
Developer utility: dump the Spotify UI Automation tree.

Windows only — requires pywinauto.
Useful for finding control names, types, and automation IDs
when calibrating the RPA selectors.

Usage:
    python inspect_ui.py
"""

import sys
import platform


def main():
    if platform.system() != "Windows":
        print("This utility is Windows-only (requires pywinauto UIA backend).")
        sys.exit(1)

    try:
        from pywinauto import Desktop
    except ImportError:
        print("pywinauto is not installed. Run: pip install pywinauto")
        sys.exit(1)

    desktop = Desktop(backend="uia")

    print("Looking for Spotify windows …\n")

    # Try class name first (Electron)
    windows = desktop.windows(class_name="Chrome_WidgetWin_1")
    spotify_wins = []
    for w in windows:
        try:
            title = w.window_text() or ""
            if "spotify" in title.lower():
                spotify_wins.append(w)
        except Exception:
            continue

    # Fallback: title regex
    if not spotify_wins:
        spotify_wins = desktop.windows(title_re=".*[Ss]potify.*")

    if not spotify_wins:
        print("No Spotify window found. Is Spotify running?")
        sys.exit(1)

    for win in spotify_wins:
        print(f"Window: {win.window_text()!r}")
        print("─" * 60)
        try:
            win.print_control_identifiers(depth=3)
        except Exception as exc:
            print(f"  (Could not dump tree: {exc})")
        print()


if __name__ == "__main__":
    main()
