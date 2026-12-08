"""Grafo di onboarding: profilo -> genera -> valida, con ritorno a genera sugli errori.

Chi chiama l'API è una funzione a parte (`chiama`), così i test la sostituiscono
con una risposta registrata e non si tocca mai l'API vera.
"""
import json
from typing import Any, Callable, Dict, List, TypedDict

from langgraph.graph import END, START, StateGraph

from . import bozza, claude, config, prompt
from .claude import ErroreModello                          # per chi importa da qui

AMBITI = ["casa", "lavoro", "studio", "sport", "vita quotidiana", "altro"]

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

def crea_grafo(chiama: Callable = None, avanza: Callable = None):
    """`avanza(n)` — se c'è — viene chiamata con quanti post-it il modello ha già scritto."""
    chiama = chiama or (lambda modello, system, messaggi: chiamata_vera(modello, system, messaggi, avanza))
    g = StateGraph(Stato)
    g.add_node("profilo", nodo_profilo)
    g.add_node("genera", lambda s: nodo_genera(s, chiama))
    g.add_node("valida", nodo_valida)
    g.add_edge(START, "profilo")
    g.add_edge("profilo", "genera")
    g.add_edge("genera", "valida")
    g.add_conditional_edges("valida", dopo_valida, {"genera": "genera", "fine": END})
    return g.compile()

def chiamata_vera(modello, system, messaggi, avanza=None):
    return claude.chiedi(modello, system, messaggi, bozza.schema_per_api(), avanza=avanza)
