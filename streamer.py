#!/usr/bin/env python3
"""
⚡ STREAMER — Realtime streaming transcription
Shortcut: Super+Shift+R
Transcribes audio with a sliding window approach: accumulates all audio
and re-transcribes periodically, typing only NEW text at the cursor.

Flow:
  1. Press Super+Shift+R → starts streaming (beep!)
  2. Speak naturally — text appears at cursor as you talk
  3. Press Super+Shift+R again → stops streaming (done beep!)
"""
import sounddevice as sd
import numpy as np
import requests
import os
import signal
import sys
import subprocess
import time
import threading
from scipy.io.wavfile import write
from vocabulary import apply_phonetic_corrections
from recorder import (
    play_sound, notify, log, save_to_history,
    WHISPER_URL, FS, LOG_FILE,
    SOUND_START, SOUND_DONE, SOUND_ERROR
)

LOCK = "/tmp/streamer.lock"
UPDATE_INTERVAL_S = 2.0     # Re-transcribe every N seconds
AUDIO_FILE = "/tmp/streamer_chunk.wav"
MAX_AUDIO_S = 30            # Max audio window (Whisper's chunk_length_s)


def type_text(text):
    """Type text at cursor position using xdotool."""
    if not text:
        return
    try:
        subprocess.run(
            ['xdotool', 'type', '--clearmodifiers', '--delay', '0', text],
            check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=5
        )
    except Exception as e:
        log(f"Streamer: xdotool type error: {e}", LOG_FILE)


def delete_chars(n):
    """Delete n characters at cursor using xdotool (backspace)."""
    if n <= 0:
        return
    try:
        for _ in range(n):
            subprocess.run(
                ['xdotool', 'key', '--clearmodifiers', 'BackSpace'],
                check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=2
            )
    except Exception as e:
        log(f"Streamer: xdotool delete error: {e}", LOG_FILE)


def transcribe_full(audio_np):
    """Send accumulated audio to Whisper and return full text."""
    try:
        write(AUDIO_FILE, FS, audio_np)
        t0 = time.time()
        with open(AUDIO_FILE, 'rb') as f:
            response = requests.post(
                WHISPER_URL,
                files={'file': f},
                data={'model': 'openai/whisper-large-v3-turbo', 'language': 'es'},
                timeout=20
            )
            text = response.json().get('text', '').strip()
        elapsed = time.time() - t0

        if text:
            text = apply_phonetic_corrections(text)

        log(f"Streamer: Whisper ({elapsed:.1f}s): '{text}'", LOG_FILE)
        return text

    except requests.exceptions.ConnectionError:
        log("Streamer: Whisper connection error", LOG_FILE)
        return None
    except Exception as e:
        log(f"Streamer: transcribe error: {e}", LOG_FILE)
        return None


