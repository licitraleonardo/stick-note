"""Dice se dist/ è stato ricostruito dopo l'ultima modifica a app/stick-note.html.

Serve a non pubblicare una versione vecchia: basta dimenticare
`python demo/make_demo.py` una volta e il sito mostra l'app di ieri.

Non apre nessun browser. Funziona perché make_demo.py prende il file di app/ e
sostituisce i pacchetti di esempio con l'esempio incorporato e i prompt
dell'agente: tutto il resto — CSS, HTML, JavaScript — resta identico byte per
byte.

Uso: python tools/dist_fresco.py     (esce 1 se dist/ è da rifare)
"""
import os, re, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = r'<script type="text/plain" class="pack"[\s\S]*?</script>\s*'
DEMO = r'<script type="application/json" id="demo">[\s\S]*?</script>\s*'
AGENTE = r'<script type="application/json" id="agente">[\s\S]*?</script>\s*'
COSTRUITI = ("dist/stick-note.html", "dist/stick-note-giurisprudenza.html")

def leggi(p):
    with open(os.path.join(R, p), encoding="utf-8") as f:
        return f.read()

def senza_spazio(testo):
    """Toglie data-spazio dal tag <html>.

    Solo da lì: la stessa scritta compare in un commento dentro il codice, e
    toglierla anche a quello farebbe sembrare diversi due file uguali.
    """
    def pulisci(m):
        return re.sub(r' data-spazio="[^"]*"', "", m.group(0))
    return re.sub(r"<html[^>]*>", pulisci, testo, count=1)

def nudo(testo, *tagli):
    for rx in tagli:
        testo = re.sub(rx, "", testo)
    return senza_spazio(testo).strip()

def controlla():
    sorgente, guai = nudo(leggi("app/stick-note.html"), PACK), []
    for costruito in COSTRUITI:
        try:
            fatto = nudo(leggi(costruito), DEMO, AGENTE)
        except FileNotFoundError:
            guai.append(costruito + ": non c'è")
            continue
        if fatto != sorgente:
            guai.append(costruito + ": diverso da app/stick-note.html")
    return guai

if __name__ == "__main__":
    problemi = controlla()
    for g in problemi:
        print("  -", g)
    if problemi:
        print("dist/ è da rifare: lancia  python demo/make_demo.py")
        sys.exit(1)
    print("dist/ è aggiornato")
