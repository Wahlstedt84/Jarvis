#!/usr/bin/env python3
"""
Clap Launcher - Jarvis edition.
Double clap    → Jarvis startup sequence → Rider + Cursor + Claude Code.
"Hey Jarvis, ..."  → voice command (always-on wake word via openwakeword).
Menu bar icon with on/off toggle.
"""

import time
import subprocess
import threading
import tempfile
import os
import numpy as np
import sounddevice as sd
import rumps

# ─── Configuration ────────────────────────────────────────────────────────────
CHUNK_DURATION = 0.02    # seconds per audio chunk (20ms)
# Use the default input device's native sample rate to avoid AUHAL resampling
# errors (e.g. AirPods Pro native = 24000 Hz, built-in mic = 48000 Hz).
SAMPLE_RATE    = int(sd.query_devices(kind="input")["default_samplerate"])
CHUNK_SIZE     = int(SAMPLE_RATE * CHUNK_DURATION)

CLAP_THRESHOLD = 0.25    # amplitude 0.0–1.0; raise if false positives
CLAP_MIN_GAP   = 0.05    # min seconds between the two claps
CLAP_MAX_GAP   = 0.6     # max seconds between the two claps
COOLDOWN       = 120.0   # seconds to ignore input after launching (2 min break)


PROJECT_DIR    = "/Users/wahlstedt/Projects/Jarvis"   # where claude opens
# ──────────────────────────────────────────────────────────────────────────────

last_clap_time        = 0.0
launch_cooldown_until = 0.0
listening_enabled     = True   # controlled via menu bar toggle
voice_busy            = False  # prevent overlapping command listens


def say(text):
    """Non-blocking macOS text-to-speech."""
    subprocess.Popen(["say", "-v", "Daniel", text])


def say_blocking(text):
    """Blocking TTS — waits until speech is done before returning."""
    subprocess.run(["say", "-v", "Daniel", text])


def open_app(name):
    subprocess.Popen(["open", "-a", name])


# ─── Voice commands ───────────────────────────────────────────────────────────


# Voice keyword → (display name, macOS app name)
APP_ALIASES = {
    "safari":           ("Safari",               "Safari"),
    "note":             ("Notes",                "Notes"),
    "notes":            ("Notes",                "Notes"),
    "spotify":          ("Spotify",              "Spotify"),
    "cursor":           ("Cursor",               "Cursor"),
    "rider":            ("Rider",                "Rider"),
    "terminal":         ("Terminal",             "Terminal"),
    "vscode":           ("VS Code",              "Visual Studio Code"),
    "vs code":          ("VS Code",              "Visual Studio Code"),
    "visual studio":    ("Visual Studio Code",   "Visual Studio Code"),
    "finder":           ("Finder",               "Finder"),
    "chrome":           ("Chrome",               "Google Chrome"),
    "google chrome":    ("Chrome",               "Google Chrome"),
    "firefox":          ("Firefox",              "Firefox"),
    "slack":            ("Slack",                "Slack"),
    "mail":             ("Mail",                 "Mail"),
    "calendar":         ("Calendar",             "Calendar"),
    "xcode":            ("Xcode",                "Xcode"),
    "postman":          ("Postman",              "Postman"),
    "datagrip":         ("DataGrip",             "DataGrip"),
}


