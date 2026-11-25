"""I prompt stanno in prompts/, non qui: così si cambiano senza toccare il codice."""
import os

from .bozza import RADICE
import prompts as PR                                       # tools/prompts.py

def sezioni(nome):
    return PR.sezioni(os.path.join(str(RADICE), "prompts", nome + ".md"))

def carica(nome):
    """Torna (system, modello_utente) leggendo le sezioni '## System' e '## User'."""
    s = sezioni(nome)
    if "system" not in s or "user" not in s:
        raise ValueError("prompts/" + nome + ".md: servono le sezioni '## System' e '## User'")
    return s["system"], s["user"]

riempi = PR.riempi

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
