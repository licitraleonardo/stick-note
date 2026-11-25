"""L'unico punto che parla con l'API di Claude.

I test gli passano al posto suo una risposta registrata, così la suite non
chiama mai l'API vera e non costa niente.
"""
import json

from . import config, costi

class ErroreModello(Exception):
    def __init__(self, messaggio, costo=0.0, codice="modello"):
        super().__init__(messaggio)
        self.costo, self.codice = costo, codice

_client = None

def _cliente():
    global _client
    if _client is None:
        import anthropic
        _client = anthropic.Anthropic(api_key=config.CHIAVE)
    return _client

def chiedi(modello, system, messaggi, schema, max_tokens=None):
    """Una chiamata con output strutturato. Torna (dizionario, costo in euro)."""
    r = _cliente().messages.create(
        model=modello, max_tokens=max_tokens or config.MAX_TOKENS, system=system, messages=messaggi,
        output_config={"format": {"type": "json_schema", "schema": schema}, "effort": config.EFFORT},
    )
    costo = costi.euro(modello, r.usage)
    if r.stop_reason == "refusal":
        quale = getattr(getattr(r, "stop_details", None), "category", None)
        raise ErroreModello(f"richiesta rifiutata dal modello ({quale or 'senza categoria'})", costo, "rifiuto")
    if r.stop_reason == "max_tokens":
        raise ErroreModello("risposta troncata: alza MAX_TOKENS", costo, "troncata")
    testo = next((b.text for b in r.content if getattr(b, "type", "") == "text"), "")
    try:
        return json.loads(testo), costo
    except ValueError:
        raise ErroreModello("il modello non ha risposto con JSON valido", costo, "json")
