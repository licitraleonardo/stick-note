"""Dettatura dal vivo: un ponte fra il browser e la trascrizione in tempo reale di OpenAI.

Perche' un ponte e non una connessione diretta: la chiave non deve mai arrivare
al browser (CLAUDE.md, "Le chiavi API non entrano mai nel repo ne' nell'HTML
pubblicato"). Il browser manda i pezzi di audio a noi, noi li giriamo, e
rimandiamo indietro solo il testo.

Come /api/nota, qui non si conserva niente: l'audio passa e se ne va, nei log
finiscono solo secondi e costo.

Il protocollo di OpenAI e' quello GA (dicembre 2026), non la beta:
- wss://api.openai.com/v1/realtime?intent=transcription, senza header OpenAI-Beta
- configurazione con session.update e session.type = "transcription"
- audio PCM16 little-endian 24 kHz mono, senza header WAV, in base64
- con turn_detection a null il turno si chiude a mano con input_audio_buffer.commit,
  altrimenti la trascrizione definitiva non arriva mai
"""
import asyncio, json, logging

from . import config, costi

log = logging.getLogger("stick-note")

URL = "wss://api.openai.com/v1/realtime?intent=transcription"

class ErroreDettatura(Exception):
    def __init__(self, messaggio, codice="dettatura"):
        super().__init__(messaggio)
        self.codice = codice

def configurazione():
    return {"type": "session.update", "session": {"type": "transcription", "audio": {"input": {
        "format": {"type": "audio/pcm", "rate": config.DETTATURA_RATE},
        "transcription": {"model": config.MODEL_DETTATURA, "language": config.DETTATURA_LINGUA},
        "turn_detection": None}}}}

async def connetti():
    """Apre il WebSocket verso OpenAI e manda la configurazione."""
    if not config.OPENAI_KEY:
        raise ErroreDettatura("manca la chiave per la dettatura", "senza-chiave")
    try:
        import websockets
    except ImportError:                                   # pragma: no cover
        raise ErroreDettatura("manca la libreria websockets", "libreria")
    try:
        ws = await asyncio.wait_for(
            websockets.connect(URL, additional_headers={"Authorization": "Bearer " + config.OPENAI_KEY}),
            timeout=config.TIMEOUT_DETTATURA)
    except Exception as e:
        raise ErroreDettatura("la dettatura non risponde: " + type(e).__name__, "rete")
    await ws.send(json.dumps(configurazione()))
    return ws

def origine_ammessa(origine):
    """Il CORSMiddleware non protegge i WebSocket: non c'e' preflight, quindi
    l'Origin va guardato a mano. Senza, chiunque apre il ponte dalla sua pagina
    e consuma la nostra chiave."""
    return bool(origine) and origine in config.ORIGINI

def secondi(byte_pcm):
    """PCM16 mono: due byte per campione."""
    return byte_pcm / 2.0 / float(config.DETTATURA_RATE)

def traduci(evento):
    """Un evento di OpenAI -> quello che mandiamo al browser, o None se non interessa.

    I pezzi vanno raccolti per item_id: fra turni diversi l'ordine non e' garantito,
    quindi l'item_id va girato al browser, che accoda al pezzo giusto.
    """
    t = evento.get("type") or ""
    if t.endswith("input_audio_transcription.delta"):
        return {"t": "p", "id": evento.get("item_id") or "", "testo": evento.get("delta") or ""}
    if t.endswith("input_audio_transcription.completed"):
        return {"t": "f", "id": evento.get("item_id") or "", "testo": evento.get("transcript") or ""}
    if t.endswith("input_audio_transcription.failed"):
        return {"t": "err", "codice": "trascrizione"}
    if t == "error":
        err = evento.get("error") or {}
        log.warning("dettatura: errore da OpenAI: %s", err.get("code") or err.get("type") or "?")
        return {"t": "err", "codice": "openai"}
    return None

def messaggio_audio(b64):
    return json.dumps({"type": "input_audio_buffer.append", "audio": b64})

COMMIT = json.dumps({"type": "input_audio_buffer.commit"})

def spesa(byte_pcm):
    return costi.euro_live(secondi(byte_pcm))
