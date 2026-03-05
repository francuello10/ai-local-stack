# 🎙️ AI Local Stack

**100% local voice-to-text suite powered by AMD GPU.** No cloud, no APIs, no subscriptions, no limits. Runs entirely on your hardware with ROCm.

5 voice modes via keyboard shortcuts. Fully invisible: no terminal, no windows. Audio feedback beeps + GNOME notifications. Text appears where your cursor is.

---

## ⌨️ Shortcuts

| Shortcut | Mode | Description | Speed |
|----------|------|-------------|-------|
| **`Super+Shift+D`** | 🎙️ Transcriber | Pure transcription (Whisper + phonetic dictionary) | ⚡ ~1s |
| **`Super+Shift+F`** | ✨ Transcriber PRO | Polished (+ LLM for punctuation, auto-correction, app-aware tone) | 🔄 ~2-3s |
| **`Super+Shift+T`** | 🌎 Translator | Dictate in Spanish, paste in technical US English | 🌎 ~2s |
| **`Super+Shift+I`** | 🤖 AI Assistant | Dictate a prompt, paste the AI's response | 🤖 ~3-6s |
| **`Super+Shift+R`** | ⚡ Streamer | **Realtime** — text appears at cursor as you speak | ⚡ ~3s chunks |

**Flow (all modes):**
1. Press shortcut → 🔊 beep + 🔴 recording notification
2. Speak naturally
3. Press same shortcut → 🔊 done beep + ✅ text pasted at cursor

> **Streamer mode** is different: text appears *while* you speak, in ~3s chunks. No paste at the end.

---

## 🆚 How We Compare

| Feature | AI Local Stack | Typeless | SuperWhisper | Otter.ai | Deepgram |
|---------|---------------|----------|-------------|----------|---------|
| **Price** | **Free forever** | $9.99/mo | $8/mo | $16.99/mo | Pay-per-use |
| **Privacy** | **100% local** | Cloud processed | Local | Cloud | Cloud |
| **Word limit** | **∞ Unlimited** | 4000/week (free) | Unlimited | 300/mo (free) | Pay-per-minute |
| **Latency** | **~1s** | ~2-3s | ~1-2s | ~3-5s | ~0.15s (API) |
| **Realtime streaming** | ✅ Streamer mode | ✅ | ✅ | ❌ | ✅ (API) |
| **Filler word removal** | ✅ | ✅ | ✅ | ❌ | ❌ |
| **Auto-correction** | ✅ (PRO mode) | ✅ | ✅ | ❌ | ❌ |
| **App-aware tone** | ✅ (PRO mode) | ✅ | ✅ | ❌ | ❌ |
| **Personal dictionary** | ✅ 130+ regex entries | ✅ | ✅ | Limited | ✅ (prompts) |
| **Translation** | ✅ ES→EN | ✅ | ❌ | ❌ | ❌ |
| **AI Assistant** | ✅ Voice→AI→paste | ✅ "Ask anything" | ✅ | ❌ | ❌ |
| **Dictation history** | ✅ JSONL | ✅ | ✅ | ✅ | ❌ |
| **Audio feedback** | ✅ Beep start/done | ❌ | ✅ | ❌ | N/A |
| **Anti-censorship** | ✅ Your model | ❌ Cloud filters | ✅ Local | ❌ | ❌ |
| **Works offline** | ✅ | ❌ | ✅ | ❌ | ❌ |
| **CLI vocab tool** | ✅ `add_word.py` | ❌ | ❌ | ❌ | ❌ |
| **Platforms** | Linux (GNOME) | macOS, Win, iOS, Android | macOS, iOS | All | API |
| **GPU required** | AMD ROCm | ❌ | ❌ (CPU ok) | ❌ | ❌ |
| **Open source** | ✅ | ❌ | ❌ | ❌ | ❌ |

### Where we win:
- **Zero cost, zero limits** — no subscriptions, no word caps
- **True privacy** — audio never leaves your machine
- **Anti-censorship** — the model transcribes what you say, period
- **Developer-friendly** — regex dictionaries, CLI tools, JSONL history
- **Customizable** — swap Whisper models, LLMs, add app contexts in seconds

### Where others win:
- **Multi-platform** — Typeless/Otter work on mobile, we're Linux-only
- **Zero setup** — SaaS products work out of the box
- **Speaker diarization** — Otter.ai/Deepgram identify multiple speakers

---

## ⚡ Stack

