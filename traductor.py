#!/usr/bin/env python3
"""
🌎 TRADUCTOR — Dicta en español, pega en inglés técnico
Atajo: Alt+Super+T
Transcribe con Whisper en español y traduce a inglés técnico estadounidense.
"""
import re
import requests
from grabador import ejecutar_toggle, log

LOCK = "/tmp/traductor.lock"

# --- Config LLM ---
LLM_API_TYPE = "ollama"
OLLAMA_URL = "http://localhost:11434/api/chat"
OPENAI_COMPAT_URL = "http://localhost:1234/v1/chat/completions"
LLM_MODEL = "llama3.2"

SYSTEM_PROMPT = (
    "YOU ARE A SPANISH-TO-ENGLISH TRANSLATOR FOR TECHNICAL/PROFESSIONAL CONTEXTS.\n\n"
    "RULES:\n"
    "1. The input is a Spanish voice transcription. Translate it to professional US English.\n"
    "2. RESPOND ONLY with the translation inside <output>TEXT</output>.\n"
    "3. Use proper technical English. Preserve technical terms: deploy, push, commit, merge, build, API, frontend, backend.\n"
    "4. Maintain the same tone and intent. If it's casual, keep it casual in English. If formal, keep formal.\n"
    "5. NEVER add explanations, greetings or notes. ONLY the translation."
)


def procesar(texto, duracion):
    """Traduce el texto de español a inglés técnico."""
    try:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "<dictado>\nquiero deployar el frontend en Vercel y merguear la rama de staging\n</dictado>"},
            {"role": "assistant", "content": "<output>I want to deploy the frontend on Vercel and merge the staging branch.</output>"},
            {"role": "user", "content": "<dictado>\nhola che, te mando un mail con la propuesta comercial para el cliente nuevo\n</dictado>"},
            {"role": "assistant", "content": "<output>Hey, I'm sending you an email with the commercial proposal for the new client.</output>"},
            {"role": "user", "content": f"<dictado>\n{texto}\n</dictado>"}
        ]

        if LLM_API_TYPE == "openai":
            payload = {"model": LLM_MODEL, "messages": messages, "temperature": 0.3}
            res = requests.post(OPENAI_COMPAT_URL, json=payload, timeout=30)
            resultado = res.json().get('choices', [{}])[0].get('message', {}).get('content', texto).strip()
        else:
            payload = {"model": LLM_MODEL, "messages": messages, "stream": False, "options": {"temperature": 0.3}}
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
    ejecutar_toggle(LOCK, procesar, nombre_modo="Traductor EN")
