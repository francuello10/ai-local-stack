#!/usr/bin/env python3
"""
⚡ STREAMER — Realtime streaming transcription with live LLM polish
Shortcut: Super+Shift+R

Text appears at cursor as you speak (raw Whisper every ~2s).
Every ~3 cycles, the LLM reformulates the entire text in-place
(select all typed text → replace with polished version).

Flow:
  1. Press Super+Shift+R → starts streaming (beep!)
  2. Speak naturally — text appears and gets polished live
  3. Press Super+Shift+R again → final LLM pass + done beep
"""
import sounddevice as sd
import numpy as np
import requests
import re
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
    WHISPER_URL, FS, LOG_FILE, LLM_API_TYPE, OLLAMA_URL, OPENAI_COMPAT_URL, LLM_MODEL,
    SOUND_START, SOUND_DONE, SOUND_ERROR
)

LOCK = "/tmp/streamer.lock"
UPDATE_INTERVAL_S = 2.0     # Re-transcribe every N seconds
LLM_EVERY_N_CYCLES = 3     # Run LLM polish every N Whisper cycles
AUDIO_FILE = "/tmp/streamer_chunk.wav"
MAX_AUDIO_S = 30            # Max audio window


def type_text(text):
    """Type text at cursor position using xdotool."""
    if not text:
        return
    try:
        subprocess.run(
            ['xdotool', 'type', '--clearmodifiers', '--delay', '0', text],
            check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=10
        )
    except Exception as e:
        log(f"Streamer: xdotool type error: {e}", LOG_FILE)


def select_and_replace(old_len, new_text):
    """Select old_len characters backwards from cursor, then type new text (replacing selection)."""
    if old_len <= 0 or not new_text:
        return
    try:
        # Select old text: Shift+Home would work in single line, but for multi-scenario
        # we use shift+left * N chars to select backwards
        # Faster approach: select all typed text with shift+left repeated
        # Even faster: use xdotool to send key combos in batch
        keys = ['shift+Left'] * old_len
        # Send in batches of 50 for speed
        for i in range(0, len(keys), 50):
            batch = keys[i:i+50]
            subprocess.run(
                ['xdotool', 'key', '--clearmodifiers', '--delay', '0'] + batch,
                check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=5
            )
        # Now type new text (replaces selection)
        type_text(new_text)
    except Exception as e:
        log(f"Streamer: select_and_replace error: {e}", LOG_FILE)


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

        log(f"Streamer Whisper ({elapsed:.1f}s): '{text}'", LOG_FILE)
        return text
    except Exception as e:
        log(f"Streamer: transcribe error: {e}", LOG_FILE)
        return None


LLM_SYSTEM = (
    "ERES UN CORRECTOR DE DICTADO POR VOZ EN TIEMPO REAL. RESPONDÉ SIEMPRE EN ESPAÑOL ARGENTINO.\n\n"
    "REGLAS:\n"
    "1. Corregí puntuación, tildes, mayúsculas.\n"
    "2. Si el usuario se corrige ('no, perdón', 'o mejor'), mantené SÓLO la versión final.\n"
    "3. Remové muletillas (eh, este, o sea, digamos) si quedaron.\n"
    "4. PROHIBIDO agregar, inventar o cambiar el significado. Solo pulir.\n"
    "5. PROHIBIDO traducir. El output es en español.\n"
    "6. Respondé SOLO con el texto corregido dentro de <output>TEXTO</output>."
)

def llm_polish(raw_text):
    """Send text to LLM for polishing. Returns polished text or original on failure."""
    try:
        t0 = time.time()
        messages = [
            {"role": "system", "content": LLM_SYSTEM},
            {"role": "user", "content": f"CORRIGE:\n<dictado>\n{raw_text}\n</dictado>"}
        ]

        if LLM_API_TYPE == "openai":
            payload = {"model": LLM_MODEL, "messages": messages, "temperature": 0.1}
            res = requests.post(OPENAI_COMPAT_URL, json=payload, timeout=15)
            result = res.json().get('choices', [{}])[0].get('message', {}).get('content', raw_text).strip()
        else:
            payload = {"model": LLM_MODEL, "messages": messages, "stream": False, "options": {"temperature": 0.1}}
            res = requests.post(OLLAMA_URL, json=payload, timeout=15)
            result = res.json().get('message', {}).get('content', raw_text).strip()

        match = re.search(r'<output>(.*?)</output>', result, re.DOTALL | re.IGNORECASE)
        if match:
            result = match.group(1).strip()

        elapsed = time.time() - t0
        log(f"Streamer LLM ({elapsed:.1f}s): '{result}'", LOG_FILE)
        return result

    except Exception as e:
        log(f"Streamer: LLM error: {e}", LOG_FILE)
        return raw_text


