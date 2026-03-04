#!/usr/bin/env python3
"""
🎙️ DICTADOR — Transcriptor puro (Whisper + Fonética)
Atajo: Super+Shift+D
El más rápido (~1s). Sin LLM, sin censura. Whisper + fonética y listo.
"""
from grabador import ejecutar_toggle

LOCK = "/tmp/dictador.lock"

def procesar(texto, duracion):
    """No hace nada extra — devuelve el texto tal cual salió de Whisper+Fonética."""
    return texto

if __name__ == "__main__":
    ejecutar_toggle(LOCK, procesar, nombre_modo="Dictador")
