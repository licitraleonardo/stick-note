"""I due strumenti della pubblicazione: dist_fresco e pubblica.

Niente browser: sono due script di testo. Stampa OK/FAIL come gli altri test,
così run_all.py li conta insieme al resto.
"""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, "tools"))
import dist_fresco as F
import pubblica as P

results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)

# ---- dist_fresco ----
guai = F.controlla()
check(f"dist/ appena ricostruito risulta aggiornato: {guai or 'nessun problema'}", guai == [])

sorgente = F.leggi("app/stick-note.html")
costruito = F.leggi("dist/stick-note.html")
check("pacchetti, esempio incorporato e prompt spariscono nel confronto",
      F.nudo(sorgente, F.PACK) == F.nudo(costruito, F.DEMO, F.AGENTE))
check("una modifica ad app/ si vede",
      F.nudo(sorgente.replace("<title>Stick Note</title>", "<title>Altro</title>", 1), F.PACK)
      != F.nudo(costruito, F.DEMO, F.AGENTE))

# data-spazio compare anche in un commento del codice: solo quello sul tag <html> va tolto
giur = F.leggi("dist/stick-note-giurisprudenza.html")
check("data-spazio sul tag <html> viene tolto", 'data-spazio="giurisprudenza:"' not in F.senza_spazio(giur).splitlines()[1])
check("ma quello nel commento resta", "data-spazio" in F.senza_spazio(giur))
check("e le due copie di dist/ risultano uguali fra loro", F.nudo(giur, F.DEMO, F.AGENTE) == F.nudo(costruito, F.DEMO, F.AGENTE))

# ---- pubblica ----
tag = '<!DOCTYPE html>\n<html lang="it" data-theme="light">\n<head>'
messo = P.con_api(tag, "https://esempio.run.app")
check(f"mette data-api sul tag <html>: {messo.splitlines()[1]}",
      messo.splitlines()[1] == '<html lang="it" data-theme="light" data-api="https://esempio.run.app">')
check("non tocca il resto della pagina", messo.endswith("<head>") and messo.startswith("<!DOCTYPE html>"))

doppio = P.con_api(messo, "https://altro.run.app")
check(f"se c'era già, lo sostituisce invece di affiancarlo: {doppio.splitlines()[1]}",
      doppio.count("data-api") == 1 and "altro.run.app" in doppio)

check("tocca solo il primo tag <html>", P.con_api(tag + "\n<html>", "https://x.dev").count("data-api") == 1)

print("\n".join(results)); print("ERRORI:", errors or "nessuno")
