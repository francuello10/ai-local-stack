"""
============================================================
VOCABULARY - Centralized Phonetic Dictionary for AI Local Stack
============================================================
Contents:
1. PHONETIC_CORRECTIONS: Regex dictionary of common Whisper
   mishearings → corrections (for Python post-processing).
2. apply_phonetic_corrections(): Reusable correction function.

Import from any script:
    from vocabulary import PHONETIC_CORRECTIONS, apply_phonetic_corrections
============================================================
"""
import re

# ============================================================
# PHONETIC CORRECTION DICTIONARY (Layer 2)
# Whisper often mishears certain words (homophones in Spanish).
# This dictionary fixes them BEFORE passing them to the LLM.
# Key: regex of misheard word → Value: correct word
# Case-insensitive, applied with regex word-boundary.
# ============================================================
PHONETIC_CORRECTIONS = {
    # =============================================
    # FILLER WORDS / MULETILLAS
    # Whisper las transcribe fielmente pero ensucian el texto.
    # Se remueven antes de cualquier procesamiento LLM.
    # =============================================
    r"\b[Ee]h+\b\s*,?\s*": "",
    r"\b[Uu]m+\b\s*,?\s*": "",
    r"\b[Ee]ste\s*,\s*": "",
    r"\b[Oo] sea\s*,\s*": "",
    r"\b[Dd]igamos\s*,\s*": "",
    r"\b[Bb]ueno\s*,\s*": "",
    r"\b[Vv]iste\s*,\s*": "",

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
    r"\bCarlos Teo\b": "Carlos Tevez",
    r"\bCarlos Teves\b": "Carlos Tevez",
    r"\bcarlos teo\b": "Carlos Tevez",
    r"\bTeves\b": "Tevez",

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
    r"\bresva light\b": "Resva Lite",
    r"\breva light\b": "Resva Lite",
    r"\bresva más\b": "Resva Plus",
    r"\breva más\b": "Resva Plus",
    r"\bresva plas\b": "Resva Plus",
    r"\bresva bussines\b": "Resva Business",
    r"\bresva business\b": "Resva Business",
    r"\buest app\b": "Guest App",
    r"\bguest app\b": "Guest App",
    r"\bost app\b": "Host App",
    r"\bhost app\b": "Host App",
    r"\bhost bff\b": "host-bff",
    r"\bhost BFF\b": "host-bff",
    r"\bresva ui\b": "resva-ui",
    r"\bguest ui\b": "guest-ui",
    r"\bsuper admin\b": "super_admin",
    r"\bbooking request\b": "BookingRequest",
    r"\bbooking guest\b": "BookingGuest",
    r"\bproperty card\b": "PropertyCard",
    r"\bbooking card\b": "BookingCard",
    r"\bguest app\b": "Guest App",
    r"\bhost app\b": "Host App",
    r"\bsteper\b": "Stepper",
    r"\bstepper\b": "Stepper",
    r"\bchequ[ií]n\b": "check-in",
    r"\bcheck in\b": "check-in",
    r"\bchecaut\b": "check-out",
    r"\bcheck out\b": "check-out",
    r"\bdashboard\b": "dashboard",
    r"\bdasbord\b": "dashboard",
    r"\blanding\b": "landing",
    r"\bCTA\b": "CTA",
    r"\bcta\b": "CTA",
    r"\bshort term rental\b": "short-term rental",
    r"\bnightly rate\b": "nightly rate",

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
    # PROYECTO: TECNOPOLIS ECOMMERCE SUITE
    # Hubs: Data, Logistic, Intelligence, Experience, Finance, Agent, Brain
    # Modules: tec_dropshipping_air/core, tec_catalog_enricher, tec_agent_portal...
    # =============================================
    r"\btecnopolis\b": "Tecnopolis",
    r"\bTecnopolis ecommerce suite\b": "Tecnopolis eCommerce Suite",
    r"\becommerce suite\b": "eCommerce Suite",
    r"\bdata hub\b": "Data Hub",
    r"\blogistic hub\b": "Logistic Hub",
    r"\bintelligence hub\b": "Intelligence Hub",
    r"\bexperience hub\b": "Experience Hub",
    r"\bfinance hub\b": "Finance Hub",
    r"\bagent hub\b": "Agent Hub",
    r"\bbrain hub\b": "Brain Hub",
    r"\bagent portal\b": "Agent Portal",
    r"\bMaster SKU\b": "Master SKU",
    r"\bmaster SKU\b": "Master SKU",
    r"\bcodprov\b": "CODPROV",
    r"\bCODPROV\b": "CODPROV",
    r"\bstock shield\b": "Stock Shield",
    r"\bestoc hild\b": "Stock Shield",
    r"\bemoji pulse\b": "Emoji-Pulse",
    r"\bemoji pulse\b": "Emoji-Pulse",
    r"\binformación de producto\b": "PIM",
    r"\bPIM\b": "PIM",
    r"\bERP\b": "ERP",
    r"\bodo\b": "Odoo",
    r"\bodu\b": "Odoo",
    r"\bOdoo\b": "Odoo",
    r"\bair computers\b": "Air Computers",
    r"\ber computer\b": "Air Computers",
    r"\belit\b": "Elit",
    r"\bElite\b": "Elit",
    r"\bMeli\b": "MELI",
    r"\bmeli\b": "MELI",
    r"\bMercado Libre\b": "MercadoLibre",
    r"\bmercadolibre\b": "MercadoLibre",
    r"\bicecat\b": "Icecat",
    r"\baicecat\b": "Icecat",
    r"\balias resolution\b": "Alias Resolution Engine",
    r"\bnormalization engine\b": "Normalization Engine",
    r"\bdynamic tax\b": "Dynamic Tax Engine",
    r"\bten pólis\b": "Tecnopolis",
    r"\btec dropshipping\b": "tec_dropshipping",

    # =============================================
    # PROYECTO: TRADEUNITY (Magento 2 B2B)
    # Módulos: Ceg/*, Tlabs/*, MageZon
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

    # =============================================
    # ARGEN / CIUDADES / NOMBRES / CORPO
    # Palabras comunes de uso diario para Fran
    # =============================================
    r"\bfacu\b": "Facu",
    r"\bfacundo\b": "Facundo",
    r"\bgabriel\b": "Gabriel",
    r"\bgabi\b": "Gabi",
    r"\bgaston\b": "Gastón",
    r"\bgastón\b": "Gastón",
    r"\bmica\b": "Mica",
    r"\bmicaela\b": "Micaela",
    r"\bguille\b": "Guille",
    r"\bfede\b": "Fede",
    r"\bmeli\b": "Meli",
    r"\bmelina\b": "Melina",
    r"\bagus\b": "Agus",
    r"\bvilla maría\b": "Villa María",
    r"\bvillamaría\b": "Villa María",
    r"\bcórdoba\b": "Córdoba",
    r"\bcordoba\b": "Córdoba",
    r"\bbuenos aires\b": "Buenos Aires",
    r"\bcaba\b": "CABA",
    r"\brosario\b": "Rosario",
    r"\bneuquén\b": "Neuquén",
    r"\bneuquen\b": "Neuquén",
    r"\bbariloche\b": "Bariloche",
    r"\bsprint\b": "sprint",
    r"\besprint\b": "sprint",
    r"\bmeeting\b": "meeting",
    r"\bmitin\b": "meeting",
    r"\bmiting\b": "meeting",
    r"\bsync\b": "sync",
    r"\bsinc\b": "sync",
    r"\bsink\b": "sync",
    r"\bfeedback\b": "feedback",
    r"\bfidbak\b": "feedback",
    r"\bonboarding\b": "onboarding",
    r"\bombording\b": "onboarding",
    r"\basap\b": "ASAP",
    r"\baisap\b": "ASAP",

    # =============================================
    # # CUSTOM (added via add_word.py)
    # =============================================
    r"\bconversal\b": "Vercel",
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
aplicar_correcciones_foneticas = apply_phonetic_corrections
