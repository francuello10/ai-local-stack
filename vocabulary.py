"""
============================================================
VOCABULARY - Centralized Phonetic Dictionary for AI Local Stack
============================================================
Contents:
1. PHONETIC_CORRECTIONS: Regex dictionary of common Whisper
   mishearings → corrections (for Python post-processing).
2. WHISPER_VOCABULARY: Vocabulary prompt to bias Whisper
   before inference (initial_prompt).
3. apply_phonetic_corrections(): Reusable correction function.

Import from any script:
    from vocabulary import PHONETIC_CORRECTIONS, WHISPER_VOCABULARY, apply_phonetic_corrections
============================================================
"""
import re

# ============================================================
# VOCABULARIO WHISPER (initial_prompt)
# Lista de palabras que Whisper debería "conocer" antes de
# escuchar el audio. Mejora la detección de nombres propios
# y jerga técnica.
# ============================================================
WHISPER_VOCABULARY = (
    "Resva, resva.app, Candela Aznarez, Cande, Fran, Francisco Cuello, Juan Martín Zapico, "
    "Rabo de Nubes, jermu, deployar, deploy, pushear, commitear, mergear, buildeame, "
    "Node.js, Nest.js, Next.js, Astro, Vite, React, Odoo, Docker, Python, TypeScript, "
    "Vercel, CapRover, GitHub Actions, SendGrid, Magento, PostgreSQL, Electron, "
    "BeamStudio, DMX, Art-Net, KMTronic, SticTEC, Alembic, SQLAlchemy, "
    "Antigravity, Cursor, Gemini 1.5 Pro, Codex, OpenAI, ROCm, Whisper, "
    "ecommerce_scrap, tradeunity, viandas-b2b, odoo_train, resva-guest-ui, "
    "Directus, Playwright, BeautifulSoup, FastAPI, Zustand, serialport, FTDI, "
    "Humia, tec_ecommerce_suite, crm_smart_contact, odoo_doc_studio, CEG, "
    "Tlabs, MageZon, Warp, Composer, monorepo, Tailwind CSS, host-bff, resva-ui, "
    "PM, frontend, backend, API, JSON, CLI, Booking, Airbnb"
)

