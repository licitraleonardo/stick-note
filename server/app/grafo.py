"""Grafo di onboarding: profilo -> genera -> valida, con ritorno a genera sugli errori.

Chi chiama l'API è una funzione a parte (`chiama`), così i test la sostituiscono
con una risposta registrata e non si tocca mai l'API vera.
"""
import json
from typing import Any, Callable, Dict, List, TypedDict

from langgraph.graph import END, START, StateGraph

from . import bozza, config, costi, prompt

AMBITI = ["casa", "lavoro", "studio", "sport", "vita quotidiana", "altro"]

class ErroreModello(Exception):
    def __init__(self, messaggio, costo=0.0, codice="modello"):
        super().__init__(messaggio)
        self.costo, self.codice = costo, codice

class Stato(TypedDict, total=False):
    ambiti: List[str]
    descrizione: str
    esistenti: List[dict]
    system: str
    messaggi: List[dict]
    bozza: Dict[str, Any]
    errori: List[str]
    giri: int
    costo: float
    potata: bool
    errore: Any

def nodo_profilo(stato: Stato) -> Stato:
    """Normalizza quello che arriva dall'app e monta i due messaggi del prompt."""
    scelti = [a for a in AMBITI if a in {str(x).strip().lower() for x in stato.get("ambiti") or []}]
    descrizione = str(stato.get("descrizione") or "").strip()[:config.MAX_DESCRIZIONE]
    system, modello = prompt.carica("onboarding")
    utente = prompt.riempi(modello, {
        "ambiti": ", ".join(scelti) if scelti else "non detto",
        "descrizione": descrizione or "non detta",
        "contesto": prompt.contesto_a_testo(stato.get("esistenti")),
    })
    return {"ambiti": scelti, "descrizione": descrizione, "system": system,
            "messaggi": [{"role": "user", "content": utente}], "giri": 0, "costo": 0.0}

def nodo_genera(stato: Stato, chiama: Callable) -> Stato:
    messaggi = list(stato.get("messaggi") or [])
    if stato.get("errori"):                                 # secondo giro: gli dico cosa non andava
        messaggi += [
            {"role": "assistant", "content": json.dumps(stato.get("bozza") or {}, ensure_ascii=False)},
            {"role": "user", "content": "La bozza ha questi problemi:\n- " + "\n- ".join(stato["errori"])
                                        + "\nRifalla correggendoli e tieni quello che andava bene."},
        ]
    try:
        b, costo = chiama(config.MODEL_FAST, stato["system"], messaggi)
    except ErroreModello as e:
        return {"costo": stato.get("costo", 0.0) + e.costo, "giri": stato.get("giri", 0) + 1, "errore": e}
    return {"bozza": b, "messaggi": messaggi, "giri": stato.get("giri", 0) + 1,
            "costo": stato.get("costo", 0.0) + costo}

def nodo_valida(stato: Stato) -> Stato:
    if stato.get("errore") is not None:
        return {}                                           # ha già sbagliato la chiamata: non c'è niente da validare
    err = bozza.errori(stato.get("bozza") or {})
    if err and stato.get("giri", 0) >= config.GIRI_VALIDA:
        potata = bozza.pota(stato.get("bozza") or {})       # ultima spiaggia: tengo solo il buono
        return {"bozza": potata, "errori": bozza.errori(potata), "potata": True}
    return {"errori": err}

def dopo_valida(stato: Stato) -> str:
    # un rifiuto o una risposta troncata non cambiano riprovando: mi fermo e non ripago
    if stato.get("errore") is not None:
        return "fine"
    return "genera" if stato.get("errori") and stato.get("giri", 0) < config.GIRI_VALIDA else "fine"

def crea_grafo(chiama: Callable = None):
    chiama = chiama or chiamata_vera
    g = StateGraph(Stato)
    g.add_node("profilo", nodo_profilo)
    g.add_node("genera", lambda s: nodo_genera(s, chiama))
    g.add_node("valida", nodo_valida)
    g.add_edge(START, "profilo")
    g.add_edge("profilo", "genera")
    g.add_edge("genera", "valida")
    g.add_conditional_edges("valida", dopo_valida, {"genera": "genera", "fine": END})
    return g.compile()

_client = None

def chiamata_vera(modello, system, messaggi):
    """L'unico punto che parla con l'API di Claude. Torna (bozza, costo in euro)."""
    global _client
    import anthropic
    if _client is None:
        _client = anthropic.Anthropic(api_key=config.CHIAVE)
    r = _client.messages.create(
        model=modello, max_tokens=config.MAX_TOKENS, system=system, messages=messaggi,
        output_config={"format": {"type": "json_schema", "schema": bozza.schema_per_api()},
                       "effort": config.EFFORT},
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
