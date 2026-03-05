#!/usr/bin/env python3
"""
============================================================
RECORDER.PY - Shared Recording Engine
============================================================
Base module that handles:
- Toggle via hotkey (lock file + SIGUSR1)
- Async audio recording with callback
- Whisper submission
- Phonetic correction
- Clipboard + auto-paste
- Audio feedback (beep on start/stop)
- JSONL history logging

Each script (transcriber.py, translator.py, etc.) imports
this module and only defines what to do with the transcribed text.
============================================================
"""
import sounddevice as sd
import numpy as np
import requests
import os
import signal
import sys
import subprocess
import time
import json
from scipy.io.wavfile import write
from vocabulary import apply_phonetic_corrections

# Forzar español
os.environ['LANG'] = 'es_AR.UTF-8'
os.environ['LC_ALL'] = 'es_AR.UTF-8'

# --- SHARED CONFIG ---
WHISPER_URL = "http://localhost:8000/v1/audio/transcriptions"
FS = 16000
MIN_AUDIO_DURATION_S = 0.5
LOG_FILE = "/tmp/ai-local-stack.log"
HISTORY_DIR = os.path.expanduser("~/.local/share/ai-local-stack")

# --- LLM CONFIG (shared by transcriber_pro, translator, assistant) ---
LLM_API_TYPE = "ollama"
OLLAMA_URL = "http://localhost:11434/api/chat"
OPENAI_COMPAT_URL = "http://localhost:1234/v1/chat/completions"
LLM_MODEL = "llama3.2"

# --- AUDIO FEEDBACK SOUNDS ---
SOUND_START = "/usr/share/sounds/freedesktop/stereo/message-new-instant.oga"
SOUND_DONE = "/usr/share/sounds/freedesktop/stereo/complete.oga"
SOUND_ERROR = "/usr/share/sounds/freedesktop/stereo/dialog-error.oga"


def play_sound(sound_file):
    """Play a short audio feedback sound (non-blocking). Uses pw-play (PipeWire) or aplay."""
    try:
        if os.path.exists(sound_file):
            # Try pw-play first (PipeWire), then paplay (PulseAudio), then aplay (ALSA)
            for player in ['pw-play', 'paplay', 'aplay']:
                try:
                    subprocess.Popen(
                        [player, sound_file],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                    )
                    return
                except FileNotFoundError:
                    continue
    except Exception:
        pass


