from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from transformers import pipeline
import torch
import os
import io

app = FastAPI()

# Verifica si AMD GPU y ROCm está activo
device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"============================================================")
print(f"Transcriptor Device: {device} (Si dice cpu y tu placa es AMD, ROCm no enganchó)")
if device == "cuda":
    print(f"GPU Model: {torch.cuda.get_device_name(0)}")
print(f"============================================================")

model_name = os.getenv("WHISPER_MODEL", "openai/whisper-medium")

print(f"Cargando modelo '{model_name}' en memoria VRAM. Esto tomará unos segundos...")
# Usamos pipeline. Automatic-speech-recognition
pipe = pipeline(
    "automatic-speech-recognition",
    model=model_name,
    chunk_length_s=30,
    device=device,
    model_kwargs={"attn_implementation": "sdpa"} # Best practice: Flash Attention for PyTorch 2.0+
)
print("✅ Modelo cargado y listo para recibir audio.")

# ============================================================
# ENDPOINT DE TRANSCRIPCIÓN
# ============================================================
@app.post("/v1/audio/transcriptions")
async def transcribe(file: UploadFile = File(...), model: str = Form("openai/whisper-large-v3-turbo"), language: str = Form("es")):
    try:
        # FastAPI recibe el audio en file.file
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Archivo vacío.")
            
        with open("temp_audio.wav", "wb") as f:
            f.write(content)

        # Inferencia con ROCm
        gen_kwargs = {"language": language} if language else {}
        result = pipe(
            "temp_audio.wav", 
            generate_kwargs=gen_kwargs,
            return_timestamps=True
        )
        
        return {"text": result["text"]}
    except Exception as e:
        print(f"Error procesando audio: {e}")
        raise HTTPException(status_code=500, detail=str(e))
