# Jarvis

A voice-activated personal assistant for macOS. Listens for a double clap or the wake word **"Hey Jarvis"** to launch your workspace or execute voice commands — all running locally in your menu bar.

## Features

- **Double clap** → launches full dev workspace (Terminal + Rider + Cursor + Claude Code)
- **"Hey Jarvis"** → offline wake word detection, then voice command via Google Speech
- **Menu bar app** with on/off toggle and manual launch button
- Works with AirPods, built-in mic, or any default input device

## Voice Commands

| Say | Action |
|---|---|
| `"open <app>"` | Opens Safari, Spotify, Cursor, Rider, Terminal, VS Code, Finder, Chrome, Slack, and more |
| `"what time"` | Speaks the current time |
| `"weather"` | Fetches current weather for Örebro |
| `"launch workspace"` | Runs the full startup sequence |
| `"lock screen"` | Puts the display to sleep |
| `"play music"` / `"play spotify"` | Plays Spotify |
| `"pause"` / `"stop music"` | Pauses Spotify |
| `"next track"` | Skips to next track |
| `"good night"` / `"shut down"` | Speaks goodbye and shuts down the Mac |

## Setup

```bash
# Install dependencies
bash setup_clap_launcher.sh

# Run
.venv/bin/python clap_launcher.py

# Install as login item (auto-starts at login)
bash install_autostart.sh
```

## Requirements

- macOS
- Python 3.11+
- Internet connection (for Google Speech and weather)

### Python dependencies (installed by setup script)

- `sounddevice` — audio input for clap detection
- `pyaudio` — audio input for wake word detection
- `openwakeword` — offline "Hey Jarvis" wake word (ONNX, no API key)
- `speech_recognition` — Google Speech-to-Text for voice commands
- `numpy` — audio signal processing
- `rumps` — macOS menu bar app

## Configuration

All tunable constants are at the top of `clap_launcher.py`:

| Constant | Default | Description |
|---|---|---|
| `CLAP_THRESHOLD` | `0.25` | Amplitude threshold for clap detection (0.0–1.0) |
| `CLAP_MIN_GAP` | `0.05s` | Minimum time between two claps |
| `CLAP_MAX_GAP` | `0.6s` | Maximum time between two claps |
| `COOLDOWN` | `120s` | Cooldown after a launch before listening again |
| `PROJECT_DIR` | `/Users/wahlstedt/Projects/Jarvis` | Directory Claude Code opens in |

## AirPods

Works out of the box. Set your AirPods as the default input in **System Settings → Sound → Input** and Jarvis picks them up automatically. The clap detection uses your device's native sample rate to avoid CoreAudio resampling issues.
