import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright
results, errors = [], []

def check(n, c): results.append(("OK " if c else "FAIL ") + n)
def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first
def nuovo(pg, k, t=""):
    pg.click("#addBtn"); pg.wait_for_timeout(200)
    pg.fill("#fk", k); pg.fill("#ft", t or ("testo di " + k))
    pg.click("#fSave"); pg.wait_for_timeout(300)
def rem_di(pg, k):
    """Il promemoria come sta scritto nei dati, non come si vede."""
    return pg.evaluate("k => (JSON.parse(localStorage.getItem('postit-miei')) || [])"
                       ".filter(m => m.k === k).map(m => m.rem)[0] || null", k)
def apri_campanella(pg, k):
    c = card(pg, k)
    c.click(); pg.wait_for_timeout(200)
    c.locator("[data-a=rem]").click(); pg.wait_for_timeout(250)

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width": 1280, "height": 900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("file://" + R + "/app/stick-note.html?lingua=it"); pg.wait_for_timeout(600)

    nuovo(pg, "Bolletta", "da pagare")
    check("sullo stick c'è la campanella", card(pg, "Bolletta").locator("[data-a=rem]").count() == 1)
    check("ma il promemoria non c'è finché non lo metti", rem_di(pg, "Bolletta") is None)
    check("e nemmeno l'etichetta", card(pg, "Bolletta").locator(".rem").count() == 0)

    # il pannello si apre con data e ora già proposte
    apri_campanella(pg, "Bolletta")
    check("il pannello si apre", pg.locator(".rempop.show").count() == 1)
    proposta = pg.input_value(".rempop [data-remd]")
    check(f"propone già una data ({proposta})", len(proposta) == 10)
    check("e «Una volta» è la scelta di partenza",
          pg.locator('.rempop [data-remogni=""]').get_attribute("aria-pressed") == "true")

    # metto una data futura
    domani = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    pg.fill(".rempop [data-remd]", domani)
    pg.fill(".rempop [data-remo]", "09:30")
    pg.click(".rempop [data-remsalva]"); pg.wait_for_timeout(400)
    r = rem_di(pg, "Bolletta")
    check(f"il promemoria è nei dati ({r})", r and r["at"] == domani + "T09:30")
    check("senza «ogni», se non lo chiedi", r and "ogni" not in r)
    check("il pannello si è chiuso", pg.locator(".rempop.show").count() == 0)
    check("e sullo stick si vede l'etichetta", card(pg, "Bolletta").locator(".rem").count() == 1)
    scritto = card(pg, "Bolletta").locator(".rem").inner_text()
    check(f"con la data scritta a parole ({scritto.strip()})", "09:30" in scritto)

    # sopravvive a un ricaricamento
    pg.reload(); pg.wait_for_timeout(700)
    check("c'è ancora dopo un ricaricamento", card(pg, "Bolletta").locator(".rem").count() == 1)

    # la ripetizione
    apri_campanella(pg, "Bolletta")
    check("riapre il pannello con la data di prima", pg.input_value(".rempop [data-remd]") == domani)
    pg.click('.rempop [data-remogni="settimana"]')
    pg.click(".rempop [data-remsalva]"); pg.wait_for_timeout(400)
    r = rem_di(pg, "Bolletta")
    check(f"adesso si ripete ({r})", r and r.get("ogni") == "settimana")
    check("e l'etichetta lo dice", "settimana" in card(pg, "Bolletta").locator(".rem").inner_text())

    # una data già passata si può mettere lo stesso, ma si vede che è passata
    nuovo(pg, "Scaduto", "era per ieri")
    ieri = (datetime.now() - timedelta(days=2)).strftime("%Y-%m-%d")
    apri_campanella(pg, "Scaduto")
    pg.fill(".rempop [data-remd]", ieri); pg.fill(".rempop [data-remo]", "08:00")
    pg.click(".rempop [data-remsalva]"); pg.wait_for_timeout(400)
    check("un promemoria passato si vede diverso",
          "ora" in (card(pg, "Scaduto").locator(".rem").get_attribute("class") or ""))
    check("quello futuro no",
          "ora" not in (card(pg, "Bolletta").locator(".rem").get_attribute("class") or ""))

    # togliere
    apri_campanella(pg, "Scaduto")
    check("col promemoria messo compare «Togli»", pg.locator(".rempop [data-remtogli]").count() == 1)
    pg.click(".rempop [data-remtogli]"); pg.wait_for_timeout(400)
    check("tolto dai dati", rem_di(pg, "Scaduto") is None)
    check("e dallo stick", card(pg, "Scaduto").locator(".rem").count() == 0)
    check("l'altro resta", rem_di(pg, "Bolletta") is not None)

    # il salvataggio resta valido
    salvataggio = pg.evaluate("JSON.parse(localStorage.getItem('postit-miei'))")
    check("nessuno stick ha perso i suoi campi",
          all(set(["id", "grp", "cat", "k", "t", "secs"]) <= set(m) for m in salvataggio))
    ctx.close(); b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")