def handle_voice_command(text):
    """Dispatch a transcribed voice command."""
    t = text.lower().strip()
    print(f"[jarvis] Command: '{t}'")

    if "open" in t:
        after_open = t.split("open", 1)[1].strip()
        # Check aliases longest-match first so "vs code" beats "vs"
        matched = None
        for keyword in sorted(APP_ALIASES, key=len, reverse=True):
            if keyword in after_open:
                matched = APP_ALIASES[keyword]
                break
        if matched:
            display, app_name = matched
            say(f"Opening {display}, sir.")
            open_app(app_name)
        elif after_open:
            app_name = after_open.title()
            say(f"Opening {app_name}, sir.")
            open_app(app_name)
        else:
            say("Which application, sir?")

    elif "what time" in t or "what's the time" in t:
        clock = time.strftime("%-H:%M")
        say(f"It is {clock}, sir.")

    elif "weather" in t:
        try:
            w = subprocess.check_output(
                ["curl", "-s", "wttr.in/Orebro?format=3"],
                timeout=5
            ).decode().strip()
            say(f"Weather in Örebro: {w}")
        except Exception:
            say("I could not reach the weather service, sir.")

    elif "launch workspace" in t or "start workspace" in t or "initialize" in t:
        say("Initializing workspace, sir.")
        threading.Thread(target=jarvis_sequence, daemon=True).start()

    elif "lock" in t and "screen" in t:
        say("Locking the screen, sir.")
        subprocess.Popen(["pmset", "displaysleepnow"])

    elif "play music" in t or "play spotify" in t:
        say("Playing music, sir.")
        subprocess.Popen(["osascript", "-e", 'tell application "Spotify" to play'])

    elif "pause" in t or "stop music" in t:
        subprocess.Popen(["osascript", "-e", 'tell application "Spotify" to pause'])

    elif "next" in t and ("track" in t or "song" in t):
        subprocess.Popen(["osascript", "-e", 'tell application "Spotify" to next track'])

    elif "good night" in t or "shut down" in t or "shutdown" in t:
        say_blocking("Good night, sir. Shutting everything down.")
        subprocess.Popen(["osascript", "-e", 'tell application "System Events" to shut down'])

    else:
        say(f"I heard: {text}. I don't recognise that command yet, sir.")


def listen_for_command():
    """After wake word: say 'Yes sir', then listen and transcribe a command."""
    global voice_busy
    voice_busy = True
    try:
        import speech_recognition as sr
        say_blocking("Yes, sir?")
        r = sr.Recognizer()
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=0.3)
            try:
                audio = r.listen(source, timeout=5, phrase_time_limit=6)
                text = r.recognize_google(audio)
                handle_voice_command(text)
            except sr.WaitTimeoutError:
                say("No command heard, sir.")
            except sr.UnknownValueError:
                say("I didn't catch that, sir.")
            except Exception as e:
                print(f"[jarvis] Voice recognition error: {e}")
    finally:
        voice_busy = False


def run_wake_word_detector():
    """Always-on wake word listener using openwakeword (free, offline, no API key).
    Say 'Hey Jarvis' to activate."""
    try:
        import pyaudio
        from openwakeword.model import Model
    except ImportError:
        print("[jarvis] Wake word disabled — run: pip install openwakeword pyaudio")
        return

    try:
        import openwakeword
        openwakeword.utils.download_models(["hey_jarvis"])  # no-op if already downloaded
        oww = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
    except Exception as e:
        print(f"[jarvis] openwakeword init failed: {e}")
        return

    CHUNK = 1280
    RATE  = 16000

    def open_stream(pa):
        return pa.open(rate=RATE, channels=1, format=pyaudio.paInt16,
                       input=True, frames_per_buffer=CHUNK)

    pa     = pyaudio.PyAudio()
    stream = open_stream(pa)
    print("[jarvis] Wake word listener active — say 'Hey Jarvis' to activate.")

    try:
        while True:
            if not listening_enabled:
                # Keep draining so buffer doesn't overflow while paused
                stream.read(CHUNK, exception_on_overflow=False)
                time.sleep(0.05)
                continue

            audio  = np.frombuffer(stream.read(CHUNK, exception_on_overflow=False),
                                   dtype=np.int16)
            scores = oww.predict(audio)

            if any(s >= 0.5 for s in scores.values()):
                print(f"[jarvis] Wake word detected! {scores}")

                # Close our stream BEFORE speech_recognition opens the mic —
                # both use PyAudio and will conflict if open simultaneously.
                stream.stop_stream()
                stream.close()
                pa.terminate()

                # Clear prediction buffer so it can't re-fire immediately
                for buf in oww.prediction_buffer.values():
                    buf.clear()

                # Blocking call — runs in this thread, no extra thread needed
                listen_for_command()

                # Reopen stream and resume listening
                pa     = pyaudio.PyAudio()
                stream = open_stream(pa)
                print("[jarvis] Wake word listener resumed.")

    except Exception as e:
        print(f"[jarvis] Wake word error: {e}")
    finally:
        try:
            stream.stop_stream()
            stream.close()
            pa.terminate()
        except Exception:
            pass


# ─── Jarvis startup sequence ──────────────────────────────────────────────────

