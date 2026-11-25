"""I prompt stanno in prompts/, non qui: così si cambiano senza toccare il codice."""
import re
from .bozza import RADICE

def sezioni(nome):
    """Le sezioni '## ...' di un file di prompt.

    La chiave è il nome fra backtick quando c'è ('## Nodo `estrai` (...)' -> 'estrai'),
    altrimenti la prima parola del titolo ('## User (modello)' -> 'user').
    """
    testo = (RADICE / "prompts" / (nome + ".md")).read_text(encoding="utf-8")
    fuori = {}
    for pezzo in re.split(r"^## +", testo, flags=re.M)[1:]:
        titolo, _, corpo = pezzo.partition("\n")
        dentro = re.search(r"`([^`]+)`", titolo)
        chiave = (dentro.group(1) if dentro else titolo.strip().split()[0]).strip().lower()
        fuori[chiave] = corpo.strip()
    return fuori

def carica(nome):
    """Torna (system, modello_utente) leggendo le sezioni '## System' e '## User'."""
    s = sezioni(nome)
    if "system" not in s or "user" not in s:
        raise ValueError("prompts/" + nome + ".md: servono le sezioni '## System' e '## User'")
    return s["system"], s["user"]

def riempi(modello, valori):
    for k, v in valori.items():
        modello = modello.replace("{{" + k + "}}", v)
    return modello

def contesto_a_testo(esistenti):
    """I gruppi che l'utente ha già, come righe leggibili per il modello."""
    righe = []
    for g in esistenti or []:
        if not isinstance(g, dict): continue
        nome = str(g.get("nome") or "").strip()
        if not nome: continue
        cat = ", ".join(str(c) for c in (g.get("categorie") or []) if str(c).strip())
        tit = ", ".join(str(t) for t in (g.get("titoli") or []) if str(t).strip())
        riga = "- " + nome
        if cat: riga += " (categorie: " + cat + ")"
        if tit: riga += " — post-it: " + tit
        righe.append(riga)
    return "\n".join(righe) if righe else "nessuno"
