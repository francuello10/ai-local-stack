#!/usr/bin/env python3
"""
🤖 ASISTENTE — IA conversacional por voz
Atajo: Super+Shift+I
Transcribe tu voz y la envía como prompt al LLM. Pega la RESPUESTA de la IA.
Ideal para: "explicame qué hace esta función", "escribime un commit message", etc.
"""
import re
import requests
from recorder import ejecutar_toggle, log, LLM_API_TYPE, OLLAMA_URL, OPENAI_COMPAT_URL, LLM_MODEL

LOCK = "/tmp/asistente.lock"

SYSTEM_PROMPT = (
    "Sos un asistente técnico conciso. Respondé en español argentino.\n"
    "- Sé directo, no des vueltas.\n"
    "- Si te piden código, dalo limpio sin explicaciones largas.\n"
    "- Si te piden un texto (mail, commit message, etc.), dalo listo para copiar.\n"
    "- Respetá el contexto técnico: Node.js, Nest.js, Next.js, Astro, React, Odoo, Docker, Python, TypeScript.\n"
    "- Respondé SOLO dentro de <output>RESPUESTA</output>."
)


def procesar(texto, duracion):
    """Envía el texto como prompt al LLM y devuelve la respuesta."""
    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": texto}
        ]

        if LLM_API_TYPE == "openai":
            payload = {"model": LLM_MODEL, "messages": messages, "temperature": 0.7}
            res = requests.post(OPENAI_COMPAT_URL, json=payload, timeout=60)
            resultado = res.json().get('choices', [{}])[0].get('message', {}).get('content', '').strip()
        else:
            payload = {"model": LLM_MODEL, "messages": messages, "stream": False, "options": {"temperature": 0.7}}
            res = requests.post(OLLAMA_URL, json=payload, timeout=120)
            resultado = res.json().get('message', {}).get('content', '').strip()

        match = re.search(r'<output>(.*?)</output>', resultado, re.DOTALL | re.IGNORECASE)
        if match:
            resultado = match.group(1).strip()

        return resultado.strip() if resultado else "(Sin respuesta)"

    except Exception as e:
        log(f"Error asistente: {e}")
        return f"(Error: {e})"


if __name__ == "__main__":
    ejecutar_toggle(LOCK, procesar, nombre_modo="Asistente IA")