def jarvis_sequence():
    """Full Jarvis startup sequence, runs in its own thread."""

    hour = time.localtime().tm_hour
    if hour < 12:
        greeting = "Good morning"
    elif hour < 13:
        greeting = "Good day"
    elif hour < 18:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"
    say(f"{greeting}, sir. Initializing your workspace.")

    terminal_cmd = (
        'echo ""; '
        'echo "╔══════════════════════════════════════╗"; '
        'echo "║         J A R V I S  O N L I N E    ║"; '
        'echo "╚══════════════════════════════════════╝"; '
        'echo ""; '
        'echo "  Time    : $(date \'+%A %d %B %Y — %H:%M:%S\')"; '
        "echo \"  Weather : $(curl -s 'wttr.in/Orebro?format=3' 2>/dev/null || echo 'unavailable')\"; "
        'echo "  Project : ' + PROJECT_DIR + '"; '
        'echo ""; '
        'echo "  Launching in..."; '
        'for i in 3 2 1; do echo "    $i..."; sleep 1; done; '
        'echo ""; '
        'echo "  — GO —"; '
        'echo ""; '
        'cd "' + PROJECT_DIR + '" && claude'
    )

    with tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False) as f:
        f.write('#!/bin/bash\n')
        f.write(terminal_cmd)
        script_path = f.name
    os.chmod(script_path, 0o755)

    apple_script = f'''
        tell application "Terminal"
            do script "bash {script_path}"
            activate
        end tell
    '''
    subprocess.run(["osascript", "-e", apple_script])

    time.sleep(0.3)
    open_app("Rider")
    time.sleep(0.3)
    open_app("Cursor")

    print("[jarvis] Startup sequence complete.")


# ─── Clap detection ───────────────────────────────────────────────────────────

def process_chunk(indata, frames, time_info, status):
    global last_clap_time, launch_cooldown_until

    if not listening_enabled or voice_busy:
        return

    now = time.time()

    if now < launch_cooldown_until:
        return

    amplitude = np.max(np.abs(indata))

    if amplitude >= CLAP_THRESHOLD:
        gap = now - last_clap_time

        if CLAP_MIN_GAP <= gap <= CLAP_MAX_GAP:
            print(f"[jarvis] Double clap! (gap={gap:.2f}s, amp={amplitude:.2f}) — initiating sequence...")
            launch_cooldown_until = now + COOLDOWN
            last_clap_time = 0.0
            threading.Thread(target=jarvis_sequence, daemon=True).start()
        else:
            print(f"[jarvis] Clap detected (amp={amplitude:.2f}) — waiting for second clap...")
            last_clap_time = now


# ─── Menu bar app ─────────────────────────────────────────────────────────────

class JarvisApp(rumps.App):
    def __init__(self):
        super().__init__("J", title="J")
        self.listening = True
        self._update_icon()
        self.menu = [
            rumps.MenuItem("Starta Jarvis nu", callback=self.manual_launch),
            None,
            rumps.MenuItem("Stäng av lyssnaren", callback=self.toggle_listening),
            None,
        ]

    def _update_icon(self):
        self.title = "👂 Jarvis" if self.listening else "🔇 Jarvis"

    def toggle_listening(self, sender):
        global listening_enabled
        self.listening = not self.listening
        listening_enabled = self.listening
        if self.listening:
            sender.title = "Stäng av lyssnaren"
            rumps.notification("Jarvis", "Lyssnaren är PÅ", "Dubbelklappa eller säg 'Hey Jarvis' för att aktivera.")
        else:
            sender.title = "Sätt på lyssnaren"
            rumps.notification("Jarvis", "Lyssnaren är AV", "Klicka 'Sätt på lyssnaren' för att aktivera.")
        self._update_icon()

    def manual_launch(self, _):
        rumps.notification("Jarvis", "Startar...", "Initierar workspace manuellt.")
        threading.Thread(target=jarvis_sequence, daemon=True).start()

    def start_audio(self):
        def _run():
            with sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="float32",
                blocksize=CHUNK_SIZE,
                callback=process_chunk,
            ):
                while True:
                    time.sleep(0.1)
        threading.Thread(target=_run, daemon=True).start()


def main():
    app = JarvisApp()
    app.start_audio()
    threading.Thread(target=run_wake_word_detector, daemon=True).start()
    app.run()


if __name__ == "__main__":
    main()
