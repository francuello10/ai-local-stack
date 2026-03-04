#!/usr/bin/env python3
"""
⚡ STREAMER — Realtime streaming transcription
Shortcut: Super+Shift+R
Transcribes audio in chunks as you speak and types text at the cursor in realtime.
Uses Whisper + Phonetic corrections. No LLM (speed is critical for streaming).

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
CHUNK_DURATION_S = 3       # Process audio every N seconds
MIN_CHUNK_SAMPLES = FS * 1  # At least 1 second of audio to process
SILENCE_THRESHOLD = 300     # RMS threshold for silence detection
AUDIO_FILE = "/tmp/streamer_chunk.wav"


def type_text(text):
    """Type text at cursor position using xdotool, character by character."""
    if not text:
        return
    # Use xdotool type for natural character-by-character insertion
    subprocess.run(
        ['xdotool', 'type', '--clearmodifiers', '--delay', '0', text],
        check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def transcribe_chunk(audio_data):
    """Send audio chunk to Whisper and return text."""
    try:
        audio = np.concatenate(audio_data, axis=0)

        # Skip if audio is too quiet (silence)
        rms = np.sqrt(np.mean(audio.astype(np.float32) ** 2))
        if rms < SILENCE_THRESHOLD:
            return ""

        write(AUDIO_FILE, FS, audio)

        with open(AUDIO_FILE, 'rb') as f:
            response = requests.post(
                WHISPER_URL,
                files={'file': f},
                data={'model': 'openai/whisper-large-v3-turbo', 'language': 'es'},
                timeout=15
            )
            text = response.json().get('text', '').strip()

        # Apply phonetic corrections
        if text:
            text = apply_phonetic_corrections(text)

        return text

    except requests.exceptions.ConnectionError:
        log("Streamer: Whisper connection error", LOG_FILE)
        return ""
    except requests.exceptions.Timeout:
        log("Streamer: Whisper timeout on chunk", LOG_FILE)
        return ""
    except Exception as e:
        log(f"Streamer: chunk error: {e}", LOG_FILE)
        return ""


def run_streaming():
    """Main streaming loop: record in chunks, transcribe, type at cursor."""
    play_sound(SOUND_START)
    notify("⚡ Streaming", "Hablá — el texto aparece en tiempo real. Mismo atajo para parar.", "media-record", 10000)
    log("Streaming started", LOG_FILE)

    streaming = True
    all_text = []
    t_start = time.time()

    def handle_stop(signum, frame):
        nonlocal streaming
        streaming = False

    signal.signal(signal.SIGUSR1, handle_stop)

    # Audio buffer that accumulates samples
    audio_buffer = []
    buffer_lock = threading.Lock()

    def audio_callback(indata, frames, time_info, status):
        if status:
            log(f"Streamer mic: {status}", LOG_FILE)
        with buffer_lock:
            audio_buffer.append(indata.copy())

    try:
        with sd.InputStream(samplerate=FS, channels=1, dtype='int16', callback=audio_callback):
            last_process_time = time.time()

            while streaming:
                time.sleep(0.1)

                # Check if enough time has passed to process a chunk
                elapsed = time.time() - last_process_time
                if elapsed >= CHUNK_DURATION_S:
                    # Grab the buffer
                    with buffer_lock:
                        if len(audio_buffer) == 0:
                            last_process_time = time.time()
                            continue
                        chunk_data = list(audio_buffer)
                        audio_buffer.clear()

                    # Check if enough audio
                    total_samples = sum(len(c) for c in chunk_data)
                    if total_samples < MIN_CHUNK_SAMPLES:
                        last_process_time = time.time()
                        continue

                    # Transcribe in current thread (blocking but that's ok — we buffer audio)
                    text = transcribe_chunk(chunk_data)
                    if text:
                        # Filter out Whisper hallucinations on silence
                        lower = text.lower().strip()
                        hallucinations = [
                            "subtítulos", "subtitulos", "gracias", "¡suscríbete",
                            "music", "música", "you", "thank", "bye"
                        ]
                        if any(h in lower for h in hallucinations) and len(text) < 30:
                            log(f"Streamer: filtered hallucination: {text}", LOG_FILE)
                        else:
                            # Type at cursor with a space separator
                            separator = " " if all_text else ""
                            type_text(separator + text)
                            all_text.append(text)
                            log(f"Streamer chunk: {text}", LOG_FILE)

                    last_process_time = time.time()

        # Process any remaining audio in buffer
        with buffer_lock:
            if len(audio_buffer) > 0:
                chunk_data = list(audio_buffer)
                audio_buffer.clear()
                total_samples = sum(len(c) for c in chunk_data)
                if total_samples >= MIN_CHUNK_SAMPLES:
                    text = transcribe_chunk(chunk_data)
                    if text:
                        separator = " " if all_text else ""
                        type_text(separator + text)
                        all_text.append(text)
                        log(f"Streamer final chunk: {text}", LOG_FILE)

    except Exception as e:
        log(f"Streamer error: {e}", LOG_FILE)
        play_sound(SOUND_ERROR)
        notify("❌ Streamer Error", str(e)[:100], "dialog-error")

    duration_s = time.time() - t_start
    full_text = " ".join(all_text)
    log(f"Streaming finished: {duration_s:.1f}s, {len(all_text)} chunks, text: {full_text[:200]}", LOG_FILE)

    play_sound(SOUND_DONE)
    notify(
        f"⚡ Streaming done ({duration_s:.0f}s)",
        f"{len(all_text)} chunks typed" if all_text else "No speech detected",
        "emblem-ok", 3000
    )

    if full_text:
        save_to_history("Streamer", full_text, full_text, duration_s, duration_s)

    # Cleanup
    try:
        os.unlink(AUDIO_FILE)
    except FileNotFoundError:
        pass


if __name__ == "__main__":
    if os.path.exists(LOCK):
        # Second call: stop streaming
        try:
            with open(LOCK, "r") as f:
                pid = int(f.read().strip())
            os.kill(pid, signal.SIGUSR1)
            log(f"Streamer: SIGUSR1 sent to PID {pid}", LOG_FILE)
        except ProcessLookupError:
            log("Streamer: process gone, cleaning lock", LOG_FILE)
            os.unlink(LOCK)
        except Exception as e:
            log(f"Streamer: stop error: {e}", LOG_FILE)
            try:
                os.unlink(LOCK)
            except:
                pass
    else:
        # First call: start streaming
        with open(LOCK, "w") as f:
            f.write(str(os.getpid()))
        try:
            run_streaming()
        finally:
            try:
                os.unlink(LOCK)
            except:
                pass