# ============================================================
# DICCIONARIO DE CORRECCIÓN FONÉTICA DETERMINISTA
# Whisper escucha mal ciertas palabras (homófonos en español).
# Este diccionario las corrige ANTES de pasarlas al LLM.
# Clave: regex de lo que Whisper escribe mal → Valor: lo correcto
# Case-insensitive, se aplica con regex word-boundary.
# ============================================================
PHONETIC_CORRECTIONS = {
    # =============================================
    # PERSONAS DEL EQUIPO
    # =============================================
    r"\bCandia\b": "Candela",
    r"\bCandía\b": "Candela",
    r"\bCandella\b": "Candela",
    r"\bZapivo\b": "Zapico",
    r"\bZapibo\b": "Zapico",
    r"\bSapico\b": "Zapico",
    r"\bgermo\b": "jermu",
    r"\bGermo\b": "jermu",
    r"\bjermo\b": "jermu",

    # =============================================
    # PROYECTO: RESVA (SaaS proptech - resva.app)
    # Monorepo: apps/api, apps/guest, apps/host,
    # apps/host-v2, apps/host-bff, apps/landing, 
    # apps/service, packages/resva-ui, packages/shared
    # =============================================
    r"\bReva\b": "Resva",
    r"\breva\b": "Resva",
    r"\bReba\b": "Resva",
    r"\bresba\b": "Resva",
    r"\bRezva\b": "Resva",
    r"\bhost bff\b": "host-bff",
    r"\bhost BFF\b": "host-bff",
    r"\bresva ui\b": "resva-ui",
    r"\bguest ui\b": "guest-ui",

    # =============================================
    # PROYECTO: BEAMSTUDIO (Electron + DMX)
    # Stack: Electron, Vite, React, serialport,
    # ftdi-d2xx, dmxnet, zustand, framer-motion
    # =============================================
    r"\bbim studio\b": "BeamStudio",
    r"\bbin studio\b": "BeamStudio",
    r"\bBeam studio\b": "BeamStudio",
    r"\bbeam estudio\b": "BeamStudio",
    r"\bDMEX\b": "DMX",
    r"\bdmex\b": "DMX",
    r"\bArt Net\b": "Art-Net",
    r"\bartnet\b": "Art-Net",
    r"\bFTDI\b": "FTDI",
    r"\bserial port\b": "serialport",
    r"\bSustan\b": "Zustand",
    r"\bsustand\b": "Zustand",

    # =============================================
    # PROYECTO: ECOMMERCE_SCRAP (Motor scraping)
    # Stack: Python, FastAPI, SQLAlchemy, Alembic,
    # Playwright, BeautifulSoup, httpx, Directus
    # =============================================
    r"\becommerce scrap\b": "ecommerce_scrap",
    r"\bbeautiful soup\b": "BeautifulSoup",
    r"\bbiutiful sup\b": "BeautifulSoup",
    r"\bsql alchemy\b": "SQLAlchemy",
    r"\bSQAlquemia\b": "SQLAlchemy",
    r"\balembi[ck]\b": "Alembic",
    r"\bplayright\b": "Playwright",
    r"\bplayrright\b": "Playwright",
    r"\bDirectas\b": "Directus",
    r"\bdirectas\b": "Directus",
    r"\bdiráctus\b": "Directus",

    # =============================================
    # PROYECTO: TRADEUNITY (Magento 2 B2B)
    # Módulos: Ceg/*, Tlabs/*, MageZon
    # =============================================
    r"\btrade unity\b": "TradeUnity",
    r"\bviandas b2b\b": "viandas-b2b",
    r"\bMayento\b": "Magento",
    r"\bmayento\b": "Magento",
    r"\bMAyento\b": "Magento",
    r"\bMagento 2\b": "Magento 2",
    r"\bseg módulo\b": "Ceg módulo",
    r"\btlabs\b": "Tlabs",
    r"\bTLabs\b": "Tlabs",
    r"\bmageson\b": "MageZon",
    r"\bMageson\b": "MageZon",
    r"\bcomposer\b": "Composer",
    r"\bwarp\b": "Warp",

    # =============================================
    # PROYECTO: ODOO_TRAIN (Odoo v19 ERP)
    # Módulos custom: crm_smart_contact, 
    # dolar_api_integration, humia_social_tools,
    # tec_ecommerce_suite, odoo_doc_studio
    # =============================================
    r"\boghu\b": "Odoo",
    r"\bodu\b": "Odoo",
    r"\bOdu\b": "Odoo",
    r"\bodú\b": "Odoo",
    r"\btec ecommerce\b": "tec_ecommerce_suite",
    r"\bumia\b": "Humia",
    r"\bhumia\b": "Humia",
    r"\bCRM Smart Contact\b": "crm_smart_contact",
    r"\bodoo doc studio\b": "odoo_doc_studio",
    r"\bOdoo Train\b": "odoo_train",

    # =============================================
    # PROYECTO: CEG (Playwright Testing)
    # =============================================
    r"\bce[gj]\b": "CEG",
    r"\bplaywright test\b": "Playwright test",

    # =============================================
    # ACCIONES DEV QUE WHISPER CONFUNDE
    # =============================================
    r"\baplaudir\b": "deployar",
    r"\baplaudi\b": "deployar",
    r"\bapla[uú]do\b": "deployeo",
    r"\bdeploir\b": "deployar",
    r"\bdecloir\b": "deployar",
    r"\bdiployer\b": "deployar",
    r"\bdiployar\b": "deployar",
    r"\bdiploiar\b": "deployar",
    r"\bpochear\b": "pushear",
    r"\bcomitear\b": "commitear",
    r"\bcomitar\b": "commitear",
    r"\bmergiar\b": "mergear",
    r"\bbildeame\b": "buildeame",
    r"\bfechear\b": "fetchear",
    r"\bpullear\b": "pullear",
    r"\brebacear\b": "rebasear",
    r"\brebasiar\b": "rebasear",

    # =============================================
    # TECNOLOGÍAS QUE WHISPER CONFUNDE
    # =============================================
    r"\bVersal\b": "Vercel",
    r"\bversal\b": "Vercel",
    r"\bVercell\b": "Vercel",
    r"\bGarcel\b": "Vercel",
    r"\bgarcel\b": "Vercel",
    r"\bNex\.js\b": "Next.js",
    r"\bnex\.js\b": "Next.js",
    r"\bnodjes\b": "Node.js",
    r"\bnodejs\b": "Node.js",
    r"\bNodges\b": "Node.js",
    r"\bnas jes\b": "Nest.js",
    r"\bnas js\b": "Nest.js",
    r"\bnes js\b": "Nest.js",
    r"\bcaprover\b": "CapRover",
    r"\bCaprover\b": "CapRover",
    r"\bcap rover\b": "CapRover",
    r"\bvit\b": "Vite",
    r"\btailwin\b": "Tailwind",
    r"\bTailwin\b": "Tailwind",
    r"\belectrón\b": "Electron",
    r"\bType Script\b": "TypeScript",
    r"\btype script\b": "TypeScript",
    r"\bFastAPI\b": "FastAPI",
    r"\bfast api\b": "FastAPI",
    r"\bPostgré\b": "PostgreSQL",
    r"\bpostgré\b": "PostgreSQL",
    r"\bpostgres\b": "PostgreSQL",
    r"\bGitHub Action\b": "GitHub Actions",
    r"\bgithub action\b": "GitHub Actions",
    r"\bKMtrónic\b": "KMTronic",
    r"\bkmtronic\b": "KMTronic",
    r"\bstictec\b": "SticTEC",

    # =============================================
    # OTROS (jerga, proyectos, utilidades)
    # =============================================
    r"\bpavés\b": "deploy",
    r"\bpaves\b": "deploy",
    r"\bmonorepo\b": "monorepo",
    r"\bmono repo\b": "monorepo",
    r"\bRabo de nubes\b": "Rabo de Nubes",
    r"\brabo de nubes\b": "Rabo de Nubes",
}


def apply_phonetic_corrections(text):
    """Apply deterministic phonetic corrections to Whisper output.
    
    Iterates over PHONETIC_CORRECTIONS dict and replaces each regex
    pattern found. Instant execution (~0.001s), no GPU or LLM needed.
    
    Args:
        text: Raw transcription string from Whisper.
    Returns:
        String with phonetic corrections applied.
    """
    for pattern, replacement in PHONETIC_CORRECTIONS.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text

# Backwards-compatible aliases
CORRECCION_FONETICA = PHONETIC_CORRECTIONS
VOCABULARIO_WHISPER = WHISPER_VOCABULARY
aplicar_correcciones_foneticas = apply_phonetic_corrections
