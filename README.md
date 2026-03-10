# Spotify RPA — Desktop Automation

An RPA (Robotic Process Automation) solution that opens the Spotify desktop application, searches for a specified playlist, and plays the first song — **without** using any commercial RPA products.

## Features

- **Cross-platform**: Works on Windows, macOS, and Linux
- **Keyboard-driven**: Uses Spotify's built-in keyboard shortcuts for reliable interaction
- **Playback verification**: Confirms the song is actually playing before reporting success
- **Slow-network resilient**: Retries with exponential backoff when search results are slow
- **Clear error messages**: Descriptive output when things go wrong (playlist not found, Spotify not installed, etc.)

## Prerequisites

| Requirement | Details |
|---|---|
| **Python** | 3.10+ (tested on 3.13) |
| **Spotify** | Desktop app installed and **logged in** |
| **OS** | Windows, macOS, or Linux |

### Platform-specific notes

- **Windows**: No extra setup needed. Supports both Microsoft Store and standalone installer.
- **macOS**: Grant accessibility permissions to your terminal (System Settings → Privacy & Security → Accessibility).
- **Linux**: Install `xdotool` or `wmctrl` for window management, and ensure X11 (Wayland has limited `pyautogui` support). `python3-pyatspi` is optional.

## Setup

```bash
# Clone the repository
git clone https://github.com/<your-username>/rpa-integration-spotify.git
cd rpa-integration-spotify

# Create a virtual environment (recommended)
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

The script will:
1. **Launch** Spotify (or connect to it if already running)
2. **Search** for the playlist "Göstän parhaat"
3. **Play** the first song and verify playback

### Configuration

Edit `config.py` to change:
- `PLAYLIST_NAME` — the playlist to search for
- `SEARCH_HOTKEY` — the keyboard shortcut to open Spotify's search bar
- Timeouts, retry counts, and other tuning parameters

## Architecture

```
main.py                  ← Entry point (orchestrates the 3 steps)
config.py                ← All configuration in one place
rpa/
├── launcher.py          ← Launch / connect to Spotify
├── navigator.py         ← Search & open the playlist
├── player.py            ← Play first song & verify playback
├── platform_utils.py    ← OS-specific: launch, focus, read title
└── ui_helpers.py        ← Shared: hotkeys, typing, retries, logging
```

**Design principle**: `pyautogui` provides cross-platform keyboard/mouse input (~80% of the logic). Platform-specific code (window focus, title reading) is isolated in `platform_utils.py`.

## How It Works

1. **Launcher** checks if Spotify is running via `psutil`. If not, it launches it using OS-specific methods (Store URI / executable / `open -a` / PATH lookup) and waits for the window.

2. **Navigator** sends `Ctrl+L` (or `Cmd+L` on macOS) to focus the search bar, types the playlist name via clipboard paste (to support non-ASCII characters like ö and ä), and navigates to the top result.

3. **Player** moves focus to the first track and presses Enter. It then verifies playback by polling the Spotify window title — when a song is playing, the title changes from "Spotify" to "Song – Artist".

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "Spotify not found" | Ensure Spotify is installed. Check paths in `config.py`. |
| Search shortcut doesn't work | Change `SEARCH_HOTKEY` in `config.py` to match your Spotify version. |
| Non-ASCII characters not typed | Install `pyperclip` (`pip install pyperclip`). |
| Window not focused (Linux) | Install `xdotool`: `sudo apt install xdotool` |
| Permission denied (macOS) | Grant accessibility permissions to your terminal app. |
| Playback not verified | Title-based verification may not work on older Spotify versions. The song may still be playing. |

## Limitations

- **UI-dependent**: If Spotify significantly changes its UI layout or keyboard shortcuts, the Tab-navigation sequence may need adjusting.
- **Wayland (Linux)**: `pyautogui` has limited support for Wayland. Use X11 for best results.
- **Title verification**: Playback verification relies on the window title changing. Some Spotify configurations may not update the title.

## License

MIT