def run_streaming():
    """Main streaming loop with sliding window re-transcription."""
    play_sound(SOUND_START)
    notify("⚡ Streaming", "Hablá — el texto aparece en tiempo real. Mismo atajo para parar.", "media-record", 10000)
    log("Streaming started", LOG_FILE)

    streaming = True
    t_start = time.time()

    def handle_stop(signum, frame):
        nonlocal streaming
        streaming = False

    signal.signal(signal.SIGUSR1, handle_stop)

    # Audio buffer
    audio_buffer = []
    buffer_lock = threading.Lock()

    def audio_callback(indata, frames, time_info, status):
        if status:
            log(f"Streamer mic: {status}", LOG_FILE)
        with buffer_lock:
            audio_buffer.append(indata.copy())

    # Track what we've already typed
    last_typed_text = ""
    typed_len = 0  # Characters currently typed on screen

    try:
        with sd.InputStream(samplerate=FS, channels=1, dtype='int16', callback=audio_callback):
            last_process_time = time.time()

            while streaming:
                time.sleep(0.05)

                elapsed = time.time() - last_process_time
                if elapsed >= UPDATE_INTERVAL_S:
                    # Build full audio from buffer
                    with buffer_lock:
                        if len(audio_buffer) == 0:
                            last_process_time = time.time()
                            continue
                        all_audio = list(audio_buffer)

                    full_audio = np.concatenate(all_audio, axis=0)

                    # Trim to max window (keep last MAX_AUDIO_S seconds)
                    max_samples = FS * MAX_AUDIO_S
                    if len(full_audio) > max_samples:
                        full_audio = full_audio[-max_samples:]

                    # Check minimum audio (at least 1 second)
                    if len(full_audio) < FS:
                        last_process_time = time.time()
                        continue

                    # Transcribe the FULL accumulated audio
                    new_full_text = transcribe_full(full_audio)

                    if new_full_text is None:
                        last_process_time = time.time()
                        continue

                    # Compare with what we already typed
                    if new_full_text and new_full_text != last_typed_text:
                        # Find what's new — if the new text starts with the old text,
                        # just type the difference. Otherwise, delete and retype.
                        if new_full_text.startswith(last_typed_text) and last_typed_text:
                            # Just append the new part
                            new_part = new_full_text[len(last_typed_text):]
                            if new_part:
                                type_text(new_part)
                                log(f"Streamer append: '{new_part}'", LOG_FILE)
                        elif last_typed_text == "":
                            # First chunk — just type it
                            type_text(new_full_text)
                            log(f"Streamer first: '{new_full_text}'", LOG_FILE)
                        else:
                            # Text changed — delete old and type new
                            delete_chars(typed_len)
                            type_text(new_full_text)
                            log(f"Streamer replace: '{new_full_text}'", LOG_FILE)

                        last_typed_text = new_full_text
                        typed_len = len(new_full_text)

                    last_process_time = time.time()

    except Exception as e:
        log(f"Streamer error: {e}", LOG_FILE)
        play_sound(SOUND_ERROR)
        notify("❌ Streamer Error", str(e)[:100], "dialog-error")

    # Final transcription of all audio
    log("Streamer: final transcription pass...", LOG_FILE)
    with buffer_lock:
        if len(audio_buffer) > 0:
            full_audio = np.concatenate(audio_buffer, axis=0)
            max_samples = FS * MAX_AUDIO_S
            if len(full_audio) > max_samples:
                full_audio = full_audio[-max_samples:]
            if len(full_audio) >= FS:
                final_text = transcribe_full(full_audio)
                if final_text and final_text != last_typed_text:
                    delete_chars(typed_len)
                    type_text(final_text)
                    last_typed_text = final_text
                    typed_len = len(final_text)
                    log(f"Streamer final: '{final_text}'", LOG_FILE)

    duration_s = time.time() - t_start
    log(f"Streaming finished: {duration_s:.1f}s, text: {last_typed_text[:200]}", LOG_FILE)

    play_sound(SOUND_DONE)
    notify(
        f"⚡ Done ({duration_s:.0f}s)",
        last_typed_text[:150] if last_typed_text else "No speech detected",
        "emblem-ok", 3000
    )

    if last_typed_text:
        save_to_history("Streamer", last_typed_text, last_typed_text, duration_s, duration_s)

    # Cleanup
    try:
        os.unlink(AUDIO_FILE)
    except FileNotFoundError:
        pass


if __name__ == "__main__":
    if os.path.exists(LOCK):
        try:
            with open(LOCK, "r") as f:
                pid = int(f.read().strip())
            os.kill(pid, signal.SIGUSR1)
            log(f"Streamer: SIGUSR1 sent to PID {pid}", LOG_FILE)
        except ProcessLookupError:
            log("Streamer: process gone, cleaning lock", LOG_FILE)
            try:
                os.unlink(LOCK)
            except:
                pass
        except Exception as e:
            log(f"Streamer: stop error: {e}", LOG_FILE)
            try:
                os.unlink(LOCK)
            except:
                pass
    else:
        with open(LOCK, "w") as f:
            f.write(str(os.getpid()))
        try:
            run_streaming()
        finally:
            try:
                os.unlink(LOCK)
            except:
                pass
