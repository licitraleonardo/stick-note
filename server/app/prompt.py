"""I prompt stanno in prompts/, non qui: così si cambiano senza toccare il codice."""
import re
from .bozza import RADICE

def carica(nome):
    """Torna (system, modello_utente) leggendo le sezioni '## System' e '## User' del file."""
    testo = (RADICE / "prompts" / f"{nome}.md").read_text(encoding="utf-8")
    pezzi = re.split(r"^## +", testo, flags=re.M)
    sezioni = {}
    for p in pezzi[1:]:
        titolo, _, corpo = p.partition("\n")
        sezioni[titolo.strip().split()[0].lower()] = corpo.strip()
    if "system" not in sezioni or "user" not in sezioni:
        raise ValueError(f"prompts/{nome}.md: servono le sezioni '## System' e '## User'")
    return sezioni["system"], sezioni["user"]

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
        riga = f"- {nome}"
        if cat: riga += f" (categorie: {cat})"
        if tit: riga += f" — post-it: {tit}"
        righe.append(riga)
    return "\n".join(righe) if righe else "nessuno"
