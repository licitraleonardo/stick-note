"""Prepara la cartella da pubblicare su GitHub Pages.

`dist/stick-note.html` diventa `index.html`. Se la variabile d'ambiente API è
piena, la mette in `data-api` sul tag <html>, così l'app pubblicata parla col
backend; vuota, il sito funziona lo stesso e restano fuori solo le due funzioni
con l'agente.

Uso: python tools/pubblica.py CARTELLA
"""
import os, re, shutil, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SORGENTE = os.path.join(R, "dist", "stick-note.html")

def con_api(testo, indirizzo):
    """Mette data-api sul tag <html>, al posto di quello che c'è già."""
    def pulisci(m):
        tag = re.sub(r' data-api="[^"]*"', "", m.group(0))
        return tag[:-1].rstrip() + ' data-api="' + indirizzo + '">'
    return re.sub(r"<html[^>]*>", pulisci, testo, count=1)

def main():
    if len(sys.argv) != 2:
        print(__doc__.strip()); return 2
    cartella = sys.argv[1]
    indirizzo = (os.environ.get("API") or "").strip().rstrip("/")
    if indirizzo and not re.match(r"^https?://[^\s\"']+$", indirizzo):
        print("API non è un indirizzo valido: " + indirizzo); return 1

    with open(SORGENTE, encoding="utf-8") as f:
        pagina = f.read()
    if indirizzo:
        pagina = con_api(pagina, indirizzo)
        print("backend: " + indirizzo)
    else:
        print("nessun backend: l'app esce senza onboarding e senza carica e riassumi")

    if os.path.isdir(cartella): shutil.rmtree(cartella)
    os.makedirs(cartella)
    fuori = os.path.join(cartella, "index.html")
    with open(fuori, "w", encoding="utf-8", newline="\n") as f:
        f.write(pagina)
    print("scritto " + fuori + " (" + str(len(pagina) // 1024) + " kB)")
    return 0

if __name__ == "__main__":
    sys.exit(main())
