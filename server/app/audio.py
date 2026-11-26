"""Trascrizione delle registrazioni, con Whisper di OpenAI.

L'API di Claude non accetta audio (docs/SPEC-agenti.md §3), quindi qui entra un
secondo fornitore. Il testo che ne esce rientra nel grafo come un file di testo
qualsiasi, con lo stesso numero del file da cui viene: così `fonti` continua a
puntare alla registrazione giusta.
"""
import httpx

from . import config

URL = "https://api.openai.com/v1/audio/transcriptions"

class ErroreAudio(Exception):
    def __init__(self, messaggio, codice="audio"):
        super().__init__(messaggio)
        self.codice = codice

def trascrivi(nome, media, dati):
    """Torna (testo, secondi). I secondi li dice Whisper e servono per la spesa."""
    if not config.OPENAI_KEY:
        raise ErroreAudio("manca la chiave per la trascrizione", "senza-chiave")
    try:
        r = httpx.post(
            URL, timeout=config.TIMEOUT_AUDIO,
            headers={"Authorization": "Bearer " + config.OPENAI_KEY},
            files={"file": (nome or "audio", dati, media or "application/octet-stream")},
            data={"model": config.MODEL_AUDIO, "response_format": "verbose_json"},
        )
    except Exception as e:
        raise ErroreAudio("la trascrizione non ha risposto: " + type(e).__name__, "rete")
    if r.status_code != 200:
        raise ErroreAudio("trascrizione: HTTP " + str(r.status_code), "http")
    try:
        d = r.json()
    except ValueError:
        raise ErroreAudio("la trascrizione non ha risposto in JSON", "json")
    testo = str(d.get("text") or "").strip()
    if not testo:
        raise ErroreAudio("nella registrazione non c'era parlato", "vuoto")
    return testo, d.get("duration") or 0