def run_streaming():
    """Main streaming loop with live LLM polish."""
    
    # Auto-pause media
    try:
        subprocess.run(['playerctl', '-a', 'pause'], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log("Streamer: Media paused via playerctl", LOG_FILE)
    except FileNotFoundError:
        pass

    play_sound(SOUND_START)
    notify("⚡ Streaming", "Hablá — texto en tiempo real con pulido automático.", "media-record", 10000)
    log("Streaming started", LOG_FILE)

    streaming = True
    t_start = time.time()

    def handle_stop(signum, frame):
        nonlocal streaming
        streaming = False

    signal.signal(signal.SIGUSR1, handle_stop)

    audio_buffer = []
    buffer_lock = threading.Lock()

    def audio_callback(indata, frames, time_info, status):
        if status:
            log(f"Streamer mic: {status}", LOG_FILE)
        with buffer_lock:
            audio_buffer.append(indata.copy())

    # State tracking
    chars_on_screen = 0     # How many chars are currently typed on screen
    current_text = ""       # What's currently displayed
    cycle_count = 0         # Count Whisper cycles for LLM timing

    try:
        with sd.InputStream(samplerate=FS, channels=1, dtype='int16', callback=audio_callback):
            last_process_time = time.time()

            while streaming:
                time.sleep(0.05)

                elapsed = time.time() - last_process_time
                if elapsed >= UPDATE_INTERVAL_S:
                    with buffer_lock:
                        if len(audio_buffer) == 0:
                            last_process_time = time.time()
                            continue
                        all_audio = list(audio_buffer)

                    full_audio = np.concatenate(all_audio, axis=0)
                    max_samples = FS * MAX_AUDIO_S
                    if len(full_audio) > max_samples:
                        full_audio = full_audio[-max_samples:]

                    if len(full_audio) < FS:
                        last_process_time = time.time()
                        continue

                    # --- WHISPER PASS ---
                    raw_text = transcribe_full(full_audio)

                    if not raw_text:
                        last_process_time = time.time()
                        continue

                    cycle_count += 1

                    # --- LLM POLISH (every N cycles) ---
                    if cycle_count % LLM_EVERY_N_CYCLES == 0 and chars_on_screen > 0:
                        polished = llm_polish(raw_text)
                        if polished and polished != current_text:
                            select_and_replace(chars_on_screen, polished)
                            chars_on_screen = len(polished)
                            current_text = polished
                            log(f"Streamer polished: '{polished}'", LOG_FILE)
                    else:
                        # --- RAW APPEND (fast, every cycle) ---
                        raw_words = raw_text.split()
                        current_words = current_text.split() if current_text else []

                        if len(raw_words) > len(current_words):
                            new_part = " ".join(raw_words[len(current_words):])
                            separator = " " if current_text else ""
                            type_text(separator + new_part)
                            chars_on_screen += len(separator + new_part)
                            current_text = raw_text
                            log(f"Streamer +{len(raw_words) - len(current_words)}w: '{new_part}'", LOG_FILE)

                    last_process_time = time.time()

    except Exception as e:
        log(f"Streamer error: {e}", LOG_FILE)
        play_sound(SOUND_ERROR)
        notify("❌ Streamer", str(e)[:100], "dialog-error")

    # --- FINAL LLM PASS ---
    log("Streamer: final LLM pass...", LOG_FILE)
    with buffer_lock:
        if len(audio_buffer) > 0:
            full_audio = np.concatenate(audio_buffer, axis=0)
            max_samples = FS * MAX_AUDIO_S
            if len(full_audio) > max_samples:
                full_audio = full_audio[-max_samples:]
            if len(full_audio) >= FS:
                final_raw = transcribe_full(full_audio)
                if final_raw:
                    final_polished = llm_polish(final_raw)
                    if final_polished and chars_on_screen > 0:
                        select_and_replace(chars_on_screen, final_polished)
                        current_text = final_polished
                        chars_on_screen = len(final_polished)
                        log(f"Streamer final polish: '{final_polished}'", LOG_FILE)

    duration_s = time.time() - t_start
    log(f"Streaming done: {duration_s:.1f}s, text: {current_text[:200]}", LOG_FILE)

    play_sound(SOUND_DONE)
    notify(
        f"⚡ Done ({duration_s:.0f}s)",
        current_text[:150] if current_text else "No speech",
        "emblem-ok", 3000
    )

    if current_text:
        save_to_history("Streamer", current_text, current_text, duration_s, duration_s)

    try:
        os.unlink(AUDIO_FILE)
    except FileNotFoundError:
        pass

    # Resume media playback on finish
    try:
        subprocess.run(['playerctl', '-a', 'play'], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log("Streamer: Media resumed via playerctl", LOG_FILE)
    except FileNotFoundError:
        pass


if __name__ == "__main__":
    if os.path.exists(LOCK):
        try:
            with open(LOCK, "r") as f:
                pid = int(f.read().strip())
            os.kill(pid, signal.SIGUSR1)
            log(f"Streamer: stop signal sent to PID {pid}", LOG_FILE)
        except ProcessLookupError:
            log("Streamer: process gone, cleaning lock", LOG_FILE)
            try: os.unlink(LOCK)
            except: pass
        except Exception as e:
            log(f"Streamer: stop error: {e}", LOG_FILE)
            try: os.unlink(LOCK)
            except: pass
    else:
        with open(LOCK, "w") as f:
            f.write(str(os.getpid()))
        try:
            run_streaming()
        finally:
            try: os.unlink(LOCK)
            except: pass
