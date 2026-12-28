import json
import os
import tempfile

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []

def check(n, c): results.append(("OK " if c else "FAIL ") + n)
def titoli(pg): return pg.evaluate("[...document.querySelectorAll('#grid > .card .k')].map(e => e.textContent)")
def nuovo(pg, k, t=""):
    pg.click("#addBtn"); pg.wait_for_timeout(200)
    pg.fill("#fk", k); pg.fill("#ft", t or ("testo di " + k))
    pg.click("#fSave"); pg.wait_for_timeout(300)

def pagina_con_ricerca():
    """L'app con data-cerca, come la costruisce costruisci.py sullo Sprite."""
    testo = open(os.path.join(R, "app", "stick-note.html"), encoding="utf-8").read()
    fine = testo.index(">", testo.index("<html"))
    testo = testo[:fine] + ' data-cerca="http://senso.invalid/api/cerca"' + testo[fine:]
    f = tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8")
    f.write(testo); f.close()
    return f.name

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width": 1280, "height": 900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))

    chiamate = []
    def risposta(route, request):
        chiamate.append(request.url)
        q = request.url.split("q=")[-1]
        # "pagamenti" trova la bolletta, dove quella parola non c'e'
        trovati = [{"id": IDS["Bolletta"], "k": "Bolletta", "punteggio": 0.8}] if "pagament" in q else []
        route.fulfill(status=200, content_type="application/json",
                      body=json.dumps({"trovati": trovati}))
    pg.route("**/api/cerca*", risposta)

    pg.goto("file://" + pagina_con_ricerca().replace("\\", "/") + "?lingua=it"); pg.wait_for_timeout(600)
    nuovo(pg, "Bolletta", "scadenza di venerdi")
    nuovo(pg, "Torta", "ricetta della nonna")
    IDS = pg.evaluate("Object.fromEntries(JSON.parse(localStorage.getItem('postit-miei')).map(m => [m.k, m.id]))")

    # la ricerca per lettere fa quello che ha sempre fatto
    pg.fill("#q", "ricetta"); pg.wait_for_timeout(700)
    check("per lettere trova quello che contiene la parola", titoli(pg) == ["Torta"])

    # meno di tre lettere: non si disturba il server
    chiamate.clear()
    pg.fill("#q", "ri"); pg.wait_for_timeout(700)
    check("con due lettere non chiede niente al server", chiamate == [])

    # per senso: "pagamenti" non e' scritto da nessuna parte
    pg.fill("#q", "pagamenti"); pg.wait_for_timeout(1200)
    check(f"il server e' stato interrogato ({len(chiamate)} volta/e)", len(chiamate) == 1)
    check("e la bolletta compare, senza avere quella parola", titoli(pg) == ["Bolletta"])

    # scrivendo in fretta si chiede una volta sola
    chiamate.clear()
    for pezzo in ["c", "co", "cos", "cose", "cose ", "cose d", "cose da"]:
        pg.fill("#q", pezzo); pg.wait_for_timeout(60)
    pg.wait_for_timeout(1200)
    check(f"scrivendo in fretta chiede una volta sola ({len(chiamate)})", len(chiamate) == 1)

    # svuotando torna tutto
    # svuotando torna tutto: i due stick nuovi piu' il pacchetto di esempio
    pg.fill("#q", ""); pg.wait_for_timeout(900)
    visti = titoli(pg)
    check(f"svuotando la ricerca torna tutto ({len(visti)} stick)",
          len(visti) > 2 and "Bolletta" in visti and "Torta" in visti)

    # se il server non risponde, la ricerca resta quella di prima
    pg.unroute("**/api/cerca*")
    pg.route("**/api/cerca*", lambda route, request: route.abort())
    pg.fill("#q", "ricetta"); pg.wait_for_timeout(1200)
    check("col server muto la ricerca per lettere funziona lo stesso", titoli(pg) == ["Torta"])
    check("e la pagina non si rompe", errors == [])

    # senza data-cerca non si chiama nessuno: e' la bacheca di sempre
    chiamate2 = []
    pg2 = ctx.new_page()
    pg2.on("pageerror", lambda e: errors.append(str(e)))
    pg2.route("**/api/cerca*", lambda route, request: (chiamate2.append(request.url), route.abort()))
    pg2.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg2.wait_for_timeout(600)
    pg2.fill("#q", "pagamenti"); pg2.wait_for_timeout(1200)
    check("senza data-cerca non si chiede niente a nessuno", chiamate2 == [])
    ctx.close(); b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")
