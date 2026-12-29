"""Variabili d'ambiente. Nessun valore segreto scritto qui dentro."""
import os

def _int(nome, prede):
    try: return int(os.environ.get(nome, "") or prede)
    except ValueError: return prede

def _float(nome, prede):
    try: return float(os.environ.get(nome, "") or prede)
    except ValueError: return prede

CHIAVE = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL_FAST = os.environ.get("MODEL_FAST", "claude-haiku-5-5")      # estrazione per file, onboarding
MODEL_MAIN = os.environ.get("MODEL_MAIN", "claude-sonnet-5-5")     # raggruppamento e stesura
# PDF e immagini li legge il modello veloce: costa un quarto e dopo passano comunque
# da MODEL_MAIN in raggruppa e componi. Se su una scansione fitta delude, qui si mette MODEL_MAIN.
MODEL_VISION = os.environ.get("MODEL_VISION", "") or MODEL_FAST

# L'API di Claude non accetta audio (docs/SPEC-agenti.md §3): le registrazioni
# passano da Whisper di OpenAI. Senza questa chiave i file audio vengono rifiutati.
OPENAI_KEY = os.environ.get("OPENAI_API_KEY", "")
MODEL_AUDIO = os.environ.get("MODEL_AUDIO", "whisper-1")
TIMEOUT_AUDIO = _float("TIMEOUT_AUDIO", 300.0)

# Dettatura dal vivo (/api/dettatura): un secondo modello, che costa quasi il
# triplo di whisper-1 ma manda il testo mentre parli. Il formato non si sceglie:
# PCM16 a 24 kHz e' quello che la sessione di trascrizione accetta.
MODEL_DETTATURA = os.environ.get("MODEL_DETTATURA", "gpt-live-transcribe")
DETTATURA_RATE = _int("DETTATURA_RATE", 24000)
DETTATURA_LINGUA = os.environ.get("DETTATURA_LINGUA", "it")
TIMEOUT_DETTATURA = _float("TIMEOUT_DETTATURA", 20.0)
MAX_DETTATURA_SEC = _int("MAX_DETTATURA_SEC", 120)   # come il limite della registrazione nell'app

# CORS: solo il dominio di GitHub Pages e localhost. Vuoto = solo localhost.
ORIGINI = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()] or [
    "http://localhost:8000", "http://127.0.0.1:8000", "http://localhost:5173",
]

QUOTA_INGEST = _int("QUOTA_INGEST", 3)
# gli appunti costano poco (una chiamata a Haiku su due righe, mezzo centesimo al
# minuto di trascrizione): se ne possono fare di più, e sopra c’è comunque il tetto
QUOTA_NOTA = _int("QUOTA_NOTA", 10)
QUOTA_ONBOARDING = _int("QUOTA_ONBOARDING", 2)
QUOTA_DETTATURA = _int("QUOTA_DETTATURA", 10)     # quante sessioni di dettatura al giorno
DAILY_BUDGET_EUR = _float("DAILY_BUDGET_EUR", 10.0)
# Le prove per persona sono spente: il freno e' il tetto di spesa, che e' uno
# solo e si vede. Vedi il perche' in cima a quota.py. QUOTA_LIBERA=0 le riaccende.
QUOTA_LIBERA = _int("QUOTA_LIBERA", 1)
USD_EUR = _float("USD_EUR", 0.92)        # i prezzi dell'API sono in dollari, il tetto in euro

GIRI_VALIDA = _int("GIRI_VALIDA", 2)     # quante volte si rimanda indietro una bozza con errori
MAX_DESCRIZIONE = _int("MAX_DESCRIZIONE", 2000)
MAX_TOKENS = _int("MAX_TOKENS", 16000)

# limiti in ingresso per "carica e riassumi" (docs/SPEC-agenti.md §4)
MAX_FILE = _int("MAX_FILE", 10)
MAX_BYTE = _int("MAX_BYTE", 20 * 1024 * 1024)
MAX_TESTO = _int("MAX_TESTO", 50_000)
MAX_PAGINE = _int("MAX_PAGINE", 100)

# limiti dell’appunto rapido: un biglietto, non un documento
MAX_NOTA = _int("MAX_NOTA", 2000)                 # caratteri dell’appunto scritto
MAX_NOTA_BYTE = _int("MAX_NOTA_BYTE", 5 * 1024 * 1024)   # circa cinque minuti di webm
EFFORT = os.environ.get("EFFORT", "medium")

INTESTAZIONE_CLIENTE = "X-Stick-Note-Cliente"   # l'id anonimo che genera l'app
