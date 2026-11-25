"""Legge i file di prompts/.

Lo usano il backend e la costruzione di dist/: il parsing sta qui una volta
sola, così i prompt che finiscono nel browser e quelli che usa il server sono
per forza gli stessi.
"""
import re

def sezioni(percorso):
    """Le sezioni '## ...' di un file di prompt.

    La chiave è il nome fra backtick quando c'è ('## Nodo `estrai` (...)' -> 'estrai'),
    altrimenti la prima parola del titolo ('## User (modello)' -> 'user').
    """
    with open(percorso, encoding="utf-8") as f:
        testo = f.read()
    fuori = {}
    for pezzo in re.split(r"^## +", testo, flags=re.M)[1:]:
        titolo, _, corpo = pezzo.partition("\n")
        dentro = re.search(r"`([^`]+)`", titolo)
        chiave = (dentro.group(1) if dentro else titolo.strip().split()[0]).strip().lower()
        fuori[chiave] = corpo.strip()
    return fuori

def riempi(modello, valori):
    for k, v in valori.items():
        modello = modello.replace("{{" + k + "}}", v)
    return modello
