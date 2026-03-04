"""
============================================================
GRABADOR.PY - Motor de grabación compartido
============================================================
Módulo base que maneja:
- Toggle por hotkey (lock file + SIGUSR1)
- Grabación de audio con callback asíncrono
- Envío a Whisper
- Corrección fonética
- Clipboard + auto-paste

Cada script (dictador.py, traductor.py, etc.) importa este
módulo y solo define qué hacer con el texto transcrito.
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
from scipy.io.wavfile import write
from vocabulario import aplicar_correcciones_foneticas

# Forzar español
os.environ['LANG'] = 'es_AR.UTF-8'
os.environ['LC_ALL'] = 'es_AR.UTF-8'

# --- CONFIGURACIÓN COMPARTIDA ---
WHISPER_URL = "http://localhost:8000/v1/audio/transcriptions"
FS = 16000
MIN_AUDIO_DURATION_S = 0.5

# --- CONFIG LLM (compartida por dictador_pro, traductor, asistente) ---
LLM_API_TYPE = "ollama"
OLLAMA_URL = "http://localhost:11434/api/chat"
OPENAI_COMPAT_URL = "http://localhost:1234/v1/chat/completions"
LLM_MODEL = "llama3.2"


def notify(title, msg, icon="media-record", duration=3000):
    """Notificación GNOME no-bloqueante."""
    try:
        subprocess.Popen(
            ['notify-send', '-a', 'AI Local Stack', '-i', icon, '-t', str(duration), title, msg],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
    except Exception:
        pass


def log(msg, log_file="/tmp/dictador.log"):
    """Log silencioso a archivo."""
    try:
        with open(log_file, "a") as f:
            f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
    except Exception:
        pass


def copiar_y_pegar(texto):
    """Copia texto al clipboard y pega con xdotool. Optimizado para mínima latencia."""
    # 1. Copiar con xsel (persiste tras muerte del proceso)
    try:
        proc = subprocess.Popen(
            ['xsel', '--clipboard', '--input'],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        proc.communicate(input=texto.encode('utf-8'))
    except FileNotFoundError:
        proc = subprocess.Popen(
            ['xclip', '-selection', 'clipboard', '-i'],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        proc.communicate(input=texto.encode('utf-8'))

    # 2. Pegar — delay mínimo para que el clipboard se sincronice
    time.sleep(0.05)
    subprocess.run(
        ['xdotool', 'key', '--clearmodifiers', 'ctrl+v'],
        check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def transcribir_audio(audio_path, language='es'):
    """Envía audio a Whisper y devuelve texto crudo."""
    with open(audio_path, 'rb') as f:
        response = requests.post(
            WHISPER_URL,
            files={'file': f},
            data={'model': 'openai/whisper-large-v3-turbo', 'language': language},
            timeout=45
        )
        return response.json().get('text', '').strip()


def cleanup(lock_file, audio_file="/tmp/dictador_audio.wav"):
    """Limpia archivos temporales."""
    for f in [lock_file, audio_file]:
        try:
            os.unlink(f)
        except FileNotFoundError:
            pass


def ejecutar_toggle(lock_file, procesar_fn, nombre_modo="Dictador", log_file="/tmp/dictador.log"):
    """
    Entry point genérico para cualquier modo.
    
    Args:
        lock_file: Ruta al archivo de lock para este modo.
        procesar_fn: Función que recibe (texto_whisper, duracion_audio) y devuelve texto final.
        nombre_modo: Nombre para las notificaciones.
        log_file: Ruta del archivo de log.
    """
    audio_file = "/tmp/dictador_audio.wav"

    if os.path.exists(lock_file):
        # === SEGUNDA LLAMADA: detener grabación ===
        try:
            with open(lock_file, "r") as f:
                pid = int(f.read().strip())
            os.kill(pid, signal.SIGUSR1)
            log(f"Señal SIGUSR1 enviada a PID {pid}", log_file)
        except ProcessLookupError:
            log("Proceso ya no existe, limpiando lock", log_file)
            cleanup(lock_file, audio_file)
        except Exception as e:
            log(f"Error deteniendo: {e}", log_file)
            cleanup(lock_file, audio_file)
        return

    # === PRIMERA LLAMADA: iniciar grabación ===
    with open(lock_file, "w") as f:
        f.write(str(os.getpid()))

    notify(f"🔴 {nombre_modo}", "Hablá ahora. Mismo atajo para procesar.", "media-record", 10000)
    log(f"Grabación iniciada ({nombre_modo})", log_file)

    audio_data = []
    grabando = True

    def handle_stop(signum, frame):
        nonlocal grabando
        grabando = False

    signal.signal(signal.SIGUSR1, handle_stop)
    t_start = time.time()

    try:
        def callback(indata, frames, time_info, status):
            if status:
                log(f"Micrófono: {status}", log_file)
            audio_data.append(indata.copy())

        with sd.InputStream(samplerate=FS, channels=1, dtype='int16', callback=callback):
            while grabando:
                time.sleep(0.05)
    except Exception as e:
        log(f"Error de micrófono: {e}", log_file)
        notify("❌ Micrófono", str(e), "dialog-error")
        cleanup(lock_file, audio_file)
        sys.exit(1)

    duration_s = time.time() - t_start
    log(f"Grabación terminada: {duration_s:.1f}s", log_file)

    if not audio_data or duration_s < MIN_AUDIO_DURATION_S:
        notify("⚠️ Muy corto", f"Solo {duration_s:.1f}s", "dialog-warning")
        cleanup(lock_file, audio_file)
        sys.exit(0)

    # Guardar audio
    audio = np.concatenate(audio_data, axis=0)
    write(audio_file, FS, audio)

    # === PROCESAR ===
    t_proc = time.time()

    try:
        # CAPA 1: Whisper
        t1 = time.time()
        raw_text = transcribir_audio(audio_file)
        t_whisper = time.time() - t1

        if not raw_text:
            notify("⚠️ Vacío", "No se detectó voz.", "dialog-warning")
            cleanup(lock_file, audio_file)
            sys.exit(0)

        log(f"Whisper ({t_whisper:.1f}s): {raw_text}", log_file)

        # CAPA 2: Fonética
        texto_fonetica = aplicar_correcciones_foneticas(raw_text)
        if texto_fonetica != raw_text:
            log(f"Fonética: {texto_fonetica}", log_file)

        # CAPA 3+: Procesamiento específico del modo
        t2 = time.time()
        final_text = procesar_fn(texto_fonetica, duration_s)
        t_proc_fn = time.time() - t2
        t_total = time.time() - t_proc

        log(f"Final ({t_proc_fn:.1f}s proc, {t_total:.1f}s total): {final_text}", log_file)

        # Copiar, pegar y notificar — todo instantáneo
        copiar_y_pegar(final_text)
        notify(
            f"✅ {nombre_modo} ({t_total:.1f}s)",
            final_text[:150],
            "emblem-ok",
            4000
        )

    except requests.exceptions.ConnectionError:
        notify("❌ Conexión", "Whisper no está corriendo.", "dialog-error")
        log("Error de conexión", log_file)
    except requests.exceptions.Timeout:
        notify("❌ Timeout", "Whisper tardó demasiado.", "dialog-error")
        log("Timeout", log_file)
    except Exception as e:
        notify("❌ Error", str(e)[:100], "dialog-error")
        log(f"Error: {e}", log_file)
    finally:
        cleanup(lock_file, audio_file)
