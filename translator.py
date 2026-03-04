#!/usr/bin/env python3
"""
🌎 TRANSLATOR — Dictate in Spanish, paste in technical US English
Shortcut: Super+Shift+T
Transcribes with Whisper in Spanish and translates to technical US English.
"""
import re
import requests
from recorder import ejecutar_toggle, log, LLM_API_TYPE, OLLAMA_URL, OPENAI_COMPAT_URL, LLM_MODEL

LOCK = "/tmp/translator.lock"

SYSTEM_PROMPT = (
    "YOU ARE A SPANISH-TO-ENGLISH TRANSLATOR.\n\n"
    "CRITICAL RULES:\n"
    "1. Translate the Spanish voice transcription to US English.\n"
    "2. RESPOND ONLY with the translation inside <output>TEXT</output>.\n"
    "3. TRANSLATE LITERALLY. Do NOT add, invent, or change information. Translate EXACTLY what was said.\n"
    "4. Preserve technical terms: deploy, push, commit, merge, build, API, frontend, backend.\n"
    "5. NEVER add explanations, greetings, durations or details that weren't in the original.\n"
    "6. Keep the same tone. Casual stays casual, formal stays formal."
)


def procesar(texto, duracion):
    """Traduce el texto de español a inglés técnico."""
    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "<dictado>\nquiero deployar el frontend en Vercel y mergear la rama\n</dictado>"},
            {"role": "assistant", "content": "<output>I want to deploy the frontend on Vercel and merge the branch.</output>"},
            {"role": "user", "content": "<dictado>\nhola che, tengo unas ganas de hacer un asado con vacío y chorizo\n</dictado>"},
            {"role": "assistant", "content": "<output>Hey, I really feel like having a barbecue with flank steak and chorizo.</output>"},
            {"role": "user", "content": "<dictado>\ncon mi jermu estamos laburando en un monorepo con Nest.js\n</dictado>"},
            {"role": "assistant", "content": "<output>My wife and I are working on a monorepo with Nest.js.</output>"},
            {"role": "user", "content": f"<dictado>\n{texto}\n</dictado>"}
        ]

        if LLM_API_TYPE == "openai":
            payload = {"model": LLM_MODEL, "messages": messages, "temperature": 0.1}
            res = requests.post(OPENAI_COMPAT_URL, json=payload, timeout=30)
            resultado = res.json().get('choices', [{}])[0].get('message', {}).get('content', texto).strip()
        else:
            payload = {"model": LLM_MODEL, "messages": messages, "stream": False, "options": {"temperature": 0.1}}
            res = requests.post(OLLAMA_URL, json=payload, timeout=60)
            resultado = res.json().get('message', {}).get('content', texto).strip()

        match = re.search(r'<output>(.*?)</output>', resultado, re.DOTALL | re.IGNORECASE)
        if match:
            resultado = match.group(1).strip()

        return resultado.strip()

    except Exception as e:
        log(f"Error traducción: {e}")
        return texto


if __name__ == "__main__":
    ejecutar_toggle(LOCK, procesar, nombre_modo="Translator")
