"""Quanto è costata una chiamata, in euro, per il tetto di spesa giornaliero.

È una stima: i prezzi sono in dollari e il cambio è una variabile d'ambiente.
Serve a non spendere troppo, non a tenere la contabilità.
"""
from . import config

# dollari per milione di token (ingresso, uscita), novembre 2026.
# Haiku 5.5 ha un secondo scaglione oltre i 100.000 token di richiesta.
PREZZI = {
    "claude-haiku-5-5":  {"base": (0.10, 0.50), "oltre100k": (0.50, 2.50)},
    "claude-sonnet-5-5": {"base": (2.00, 10.00)},
    "claude-opus-5-5":   {"base": (4.00, 20.00)},
}
SCONOSCIUTO = {"base": (2.00, 10.00)}      # se il modello non è in tabella, stimo come Sonnet

# la trascrizione si paga al minuto, non a token
PREZZO_AUDIO_MIN = 0.006       # whisper-1, a registrazione finita
PREZZO_LIVE_MIN = 0.017        # gpt-live-transcribe, dal vivo: quasi il triplo

def _minuti(secondi):
    try:
        s = float(secondi or 0)
    except (TypeError, ValueError):
        s = 0.0
    return max(0.0, s) / 60.0

def euro_audio(secondi):
    return _minuti(secondi) * PREZZO_AUDIO_MIN * config.USD_EUR

def euro_live(secondi):
    return _minuti(secondi) * PREZZO_LIVE_MIN * config.USD_EUR

def dollari(modello, entrata, uscita):
    p = PREZZI.get(modello, SCONOSCIUTO)
    ing, usc = p["oltre100k"] if entrata > 100_000 and "oltre100k" in p else p["base"]
    return entrata / 1e6 * ing + uscita / 1e6 * usc

def euro(modello, uso):
    """uso: l'oggetto usage della risposta, o un dizionario con gli stessi campi."""
    def campo(nome):
        v = uso.get(nome) if isinstance(uso, dict) else getattr(uso, nome, 0)
        return v if isinstance(v, int) else 0
    entrata = campo("input_tokens") + campo("cache_read_input_tokens") + campo("cache_creation_input_tokens")
    return dollari(modello, entrata, campo("output_tokens")) * config.USD_EUR
