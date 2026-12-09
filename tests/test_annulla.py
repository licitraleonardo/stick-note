import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = {"args": ["--no-sandbox"], **({"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {})}
from playwright.sync_api import sync_playwright
results, errors = [], []
def check(n, c): results.append(("OK " if c else "FAIL ") + n)
def titoli(pg): return pg.evaluate("[...document.querySelectorAll('#grid > .card .k')].map(e => e.textContent)")
def chip(pg, t): return pg.locator("#azioni .chip", has_text=t)
def card(pg, t): return pg.locator("#grid > .card", has=pg.locator(".k", has_text=t)).first
def nuovo(pg, k, t=""):
    pg.click("#addBtn"); pg.wait_for_timeout(200)
    pg.fill("#fk", k); pg.fill("#ft", t or ("testo di " + k))
    pg.click("#fSave"); pg.wait_for_timeout(300)

with sync_playwright() as p:
    b = p.chromium.launch(**LAUNCH)
    ctx = b.new_context(viewport={"width":1280,"height":900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("file://" + R + "/app/stick-note.html"); pg.wait_for_timeout(600)

    # appena arrivato non c'è niente da annullare: il primo avvio non è una tua mossa
    check("appena aperta, «Annulla» è spento", chip(pg, "Annulla").is_disabled() and chip(pg, "Avanti").is_disabled())
    nuovo(pg, "Alfa"); nuovo(pg, "Beta"); nuovo(pg, "Gamma")
    check("fatti tre stick", all(k in titoli(pg) for k in ["Alfa", "Beta", "Gamma"]))
    check("ora «Annulla» si accende", not chip(pg, "Annulla").is_disabled() and chip(pg, "Avanti").is_disabled())

    # cancello Beta
    card(pg, "Beta").click(); pg.wait_for_timeout(200)
    card(pg, "Beta").locator("[data-a=del]").click(); pg.wait_for_timeout(120)
    card(pg, "Beta").locator("[data-a=del]").click(); pg.wait_for_timeout(350)
    senza = pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).map(m => m.k)")
    check("Beta cancellato", "Beta" not in senza)

    # un filtro non è una mossa: «Annulla» riporta indietro i dati, non il filtro
    pg.locator("#chips .chip", has_text="Nota").first.click(); pg.wait_for_timeout(250)
    acceso = pg.evaluate("document.querySelector('#chips .chip[aria-pressed=true]').textContent.replace(/\d+$/, '')")
    check(f"acceso un filtro di categoria ({acceso})", acceso == "Nota")
    chip(pg, "Annulla").click(); pg.wait_for_timeout(400)
    con = pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).map(m => m.k)")
    check(f"«Annulla» lo riporta indietro ({len(senza)} → {len(con)})", "Beta" in con)
    check("e il filtro è rimasto acceso com'era",
          pg.evaluate("document.querySelector('#chips .chip[aria-pressed=true]').textContent.replace(/\d+$/, '')") == acceso)
    chip(pg, "Avanti").click(); pg.wait_for_timeout(400)
    check("«Avanti» lo ricancella", "Beta" not in pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).map(m => m.k)"))
    pg.keyboard.press("Control+z"); pg.wait_for_timeout(400)
    check("Ctrl+Z fa la stessa cosa", "Beta" in pg.evaluate("JSON.parse(localStorage.getItem('postit-miei')).map(m => m.k)"))

    # spengo il filtro, così rivedo tutto
    pg.locator("#chips .chip").first.click(); pg.wait_for_timeout(250)

    # un gruppo intero, coi suoi stick dentro
    pg.click("#piuGrp"); pg.wait_for_timeout(250)
    pg.locator("#gPop [data-new]").click(); pg.wait_for_timeout(200)
    pg.keyboard.type("Prove"); pg.keyboard.press("Enter"); pg.wait_for_timeout(400)
    gruppi = pg.evaluate("[...document.querySelectorAll('#gchips .chip .nm')].map(e => e.textContent)")
    check(f"gruppo nuovo: {gruppi}", "Prove" in gruppi)
    chip(pg, "Annulla").click(); pg.wait_for_timeout(400)
    gruppi = pg.evaluate("[...document.querySelectorAll('#gchips .chip .nm')].map(e => e.textContent)")
    check(f"«Annulla» se lo riprende: {gruppi}", "Prove" not in gruppi)

    # la pila sta in memoria: un ricaricamento la azzera, e lo dice
    pg.reload(); pg.wait_for_timeout(700)
    check("dopo un ricaricamento non c'è più niente da annullare",
          chip(pg, "Annulla").is_disabled() and chip(pg, "Avanti").is_disabled())
    check("ma la bacheca è quella giusta", "Beta" in titoli(pg) and "Prove" not in pg.evaluate(
        "[...document.querySelectorAll('#gchips .chip .nm')].map(e => e.textContent)"))
    ctx.close(); b.close()
print("\n".join(results)); print("ERRORI:", errors or "nessuno")
