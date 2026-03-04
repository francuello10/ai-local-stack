#!/usr/bin/env python3
"""
🎙️ TRANSCRIBER — Pure transcription (Whisper + Phonetics)
Shortcut: Super+Shift+D
Fastest mode (~1s). No LLM, no censorship. Raw Whisper + phonetic corrections.
"""
from recorder import ejecutar_toggle

LOCK = "/tmp/transcriber.lock"

def procesar(texto, duracion):
    """Pass-through — returns text as-is from Whisper+Phonetics."""
    return texto

if __name__ == "__main__":
    ejecutar_toggle(LOCK, procesar, nombre_modo="Transcriber")