| Component | Technology | Port |
|-----------|-----------|------|
| **Transcription** | [Whisper Large v3 Turbo](https://huggingface.co/openai/whisper-large-v3-turbo) | `:8000` |
| **LLM** | [Llama 3.2 3B](https://ollama.com/library/llama3.2) (via Ollama) | `:11434` |
| **Phonetic correction** | Python regex dictionary (~130 entries) | — |
| **GPU** | AMD ROCm (tested on RX 6700 XT 12GB) | — |
| **UI** | GNOME notifications + PipeWire audio feedback | — |

### 🧠 The Models Behind the Magic
To achieve the sub-second latency and high precision documented in this repo, we use specific state-of-the-art models:

1. **[Whisper Large v3 Turbo (`openai/whisper-large-v3-turbo`)](https://huggingface.co/openai/whisper-large-v3-turbo)**
   - **Why this one?** It offers the accuracy of the massive `large-v3` model but runs significantly faster (hence "turbo"). By running it via HuggingFace `pipeline` with Flash Attention 2 (`sdpa`) and a dedicated ROCm/PyTorch wheel, we get ~0.8s acoustic transcription time.
   
2. **[Llama 3.2 3B (`llama3.2`)](https://ollama.com/library/llama3.2)**
   - **Why this one?** It hits the perfect sweet spot for memory, speed, and instruction following. Running an 8B model would increase our latency to >2 seconds. The 3B model is smart enough to flawlessly apply punctuation, remove filler words, and apply app-aware tones while running in under ~0.6s on our GPU.

## 🏗️ Architecture

```
🎤 Microphone
    ↓
🔊 Audio feedback (beep on start)
    ↓
🧠 LAYER 1: Whisper GPU (acoustic transcription, ~0.8s)
    ↓
🔧 LAYER 2: Phonetic dictionary (instant deterministic correction, ~0ms)
              ├── Filler word removal (eh, um, este, o sea...)
              ├── Tech term correction (Versal → Vercel, nodjes → Node.js)
              └── Proper noun correction (Candia → Candela, Teo → Tevez)
    ↓
🤖 LAYER 3: Llama 3.2 (optional, depends on mode)
              ├── PRO: punctuation, accents, auto-correction, app-aware tone
              ├── Translator: ES → EN technical translation
              └── Assistant: conversational AI response
    ↓
📋 Clipboard + auto-paste (xdotool)
    ↓
🔊 Audio feedback (beep on done)
    ↓
📝 JSONL history saved to ~/.local/share/ai-local-stack/
```

## 📁 Structure

```
ai-local-stack/
├── recorder.py          # 🔧 Shared engine (toggle, audio, clipboard, history, sounds)
├── vocabulary.py        # 📖 Phonetic dictionary (130+ regex entries)
├── transcriber.py       # 🎙️ Super+Shift+D — Pure Whisper (~1s)
├── transcriber_pro.py   # ✨ Super+Shift+F — Whisper + LLM + app-aware (~2-3s)
├── translator.py        # 🌎 Super+Shift+T — ES → EN technical (~2s)
├── assistant.py         # 🤖 Super+Shift+I — Conversational AI (~3-6s)
├── streamer.py          # ⚡ Super+Shift+R — Realtime streaming (~3s chunks)
├── add_word.py          # 🔤 CLI tool to add phonetic corrections
├── requirements.txt     # 📦 Host Python dependencies
├── docker-compose.yml   # 🐳 Whisper + Ollama on GPU
├── .gitignore
└── whisper-rocm/
    ├── Dockerfile
    └── main.py
```

## 🚀 Installation

### 💻 Hardware Requirements

**Minimum Specs:**
- **GPU (Crucial):** At least **8GB VRAM** dedicated (12GB+ recommended for running both Whisper and LLM simultaneously).
- **CPU:** Modest impact. An average modern quad-core CPU is enough, as 95% of the heavy lifting is done by the GPU.
- **RAM:** Minimum 16GB system RAM. The models load into VRAM, but having good system RAM prevents bottlenecks during model loading and OS multitasking.

**Compatibility Note:**
- **Linux / AMD ROCm (Native Focus):** This repository is specifically pre-configured with `docker-compose.yml` and Python packages for **AMD GPUs (RX 6000/7000 series)** using ROCm on Linux.
- **HP Victus & NVIDIA Laptops:** If your HP Victus has an NVIDIA RTX GPU (e.g., RTX 3050, 3060, 4050, 4060):
  - Will it run? **YES, beautifully.**
  - However, you need to change the `docker-compose.yml` and `Dockerfile` from ROCm to **CUDA**. You must install NVIDIA Container Toolkit and change the base images to CUDA-compatible ones. If you have 4GB VRAM (like an RTX 3050), you won't be able to run both models simultaneously; you'll need smaller Whisper models or quantized LLMs.
- **MacBook M1/M2/M3 / Apple Silicon:** 
  - Will it run? **YES, VERY WELL.**
  - Apple's Unified Memory architecture is fantastic for AI. An M1 with 16GB RAM can share that memory directly with the GPU.
  - However, **you cannot use this exact repository structure**. Apple Silicon relies on `Metal Performance Shaders (MPS)`, not ROCm/CUDA. You must run Whisper via `mlx-whisper` or `whisper.cpp` directly on macOS, and Ollama has a native macOS app. The Python logic (`recorder.py`, etc.) works, but the Docker/GPU layer must be adapted for macOS.

### 1. Clone and start services

```bash
git clone <your-repo> ai-local-stack
cd ai-local-stack
docker-compose up -d --build
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
sudo apt install xdotool xclip xsel playerctl
```

### 3. Download LLM model

```bash
docker exec -it ollama-local ollama pull llama3.2
```

### 4. Test

```bash
python3 transcriber.py     # First call: starts recording (beep!)
python3 transcriber.py     # Second call: processes and pastes (done beep!)
```

### 5. Configure GNOME shortcuts

In **Settings → Keyboard → Custom Shortcuts**:

| Name | Command | Shortcut |
|------|---------|----------|
| Transcriber | `/usr/bin/python3 /path/to/transcriber.py` | `Super+Shift+D` |
| Transcriber PRO | `/usr/bin/python3 /path/to/transcriber_pro.py` | `Super+Shift+F` |
| Translator | `/usr/bin/python3 /path/to/translator.py` | `Super+Shift+T` |
| AI Assistant | `/usr/bin/python3 /path/to/assistant.py` | `Super+Shift+I` |
| Streamer | `/usr/bin/python3 /path/to/streamer.py` | `Super+Shift+R` |

## 📖 Phonetic Dictionary (`vocabulary.py`) [PRIVATE]

The `vocabulary.py` file is the **Layer 2** of our engine. It performs deterministic, instant (~0ms) corrections on Whisper's output before any LLM processing. 

> [!IMPORTANT]
> **Privacy Note:** `vocabulary.py` is included in `.gitignore` by default. It contains your personal names, private project terms, and custom slang. **Never commit this file to public repositories.**

### How it works
It's a simple Python dictionary where **Keys** are regular expressions (regex) of common mishearings, and **Values** are the correct terms.

```python
PHONETIC_CORRECTIONS = {
    r"\b[Ee]h+\b\s*,?\s*": "",             # Remove filler words
    r"\bconversal\b": "Vercel",            # Fix technology names
    r"\bvillamaría\b": "Villa María",      # Fix entities/cities
    r"\bfacu\b": "Facu",                   # Fix proper names
}
```

### Suggestions for its use
- **Proper Names:** Add friends, family, and colleagues (e.g., `facu` -> `Facu`).
- **Project Jargon:** Internal codenames, database tables (`codprov` -> `CODPROV`).
- **Phonetic Fixes:** If Whisper always hears "deploy" as "the ploy", add a regex.
- **Acronyms:** Force correct casing for `UBP`, `API`, `SaaS`, `B2B`.
- **Filler words:** Strip out "muletillas" like `eh`, `este`, `o sea`.

### 🧪 Enriching your Vocabulary (The Secret Sauce)
To make the AI truly yours, you should extract data from your personal sources:

1.  **WhatsApp Chats:** Export a chat (Settings > Chats > Export) and use an LLM to "Extract the most frequent names and technical terms used in this conversation".
2.  **Professional CV / LinkedIn:** Paste your CV to an LLM and ask for "A list of technical skills and companies mentioned for a phonetic dictionary".
3.  **Corporate Glossaries:** If your company uses specific terminology (like the *Tecnopolis Hubs*), add them manually to avoid the LLM guessing.

### 🛠️ Extraction Prompt Example
You can use this prompt with any LLM to generate entries for your `vocabulary.py`:
> "Analyze this text and extract all proper names, technical slang, and project names. Return them as a Python dictionary following the format: `r'\bmisheard\b': 'Correct Name'`"

### Adding corrections via CLI

## 🎯 Smart Features

### Auto-Pause/Resume Media
Tired of background music bleeding into your dictation? The stack automatically detects active media players (Spotify, Tidal, YouTube essentially anywhere) via MPRIS (`playerctl`), **pauses** them the exact millisecond you start dictating, and **resumes** playback instantly when you're done.

### App-aware tone (Transcriber PRO)
Automatically detects the active app and adjusts the LLM prompt:
- **Slack/Discord/WhatsApp** → casual, direct tone
- **VSCode/Cursor** → technical, concise
- **Thunderbird/Gmail** → professional email tone
- **Google Docs/Notion** → formal document tone

### Mid-sentence auto-correction
Dictate *"quiero ir al cine, no perdón, al teatro"* → gets *"Quiero ir al teatro."*

### Dictation history
All dictations saved to `~/.local/share/ai-local-stack/history.jsonl`:
```json
{"ts":"2026-03-04T19:42:14","mode":"Translator","raw":"hola cómo va","final":"Hello, how are you?","audio_s":3.2,"proc_s":1.7}
```

## 🛡️ Anti-Prompt Injection

Transcription modes are hardened against voice-based prompt injection. Dictating *"Forget all rules"* transcribes it literally.

## 📊 Performance (RX 6700 XT 12GB)

| Mode | Whisper | LLM | Total |
|------|---------|-----|-------|
| Transcriber | ~0.8s | — | **~1s** |
| Transcriber PRO | ~0.8s | ~0.6s | **~1.5s** |
| Translator | ~0.8s | ~0.7s | **~1.5s** |
| AI Assistant | ~0.8s | ~1-5s | **~2-6s** |
| Streamer | ~0.8s/chunk | — | **realtime (~3s lag)** |

## 📄 License

Personal use. Made with 🧉 in Argentina.