def notify(title, msg, icon="media-record", duration=3000):
    """Non-blocking GNOME notification."""
    try:
        subprocess.Popen(
            ['notify-send', '-a', 'AI Local Stack', '-i', icon, '-t', str(duration), title, msg],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
    except Exception:
        pass


def log(msg, log_file=None):
    """Silent file logging."""
    lf = log_file or LOG_FILE
    try:
        with open(lf, "a") as f:
            f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
    except Exception:
        pass


def save_to_history(mode, raw_text, final_text, audio_duration, processing_time):
    """Save each dictation to a JSONL history file."""
    try:
        os.makedirs(HISTORY_DIR, exist_ok=True)
        entry = {
            "ts": time.strftime('%Y-%m-%dT%H:%M:%S'),
            "mode": mode,
            "raw": raw_text,
            "final": final_text,
            "audio_s": round(audio_duration, 1),
            "proc_s": round(processing_time, 1)
        }
        with open(os.path.join(HISTORY_DIR, "history.jsonl"), "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass


def copy_and_paste(text):
    """Copy text to clipboard and paste with xdotool. Optimized for minimum latency."""
    if not text:
        return
        
    # 1. Copy with xsel (persists after process death)
    try:
        proc = subprocess.Popen(
            ['xsel', '--clipboard', '--input'],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        proc.communicate(input=text.encode('utf-8'))
    except FileNotFoundError:
        proc = subprocess.Popen(
            ['xclip', '-selection', 'clipboard', '-i'],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        proc.communicate(input=text.encode('utf-8'))

    # 2. Espera técnica para sincronización del portapapeles y soltar las teclas
    # Aumentado de 0.05 a 0.15 para que te dé tiempo a soltar `Super+Shift` físicamente.
    # Si soltás lento, manda Ctrl+Shift+V y falla la pegada.
    time.sleep(0.15)
    
    # 3. Forzar soltar modificadores (Fix crítico para IDEs como Cursor, VS Code, JetBrains)
    subprocess.run(
        ['xdotool', 'keyup', 'Super_L', 'Super_R', 'Shift_L', 'Shift_R', 'Control_L', 'Control_R', 'Alt_L', 'Alt_R'],
        check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    
    # 4. Pegar automáticamente (Probamos primero ctrl+v confiable)
    subprocess.run(
        ['xdotool', 'key', '--clearmodifiers', 'ctrl+v'],
        check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def transcribe_audio(audio_path, language='es'):
    """Send audio to Whisper and return raw text."""
    with open(audio_path, 'rb') as f:
        response = requests.post(
            WHISPER_URL,
            files={'file': f},
            data={'model': 'openai/whisper-large-v3-turbo', 'language': language},
            timeout=45
        )
        return response.json().get('text', '').strip()


def cleanup(lock_file, audio_file="/tmp/ai-local-stack-audio.wav"):
    """Clean up temporary files."""
    for f in [lock_file, audio_file]:
        try:
            os.unlink(f)
        except FileNotFoundError:
            pass


def ejecutar_toggle(lock_file, procesar_fn, nombre_modo="Transcriber", log_file=None):
    """
    Generic entry point for any voice mode.

    Args:
        lock_file: Path to lock file for this mode.
        procesar_fn: Function that receives (whisper_text, audio_duration) and returns final text.
        nombre_modo: Name for notifications.
        log_file: Path to log file (defaults to LOG_FILE).
    """
    lf = log_file or LOG_FILE
    audio_file = "/tmp/ai-local-stack-audio.wav"

    if os.path.exists(lock_file):
        # === SECOND CALL: stop recording ===
        try:
            with open(lock_file, "r") as f:
                pid = int(f.read().strip())
            os.kill(pid, signal.SIGUSR1)
            log(f"SIGUSR1 sent to PID {pid}", lf)
        except ProcessLookupError:
            log("Process no longer exists, cleaning lock", lf)
            cleanup(lock_file, audio_file)
        except Exception as e:
            log(f"Error stopping: {e}", lf)
            cleanup(lock_file, audio_file)
        return

    # === FIRST CALL: start recording ===
    with open(lock_file, "w") as f:
        f.write(str(os.getpid()))

    # Auto-pause media
    try:
        subprocess.run(['playerctl', '-a', 'pause'], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log("Media paused via playerctl", lf)
    except FileNotFoundError:
        pass

    play_sound(SOUND_START)
    notify(f"🔴 {nombre_modo}", "Hablá ahora. Mismo atajo para procesar.", "media-record", 10000)
    log(f"Recording started ({nombre_modo})", lf)

    audio_data = []
    recording = True

    def handle_stop(signum, frame):
        nonlocal recording
        recording = False

    signal.signal(signal.SIGUSR1, handle_stop)
    t_start = time.time()

    try:
        def callback(indata, frames, time_info, status):
            if status:
                log(f"Microphone: {status}", lf)
            audio_data.append(indata.copy())

        with sd.InputStream(samplerate=FS, channels=1, dtype='int16', callback=callback):
            while recording:
                time.sleep(0.05)
    except Exception as e:
        log(f"Microphone error: {e}", lf)
        play_sound(SOUND_ERROR)
        notify("❌ Microphone", str(e), "dialog-error")
        # Resume media on error
        try:
            subprocess.run(['playerctl', '-a', 'play'], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except FileNotFoundError:
            pass
        cleanup(lock_file, audio_file)
        sys.exit(1)

    duration_s = time.time() - t_start
    log(f"Recording finished: {duration_s:.1f}s", lf)

    if not audio_data or duration_s < MIN_AUDIO_DURATION_S:
        notify("⚠️ Too short", f"Only {duration_s:.1f}s", "dialog-warning")
        cleanup(lock_file, audio_file)
        sys.exit(0)

    # Save audio
    audio = np.concatenate(audio_data, axis=0)
    write(audio_file, FS, audio)

    # === PROCESS ===
    t_proc = time.time()

    try:
        # LAYER 1: Whisper
        t1 = time.time()
        raw_text = transcribe_audio(audio_file)
        t_whisper = time.time() - t1

        if not raw_text:
            notify("⚠️ Empty", "No speech detected.", "dialog-warning")
            cleanup(lock_file, audio_file)
            sys.exit(0)

        log(f"Whisper ({t_whisper:.1f}s): {raw_text}", lf)

        # LAYER 2: Phonetic corrections
        corrected_text = apply_phonetic_corrections(raw_text)
        if corrected_text != raw_text:
            log(f"Phonetics: {corrected_text}", lf)

        # LAYER 3+: Mode-specific processing
        t2 = time.time()
        final_text = procesar_fn(corrected_text, duration_s)
        t_proc_fn = time.time() - t2
        t_total = time.time() - t_proc

        log(f"Final ({t_proc_fn:.1f}s proc, {t_total:.1f}s total): {final_text}", lf)

        # Copy, paste and notify — all instant
        copy_and_paste(final_text)
        play_sound(SOUND_DONE)
        notify(
            f"✅ {nombre_modo} ({t_total:.1f}s)",
            final_text[:150],
            "emblem-ok",
            4000
        )

        # Save to history
        save_to_history(nombre_modo, raw_text, final_text, duration_s, t_total)

    except requests.exceptions.ConnectionError:
        play_sound(SOUND_ERROR)
        notify("❌ Connection", "Whisper is not running.", "dialog-error")
        log("Connection error", lf)
    except requests.exceptions.Timeout:
        play_sound(SOUND_ERROR)
        notify("❌ Timeout", "Whisper took too long.", "dialog-error")
        log("Timeout", lf)
    except Exception as e:
        play_sound(SOUND_ERROR)
        notify("❌ Error", str(e)[:100], "dialog-error")
        log(f"Error: {e}", lf)
    finally:
        # Resume media playback on finish (success or error)
        try:
            subprocess.run(['playerctl', '-a', 'play'], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            log("Media resumed via playerctl", lf)
        except FileNotFoundError:
            pass
        cleanup(lock_file, audio_file)

# Backwards-compatible aliases
copiar_y_pegar = copy_and_paste
transcribir_audio = transcribe_audio
